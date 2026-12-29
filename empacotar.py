import base64
import os
import re
import zlib

BASE = os.path.dirname(os.path.abspath(__file__))

def encontrar_pasta_imgs():
    cands = [
        os.path.join(BASE, "Imagens OS_thechest"),
        os.path.join(BASE, "imagens"),
        "/storage/emulated/0/Download/Imagens OS_thechest",
        "/storage/emulated/0/Download/OS_the_chest_versões.py/Imagens OS_thechest",
        "/storage/emulated/0/Documents/Imagens OS_thechest",
        BASE,
    ]
    for p in cands:
        if os.path.isdir(p):
            arqs = [a for a in os.listdir(p) if a.lower().endswith((".png", ".jpg", ".jpeg", ".jog"))]
            if arqs:
                return p
    raise FileNotFoundError("Pasta de imagens não encontrada! Coloque empacotar.py junto da pasta 'Imagens OS_thechest'.")

def encontrar_jogo():
    for nome in ["main.py", "OS_thechest_v9.py", "OS_thechest_v8.py", "OS the chest.py"]:
        p = os.path.join(BASE, nome)
        if os.path.isfile(p):
            return p
    return None

PASTA_IMGS = encontrar_pasta_imgs()
emb = {}
for arq in sorted(os.listdir(PASTA_IMGS)):
    caminho = os.path.join(PASTA_IMGS, arq)
    low = arq.lower()
    if os.path.isfile(caminho) and low.endswith((".png", ".jpg", ".jpeg", ".jog")):
        with open(caminho, "rb") as fi:
            emb[low] = base64.b64encode(zlib.compress(fi.read(), 9)).decode("ascii")

bloco = "IMAGENS_EMBUTIDAS = " + repr(emb)
caminho_jogo = encontrar_jogo()

if caminho_jogo:
    with open(caminho_jogo, "r", encoding="utf-8") as f:
        codigo = f.read()
    codigo_final, n = re.subn(r"^IMAGENS_EMBUTIDAS\s*=.*$", lambda _: bloco, codigo, count=1, flags=re.MULTILINE)
    if n == 0:
        codigo_final = bloco + "\n" + codigo
    saida = os.path.join(BASE, "OS_thechest_COMPLETO.py")
else:
    codigo_final = "# Pacote de imagens OS (THE CHEST)\n" + bloco + "\n"
    saida = os.path.join(BASE, "PACOTE_IMAGENS.py")

with open(saida, "w", encoding="utf-8") as fo:
    fo.write(codigo_final)

print(f"Pronto! {len(emb)} imagens de '{PASTA_IMGS}' embutidas em: {saida}")
