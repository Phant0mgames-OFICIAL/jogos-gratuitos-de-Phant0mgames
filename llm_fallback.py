"""Sistema de fallback e rodízio automático entre APIs gratuitas de LLM.

Usa apenas a biblioteca padrão do Python (sem dependências externas) e suporta
provedores compatíveis com a API da OpenAI configurados na skill `free-llm-apis`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import datetime
import json
import logging
import os
import time
from typing import Any, Callable
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)


@dataclass
class ProviderConfig:
    """Configuração de um provedor de LLM compatível com OpenAI."""

    name: str
    base_url: str
    model: str
    api_key_env: str | None = None
    requires_key: bool = True
    default_anonymous_key: str | None = None
    send_auth_when_anonymous: bool = True
    preventive_daily_limit: int | None = None
    cooldown_seconds: int = 60
    extra_env: tuple[str, ...] = ()
    extra_headers: dict[str, str] = field(default_factory=dict)

    def resolve_base_url(self) -> str:
        url = self.base_url
        for env_name in self.extra_env:
            val = os.environ.get(env_name, "").strip()
            if not val:
                raise ValueError(f"Variável de ambiente obrigatória ausente: {env_name}")
            url = url.replace(f"{{{env_name}}}", val)
        return url.rstrip("/")

    def is_configured(self, allow_anonymous: bool = True) -> bool:
        for env_name in self.extra_env:
            if not os.environ.get(env_name, "").strip():
                return False

        if not self.requires_key:
            if allow_anonymous:
                return True
            return bool(self.api_key_env and os.environ.get(self.api_key_env, "").strip())

        return bool(self.api_key_env and os.environ.get(self.api_key_env, "").strip())

    def resolve_headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "llm-fallback/1.0",
            **self.extra_headers,
        }
        key = os.environ.get(self.api_key_env, "").strip() if self.api_key_env else ""
        if key:
            headers["Authorization"] = f"Bearer {key}"
        elif not self.requires_key and self.send_auth_when_anonymous and self.default_anonymous_key:
            headers["Authorization"] = f"Bearer {self.default_anonymous_key}"
        return headers


@dataclass
class ProviderState:
    """Estado em tempo de execução para controle de limites e cooldown."""

    requests_today: int = 0
    last_reset_date: str = field(default_factory=lambda: datetime.date.today().isoformat())
    cooldown_until: float = 0.0
    disabled_until_next_day: bool = False
    last_error: str | None = None

    def reset_if_new_day(self, today: str | None = None) -> None:
        current = today or datetime.date.today().isoformat()
        if current != self.last_reset_date:
            self.requests_today = 0
            self.last_reset_date = current
            self.cooldown_until = 0.0
            self.disabled_until_next_day = False
            self.last_error = None


def default_free_providers() -> list[ProviderConfig]:
    """Lista padrão de provedores gratuitos em ordem de prioridade."""
    return [
        ProviderConfig(
            name="groq",
            base_url="https://api.groq.com/openai/v1",
            model="openai/gpt-oss-120b",
            api_key_env="GROQ_API_KEY",
            requires_key=True,
            preventive_daily_limit=90,  # Limite publicado: 100 RPD
            cooldown_seconds=60,
        ),
        ProviderConfig(
            name="gemini",
            base_url="https://generativelanguage.googleapis.com/v1beta/openai",
            model="gemini-3.8-flash",
            api_key_env="GEMINI_API_KEY",
            requires_key=True,
            preventive_daily_limit=None,
            cooldown_seconds=60,
        ),
        ProviderConfig(
            name="nvidia_nim",
            base_url="https://integrate.api.nvidia.com/v1",
            model="nvidia/nemotron-3-ultra-550b-a55b",
            api_key_env="NVIDIA_API_KEY",
            requires_key=True,
            preventive_daily_limit=None,
            cooldown_seconds=60,
        ),
        ProviderConfig(
            name="openrouter",
            base_url="https://openrouter.ai/api/v1",
            model="google/gemma-4-26b-a4b-it:free",
            api_key_env="OPENROUTER_API_KEY",
            requires_key=True,
            preventive_daily_limit=45,  # Limite publicado: 50 RPD
            cooldown_seconds=60,
        ),
        ProviderConfig(
            name="cloudflare",
            base_url="https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/v1",
            model="@cf/meta/llama-3.3-70b-instruct-fp8-fast",
            api_key_env="CF_API_TOKEN",
            extra_env=("CF_ACCOUNT_ID",),
            requires_key=True,
            preventive_daily_limit=None,
            cooldown_seconds=60,
        ),
        ProviderConfig(
            name="kilo_code",
            base_url="https://api.kilo.ai/api/gateway",
            model="kilo-auto/free",
            api_key_env="KILO_API_KEY",
            requires_key=False,
            default_anonymous_key="anonymous",
            send_auth_when_anonymous=True,
            preventive_daily_limit=180,  # Limite publicado: 200 req/hr/IP
            cooldown_seconds=120,
        ),
        ProviderConfig(
            name="ovhcloud",
            base_url="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
            model="Qwen3.5-397B-A17B",
            api_key_env="OVH_API_KEY",
            requires_key=False,
            send_auth_when_anonymous=False,  # Tier anônimo rejeita header Bearer
            preventive_daily_limit=None,
            cooldown_seconds=60,
        ),
        ProviderConfig(
            name="llm7",
            base_url="https://api.llm7.io/v1",
            model="gpt-oss:20b",
            api_key_env="LLM7_API_KEY",
            requires_key=False,
            send_auth_when_anonymous=False,
            preventive_daily_limit=None,
            cooldown_seconds=60,
        ),
    ]


class AllProvidersExhaustedError(RuntimeError):
    """Lançada quando todos os provedores disponíveis falharam ou atingiram o limite."""

    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        details = "; ".join(f"{name}: {err}" for name, err in errors.items())
        super().__init__(f"Todos os provedores de LLM falharam ou atingiram o limite: {details}")


TransportFn = Callable[[str, dict[str, str], dict[str, Any], float], tuple[int, dict[str, str], str]]


def _urllib_transport(
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout: float,
) -> tuple[int, dict[str, str], str]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, resp_headers, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        resp_headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        body = exc.read().decode("utf-8", errors="replace")
        return exc.code, resp_headers, body


class LLMFallbackClient:
    """Cliente com troca preventiva de limite e fallback automático entre provedores."""

    def __init__(
        self,
        providers: list[ProviderConfig] | None = None,
        strategy: str = "priority",
        allow_anonymous: bool = True,
        timeout: float = 30.0,
        transport: TransportFn | None = None,
        clock: Callable[[], float] | None = None,
        date_provider: Callable[[], str] | None = None,
    ) -> None:
        if strategy not in ("priority", "round_robin"):
            raise ValueError("strategy deve ser 'priority' ou 'round_robin'")

        self.providers = providers if providers is not None else default_free_providers()
        self.strategy = strategy
        self.allow_anonymous = allow_anonymous
        self.timeout = timeout
        self._transport = transport or _urllib_transport
        self._clock = clock or time.monotonic
        self._date_provider = date_provider or (lambda: datetime.date.today().isoformat())
        self._states: dict[str, ProviderState] = {
            p.name: ProviderState(last_reset_date=self._date_provider()) for p in self.providers
        }
        self._rr_index = 0

    def active_providers(self) -> list[ProviderConfig]:
        """Retorna os provedores com credenciais configuradas (ou anônimos permitidos)."""
        return [p for p in self.providers if p.is_configured(allow_anonymous=self.allow_anonymous)]

    def status(self) -> list[dict[str, Any]]:
        """Retorna o estado atual de cada provedor para monitoramento."""
        now = self._clock()
        today = self._date_provider()
        result: list[dict[str, Any]] = []
        for p in self.providers:
            state = self._states[p.name]
            state.reset_if_new_day(today)
            result.append(
                {
                    "name": p.name,
                    "model": p.model,
                    "configured": p.is_configured(self.allow_anonymous),
                    "requests_today": state.requests_today,
                    "preventive_daily_limit": p.preventive_daily_limit,
                    "in_cooldown": state.cooldown_until > now,
                    "disabled_today": state.disabled_until_next_day,
                    "last_error": state.last_error,
                }
            )
        return result

    def _ordered_candidates(self) -> list[ProviderConfig]:
        configured = self.active_providers()
        if not configured:
            return []
        if self.strategy == "round_robin":
            idx = self._rr_index % len(configured)
            self._rr_index = (self._rr_index + 1) % len(configured)
            return configured[idx:] + configured[:idx]
        return configured

    def _is_available(self, provider: ProviderConfig, now: float, today: str) -> tuple[bool, str | None]:
        state = self._states[provider.name]
        state.reset_if_new_day(today)

        if state.disabled_until_next_day:
            return False, "desativado até o próximo reset diário"
        if state.cooldown_until > now:
            remaining = int(state.cooldown_until - now) + 1
            return False, f"em cooldown por mais {remaining}s"
        if (
            provider.preventive_daily_limit is not None
            and state.requests_today >= provider.preventive_daily_limit
        ):
            return False, (
                f"limite preventivo diário atingido "
                f"({state.requests_today}/{provider.preventive_daily_limit})"
            )
        return True, None

    def _handle_http_failure(
        self,
        provider: ProviderConfig,
        status_code: int,
        headers: dict[str, str],
        body: str,
        now: float,
    ) -> str:
        state = self._states[provider.name]
        snippet = body[:200].strip().replace("\n", " ")

        if status_code == 429:
            retry_after = headers.get("retry-after", "")
            wait_s = float(retry_after) if retry_after.isdigit() else float(provider.cooldown_seconds)
            state.cooldown_until = now + max(wait_s, 1.0)
            msg = f"HTTP 429 (rate limit); cooldown de {int(wait_s)}s"
        elif status_code in (401, 402, 403):
            state.disabled_until_next_day = True
            msg = f"HTTP {status_code} (autenticação/cota esgotada): {snippet}"
        else:
            state.cooldown_until = now + provider.cooldown_seconds
            msg = f"HTTP {status_code}: {snippet}"

        state.last_error = msg
        return msg

    def chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int = 512,
        temperature: float = 0.7,
        **extra_params: Any,
    ) -> dict[str, Any]:
        """Envia mensagens tentando os provedores em ordem até obter resposta."""
        candidates = self._ordered_candidates()
        if not candidates:
            raise AllProvidersExhaustedError(
                {"config": "Nenhum provedor configurado ou disponível."}
            )

        now = self._clock()
        today = self._date_provider()
        errors: dict[str, str] = {}

        for provider in candidates:
            available, reason = self._is_available(provider, now, today)
            if not available:
                errors[provider.name] = reason or "indisponível"
                logger.info("Pulando %s: %s", provider.name, reason)
                continue

            url = f"{provider.resolve_base_url()}/chat/completions"
            headers = provider.resolve_headers()
            payload: dict[str, Any] = {
                "model": provider.model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
                **extra_params,
            }

            try:
                status_code, resp_headers, raw_body = self._transport(
                    url, headers, payload, self.timeout
                )
            except Exception as exc:  # rede/timeout/DNS
                state = self._states[provider.name]
                state.cooldown_until = now + provider.cooldown_seconds
                state.last_error = f"erro de conexão: {exc}"
                errors[provider.name] = state.last_error
                logger.warning("Falha de rede em %s: %s", provider.name, exc)
                continue

            if status_code >= 400:
                err_msg = self._handle_http_failure(
                    provider, status_code, resp_headers, raw_body, now
                )
                errors[provider.name] = err_msg
                logger.warning("Fallback acionado após falha em %s: %s", provider.name, err_msg)
                continue

            try:
                parsed = json.loads(raw_body)
                content = parsed["choices"][0]["message"]["content"]
            except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
                state = self._states[provider.name]
                state.cooldown_until = now + provider.cooldown_seconds
                state.last_error = f"resposta inválida: {exc}"
                errors[provider.name] = state.last_error
                logger.warning("Resposta inesperada de %s: %s", provider.name, exc)
                continue

            state = self._states[provider.name]
            state.requests_today += 1
            state.last_error = None
            return {
                "provider": provider.name,
                "model": provider.model,
                "content": content,
                "raw": parsed,
            }

        raise AllProvidersExhaustedError(errors)


def run_interactive_chat() -> None:
    """Inicia um chat interativo no terminal (ideal para Pydroid 3 e testes)."""
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
    client = LLMFallbackClient(strategy="priority", allow_anonymous=True)
    active = [p.name for p in client.active_providers()]
    print("Provedores ativos:", ", ".join(active) if active else "nenhum")
    print("Digite sua pergunta e aperte Enter.")
    print("Comandos: 'status' (ver limites/estado), 'limpar' (nova conversa), 'sair' (encerrar)\n")

    history: list[dict[str, str]] = []
    while True:
        try:
            user_text = input("Você: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nEncerrando chat.")
            break

        if not user_text:
            continue

        cmd = user_text.lower()
        if cmd in ("sair", "exit", "quit"):
            print("Encerrando chat.")
            break
        if cmd == "limpar":
            history.clear()
            print("Histórico limpo.\n")
            continue
        if cmd == "status":
            for st in client.status():
                if not st["configured"]:
                    continue
                limit = st["preventive_daily_limit"] or "sem teto local"
                print(
                    f"- {st['name']} ({st['model']}): "
                    f"{st['requests_today']} reqs hoje (limite preventivo: {limit})"
                    + (" [EM COOLDOWN]" if st["in_cooldown"] else "")
                    + (" [DESATIVADO HOJE]" if st["disabled_today"] else "")
                )
            print()
            continue

        history.append({"role": "user", "content": user_text})
        try:
            reply = client.chat(history)
        except AllProvidersExhaustedError as exc:
            history.pop()
            print(f"\n[Erro] {exc}\n")
            continue

        assistant_text = reply["content"]
        history.append({"role": "assistant", "content": assistant_text})
        print(f"\nIA [{reply['provider']} - {reply['model']}]: {assistant_text}\n")


if __name__ == "__main__":
    run_interactive_chat()
