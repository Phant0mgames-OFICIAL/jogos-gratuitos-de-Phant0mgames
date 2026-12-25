import base64
import os
import zlib

BASE = os.path.dirname(os.path.abspath(__file__))
NOME_JOGO = "main.py" if os.path.exists(os.path.join(BASE, "main.py")) else "OS_thechest_v8.py"
PASTA_IMGS = os.path.join(BASE, "Imagens OS_thechest")
SAIDA = os.path.join(BASE, "OS_thechest_COMPLETO.py")

with open(os.path.join(BASE, NOME_JOGO), "r", encoding="utf-8") as f:
    codigo = f.read()

emb = {}
for arq in sorted(os.listdir(PASTA_IMGS)):
    low = arq.lower()
    if low.endswith((".jpg", ".jpeg", ".png", ".jog")):
        with open(os.path.join(PASTA_IMGS, arq), "rb") as fi:
            emb[low] = base64.b64encode(zlib.compress(fi.read(), 9)).decode("ascii")

bloco = "IMAGENS_EMBUTIDAS = " + repr(emb)
codigo_final = codigo.replace("IMAGENS_EMBUTIDAS = {}", bloco, 1)

with open(SAIDA, "w", encoding="utf-8") as fo:
    fo.write(codigo_final)

print(f"Pronto! {len(emb)} imagens embutidas de '{NOME_JOGO}' em: {SAIDA}")
