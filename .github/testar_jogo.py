# Abre o jogo sem tela, com o tamanho de um celular deitado, passa pelos menus,
# entra numa sala com inimigos e confere se o raio das Balas Elétricas salta.
import os, sys, base64, random, traceback, faulthandler
faulthandler.enable()
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame

RW, RH = int(sys.argv[1]), int(sys.argv[2])
pygame.SCALED = 0  # no teste, a ampliação é feita pelo próprio jogo
class Info:
    current_w, current_h = RW, RH
pygame.display.Info = lambda: Info

# Imita o APK em um celular que bloqueia comandos como o "fc-list"
import subprocess
def bloqueado(*a, **k):
    raise PermissionError(13, "Permission denied")
subprocess.Popen = bloqueado
os.environ["ANDROID_ARGUMENT"] = os.getcwd()
for velho in ("ultima_etapa.txt", "saves_os.json"):
    if os.path.exists(velho): os.remove(velho)

random.seed(7)
codigo = open("main.py", encoding="utf-8").read().rstrip()
assert codigo.endswith("\nmain()")
jogo = {"__name__": "__main__", "__file__": os.path.abspath("main.py")}
sys.path.insert(0, os.getcwd())
exec(compile(codigo[:-len("main()")], "main.py", "exec"), jogo)

