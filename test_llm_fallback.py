import json
import os
import unittest
from unittest.mock import patch

from llm_fallback import (
    AllProvidersExhaustedError,
    LLMFallbackClient,
    ProviderConfig,
)


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class FakeDate:
    def __init__(self, day: str = "2026-12-27") -> None:
        self.day = day

    def __call__(self) -> str:
        return self.day


def ok_body(text: str) -> str:
    return json.dumps({"choices": [{"message": {"content": text}}]})


class TestLLMFallbackClient(unittest.TestCase):
    def setUp(self) -> None:
        self.providers = [
            ProviderConfig(
                name="p1",
                base_url="https://p1.example/v1",
                model="m1",
                api_key_env="KEY_P1",
                preventive_daily_limit=2,
                cooldown_seconds=30,
            ),
            ProviderConfig(
                name="p2",
                base_url="https://p2.example/v1",
                model="m2",
                api_key_env="KEY_P2",
                preventive_daily_limit=5,
                cooldown_seconds=30,
            ),
            ProviderConfig(
                name="anon_no_auth",
                base_url="https://anon.example/v1",
                model="m3",
                api_key_env="KEY_ANON",
                requires_key=False,
                send_auth_when_anonymous=False,
            ),
        ]

    def test_preventive_switch_before_limit(self) -> None:
        calls: list[str] = []

        def transport(url, headers, payload, timeout):
            calls.append(url)
            return 200, {}, ok_body(f"ok-{len(calls)}")

        with patch.dict(os.environ, {"KEY_P1": "k1", "KEY_P2": "k2"}, clear=True):
            client = LLMFallbackClient(providers=self.providers, transport=transport)
            r1 = client.chat([{"role": "user", "content": "hi"}])
            r2 = client.chat([{"role": "user", "content": "hi"}])
            r3 = client.chat([{"role": "user", "content": "hi"}])

        self.assertEqual(r1["provider"], "p1")
        self.assertEqual(r2["provider"], "p1")
        # 3a chamada troca preventivamente para p2 sem tentar p1
        self.assertEqual(r3["provider"], "p2")
        self.assertEqual(len(calls), 3)

    def test_fallback_on_429_and_cooldown_recovery(self) -> None:
        clock = FakeClock()
        fail_p1 = True

        def transport(url, headers, payload, timeout):
            if "p1.example" in url and fail_p1:
                return 429, {"retry-after": "15"}, "rate limited"
            return 200, {}, ok_body("ok")

        with patch.dict(os.environ, {"KEY_P1": "k1", "KEY_P2": "k2"}, clear=True):
            client = LLMFallbackClient(
                providers=self.providers, transport=transport, clock=clock
            )
            r1 = client.chat([{"role": "user", "content": "hi"}])
            self.assertEqual(r1["provider"], "p2")

            # Durante cooldown, p1 não é tentado; após 16s volta a ser tentado
            fail_p1 = False
            r2 = client.chat([{"role": "user", "content": "hi"}])
            self.assertEqual(r2["provider"], "p2")

            clock.advance(16)
            r3 = client.chat([{"role": "user", "content": "hi"}])
            self.assertEqual(r3["provider"], "p1")

    def test_401_disables_until_next_day(self) -> None:
        date = FakeDate("2026-12-27")
        p1_status = 401

        def transport(url, headers, payload, timeout):
            if "p1.example" in url and p1_status != 200:
                return p1_status, {}, "unauthorized"
            return 200, {}, ok_body("ok")

        with patch.dict(os.environ, {"KEY_P1": "k1", "KEY_P2": "k2"}, clear=True):
            client = LLMFallbackClient(
                providers=self.providers, transport=transport, date_provider=date
            )
            r1 = client.chat([{"role": "user", "content": "hi"}])
            self.assertEqual(r1["provider"], "p2")
            self.assertTrue(client.status()[0]["disabled_today"])

            # Muda o dia -> reseta e p1 volta
            p1_status = 200
            date.day = "2026-12-28"
            r2 = client.chat([{"role": "user", "content": "hi"}])
            self.assertEqual(r2["provider"], "p1")

    def test_round_robin_and_anonymous_headers(self) -> None:
        seen_auth: list[tuple[str, bool]] = []

        def transport(url, headers, payload, timeout):
            seen_auth.append((url, "Authorization" in headers))
            return 200, {}, ok_body("ok")

        with patch.dict(os.environ, {"KEY_P1": "k1", "KEY_P2": "k2"}, clear=True):
            client = LLMFallbackClient(
                providers=self.providers, strategy="round_robin", transport=transport
            )
            providers_used = [
                client.chat([{"role": "user", "content": "hi"}])["provider"]
                for _ in range(3)
            ]

        self.assertEqual(providers_used, ["p1", "p2", "anon_no_auth"])
        self.assertTrue(seen_auth[0][1])
        self.assertTrue(seen_auth[1][1])
        self.assertFalse(seen_auth[2][1])

    def test_all_exhausted_raises(self) -> None:
        def transport(url, headers, payload, timeout):
            return 503, {}, "unavailable"

        with patch.dict(os.environ, {}, clear=True):
            client = LLMFallbackClient(
                providers=self.providers, allow_anonymous=True, transport=transport
            )
            with self.assertRaises(AllProvidersExhaustedError):
                client.chat([{"role": "user", "content": "hi"}])


if __name__ == "__main__":
    unittest.main()
