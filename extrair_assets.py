import ast
import base64
import os
import sys
import zlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SOURCE = os.path.join(BASE_DIR, "OS the chest.py")
ALT_SOURCE = os.path.join(BASE_DIR, "OS_thechest_COMPLETO_2.py")
OUT_IMGS = os.path.join(BASE_DIR, "Imagens OS_thechest")
OUT_SONS = os.path.join(BASE_DIR, "sons_os")
OUT_MAIN = os.path.join(BASE_DIR, "main.py")


def extrair_de_arquivo(caminho_fonte, gerar_main=False):
    if not os.path.isfile(caminho_fonte):
        raise FileNotFoundError(f"Arquivo fonte não encontrado: {caminho_fonte}")

    os.makedirs(OUT_IMGS, exist_ok=True)
    os.makedirs(OUT_SONS, exist_ok=True)

    with open(caminho_fonte, "r", encoding="utf-8") as f:
        linhas = f.read().splitlines()

    total_imgs = 0
    total_sons = 0
    linhas_limpas = []

    for linha in linhas:
        stripped = linha.lstrip()
        if stripped.startswith("IMAGENS_EMBUTIDAS = {") and len(linha) > 200:
            raw_dict = linha.split("=", 1)[1].strip()
            emb = ast.literal_eval(raw_dict)
            for nome_arq, b64 in emb.items():
                dados_raw = base64.b64decode(b64)
                try:
                    dados = zlib.decompress(dados_raw)
                except zlib.error:
                    dados = dados_raw
                nome_seguro = os.path.basename(nome_arq).lower()
                destino = os.path.join(OUT_IMGS, nome_seguro)
                with open(destino, "wb") as out:
                    out.write(dados)
                total_imgs += 1
            if gerar_main:
                linhas_limpas.append("IMAGENS_EMBUTIDAS = {}")
        elif stripped.startswith("SONS_EMBUTIDOS = {") and len(linha) > 200:
            raw_dict = linha.split("=", 1)[1].strip()
            emb_s = ast.literal_eval(raw_dict)
            for nome_arq, b64 in emb_s.items():
                dados_raw = base64.b64decode(b64)
                try:
                    dados = zlib.decompress(dados_raw)
                except zlib.error:
                    dados = dados_raw
                nome_seguro = os.path.basename(nome_arq).lower()
                destino = os.path.join(OUT_SONS, nome_seguro)
                with open(destino, "wb") as out:
                    out.write(dados)
                total_sons += 1
            if gerar_main:
                linhas_limpas.append("SONS_EMBUTIDOS = {}")
        else:
            if gerar_main:
                linhas_limpas.append(linha)

    if gerar_main:
        with open(OUT_MAIN, "w", encoding="utf-8") as fm:
            fm.write("\n".join(linhas_limpas) + "\n")
        print(f"main.py limpo gerado ({os.path.getsize(OUT_MAIN):,} bytes)")

    print(f"Extração concluída de: {caminho_fonte}")
    print(f"  Imagens extraídas para '{OUT_IMGS}': {total_imgs}")
    print(f"  Sons extraídos para '{OUT_SONS}': {total_sons}")


if __name__ == "__main__":
    gerar = "--main" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args:
        fonte = args[0]
    elif os.path.isfile(ALT_SOURCE):
        fonte = ALT_SOURCE
    else:
        fonte = DEFAULT_SOURCE
    extrair_de_arquivo(fonte, gerar_main=gerar)