H = 720
W = max(960, int(round(H * RW / RH)))
TILE = max(26, min((W - 500) // 13, (H - 72) // 11))
lateral = max(105, (W - 13 * TILE) // 4)
estado = {"q": 0, "sala": None, "raio": None, "saltos": 0, "andares": [], "pegos": 0}

gerar_original = jogo["gerar_andar"]
def gerar_andar(num, tipo_especial=None):
    salas, layouts, secreta = gerar_original(num, tipo_especial)
    salas[(1, 0)] = "NORMAL"; layouts[(1, 0)] = "NORMAL"
    if os.environ.get("ALCAPAO") or os.environ.get("KRAKEN"):  # começa numa sala de Boss já vencida
        salas[(0, 0)] = "BOSS"
    estado["andares"].append(num)
    return salas, layouts, None
spawn_original = jogo["spawnar_inimigos_sala"]
def spawnar(*a, **k):
    lista = spawn_original(*a, **k)
    lista += [dict(lista[0], x=lista[0]["x"] - d) for d in (1.0, 2.0)]
    if os.environ.get("TODOS"):  # um inimigo encostado na porta, para os sabres ativarem
        lista.append(dict(lista[0], x=1.2, y=a[3] // 2 - 0.5))
    for ini in lista: ini["hp"] = ini["max_hp"] = 60.0
    estado["sala"] = estado["q"]
    return lista
preparar_original = jogo["preparar_sala_v4"]
def preparar(pos, tipo, w, h, dados, contagem):
    contagem["eletrica"] = 3; contagem["terceiro_olho"] = 1
    if os.environ.get("TODOS"):
        for it in jogo["ITENS_CAT"]:
            if it["id"] != "livro_kael": contagem[it["id"]] = 3
    sala = preparar_original(pos, tipo, w, h, dados, contagem)
    if pos == (0, 0) and not sala["loot"] and not (os.environ.get("ALCAPAO") or os.environ.get("KRAKEN")):  # um item no chão, para aparecer a frase
        sala["loot"].append({"tipo": "item", "x": w // 2 + 0.5, "y": h // 2 + 0.5, "preco": 0, "dado": jogo["ITENS_CAT"][0]})
    return sala
raio_original = jogo["raio_em_cadeia"]
def raio(*a, **k):
    cadeia = raio_original(*a, **k)
    if cadeia and estado["raio"] is None:
        estado["raio"], estado["saltos"] = estado["q"], len(cadeia)
    return cadeia
aplicar_original = jogo["aplicar_item_v4"]
def aplicar(*a, **k):
    estado["pegos"] += 1
    return aplicar_original(*a, **k)
jogo.update(aplicar_item_v4=aplicar)
if os.environ.get("DRAGAO"):
    B = next(x for x in jogo["BOSSES_CAT"] if x["id"] == "dragao")
    boss_d = jogo["criar_instancia_boss"](B, 7)
    tiros_d, vistos = [], []
    class Som:
        def tocar(self, *a): pass
    for i in range(1500):
        if i == 1000: boss_d["hp"] = boss_d["max_hp"] * 0.2
        jogo["atualizar_boss_v7"](boss_d, 4.0, 4.0, 40, 17, 13, 40, {}, tiros_d, [], [], Som(), lambda *a: None, "PT", 7)
        if not vistos or vistos[-1] != boss_d["estado"]: vistos.append(boss_d["estado"])
    faltou = {"alinhar", "correr", "centro", "ondas", "furia"} - set(vistos)
    if faltou or not tiros_d or boss_d["invul"]:
        print("ERRO: dragão", faltou, len(tiros_d), vistos, flush=True); os._exit(1)
    print("OK: tela dragão fez os 3 ataques", flush=True); os._exit(0)
jogo.update(gerar_andar=gerar_andar, spawnar_inimigos_sala=spawnar, preparar_sala_v4=preparar, raio_em_cadeia=raio)
if os.environ.get("KRAKEN"):  # sala inicial vira a arena do andar 5 ou 10
    andar_k = int(os.environ["KRAKEN"])
    mapa_original, boss_original = jogo["criar_mapa_sala"], jogo["sortear_boss_andar"]
    preparar_atual = jogo["preparar_sala_v4"]
    def preparar_k(pos, *a, **k):
        limpas = sys._getframe(1).f_locals.get("salas_limpas")
        if limpas is not None: limpas.discard(pos)
        estado["arena"] = limpas is not None
        return preparar_atual(pos, *a, **k)
    jogo.update(
        preparar_sala_v4=preparar_k,
        criar_mapa_sala=lambda t, l, p, andar=1, modo="": mapa_original(t, l, p, andar_k, "HISTORIA"),
        sortear_boss_andar=lambda andar, modo, usados: boss_original(andar_k, "HISTORIA", usados))

folha = pygame.Surface((100, 80), pygame.SRCALPHA)
folha.fill((255, 255, 255, 255), (10, 10, 60, 8)); folha.fill((255, 255, 255, 255), (20, 55, 70, 8))
assert [f.get_size() for f in jogo["separar_frames_raio"](folha)] == [(60, 8), (70, 8)]

def foto(nome):
    if not os.environ.get("FOTOS"): return
    arq = f"/tmp/{nome}.jpg"
    pygame.image.save(pygame.transform.smoothscale(pygame.display.get_surface(), (800, 360)), arq)
    print("FOTO", nome, base64.b64encode(open(arq, "rb").read()).decode())

def clicar(x, y):
    pos = (int(x * RW / W), int(y * RH / H))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1))

def dedo(tipo, numero, x, y):
    pygame.event.post(pygame.event.Event(tipo, finger_id=numero, x=x / W, y=y / H))

LM = min(W, 800); MX = (W - LM) // 2
cliques = {5: (W // 2, 392), 12: (W // 2, 168), 19: (W // 2, 300),
           26: (MX + LM // 2 + 10 + (LM // 2 - 35) // 2, 167), 33: (W // 2, 326)}
fotos = {3: "titulo", 10: "saves", 24: "menu", 31: "personagem", 45: "jogo"}
flip_real = pygame.display.flip
def flip():
    flip_real()
    etapa = jogo["ARQUIVO_ETAPA"]
    if not (os.path.exists(etapa) and open(etapa).read() == "pronto"): return
    estado["q"] += 1
    q = estado["q"]
    if q in fotos: foto(fotos[q])
    if q in cliques: clicar(*cliques[q])
    # toque no botão INTERAGIR como no Android: um toque + o clique "falso" junto
    if q == 40:
        dedo(pygame.FINGERDOWN, 9, W - lateral, 349)
        pos = (int((W - lateral) * RW / W), int(349 * RH / H))
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1, touch=True))
    if q == 42: dedo(pygame.FINGERUP, 9, W - lateral, 349)
    if os.environ.get("KRAKEN"):
        if q == 45 and not estado.get("arena"):
            print("ERRO: o Kraken não apareceu na arena", flush=True); os._exit(1)
        if q == 200: foto("kraken" + os.environ["KRAKEN"])
        if q == 230:
            print("OK: tela arena do Kraken", flush=True)
            os._exit(0)
        return  # fica parado na arena até a foto
    elif os.environ.get("ALCAPAO"):
        if q == 39: foto("alcapao")
        if q == 60:
            ok = estado["andares"][-1:] == [2]
            print(("OK: tela alçapão levou ao andar 2" if ok else f"ERRO: andares gerados {estado['andares']}"), flush=True)
            os._exit(0 if ok else 1)
    elif q == 45 and estado["pegos"] != 1:
        print(f"ERRO: um toque pegou o item {estado['pegos']} vezes", flush=True)
        os._exit(1)
    if q == 50: dedo(pygame.FINGERDOWN, 1, lateral + 70, H - 140)
    if estado["sala"] == q - 1:
        dedo(pygame.FINGERUP, 1, lateral + 70, H - 140)
        dedo(pygame.FINGERDOWN, 2, W - lateral + 70, H - 140)
    if estado["raio"] == q - 3: foto("raio")
    if estado["raio"] == q - 10: clicar(W - 169, 38)
    if estado["raio"] == q - 20:
        foto("inventario")
        larg = min(W - 56, 760)
        clicar((W - larg) // 2 + larg - 60, 146)  # fecha o inventário
    if estado["raio"] == q - 24: clicar(W - 77, 38)  # pausa
    if estado["raio"] == q - 30:
        foto("pausa")
        print(f"OK: tela {RW}x{RH}, raio saltou em {estado['saltos']} inimigos", flush=True)
        os._exit(0)
    if q > 1500:
        foto("falha")
        print(f"ERRO: entrou na sala no quadro {estado['sala']}, raio no quadro {estado['raio']}")
        os._exit(1)
pygame.display.flip = flip

try:
    jogo["main"]()
except BaseException:
    traceback.print_exc()
    os._exit(1)
print("ERRO: o jogo fechou antes da hora")
os._exit(1)
