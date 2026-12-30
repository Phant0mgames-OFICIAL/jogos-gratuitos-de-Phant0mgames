# Abre o jogo sem tela, com o tamanho de um celular, e roda alguns quadros.
import os, sys, runpy, faulthandler
faulthandler.enable()
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame

class Info:
    current_w, current_h = int(sys.argv[1]), int(sys.argv[2])
pygame.display.Info = lambda: Info

quadros = [0]
flip_real = pygame.display.flip
def flip():
    flip_real()
    ultimo = os.path.join(os.environ.get("ANDROID_PRIVATE", "."), "ultima_etapa.txt")
    if os.path.exists(ultimo) and open(ultimo).read() == "pronto":
        quadros[0] += 1
    if quadros[0] > 60:
        print("OK: o jogo carregou e rodou 60 quadros")
        os._exit(0)
pygame.display.flip = flip

# Imita o APK em um celular que bloqueia comandos como o "fc-list"
import subprocess
def bloqueado(*a, **k):
    raise PermissionError(13, "Permission denied")
subprocess.Popen = bloqueado
os.environ["ANDROID_ARGUMENT"] = os.getcwd()

sys.path.insert(0, os.getcwd())
runpy.run_path("main.py", run_name="__main__")
sys.exit("O jogo fechou antes da hora")
