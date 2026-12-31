import os, sys, json, random, time, math, wave, struct, base64, hashlib, io, zlib
import pygame

# No APK, procurar fontes do sistema usa o comando "fc-list", que alguns
# celulares bloqueiam e o jogo fecha. Usa a fonte que vem dentro do pygame.
if "ANDROID_ARGUMENT" in os.environ:
    def _fonte_do_apk(nome, tamanho, bold=False, italic=False):
        fonte = pygame.font.Font(None, int(tamanho))
        fonte.set_bold(bold)
        fonte.set_italic(italic)
        return fonte
    pygame.font.SysFont = _fonte_do_apk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DADOS_DIR = os.environ.get("ANDROID_PRIVATE", BASE_DIR)
ARQUIVO_SAVES = os.path.join(DADOS_DIR, "saves_os.json")
PASTA_SONS = os.path.join(DADOS_DIR, "sons_os")
CHAVE_SAVE = b"OS_THE_CHEST_PHANT0M_2026_LOCK"
IMAGENS_EMBUTIDAS = {}

# --- Diagnóstico: mostra na tela onde o jogo parou, caso ele feche ---
ARQUIVO_ETAPA = os.path.join(DADOS_DIR, "ultima_etapa.txt")

def mostrar_aviso(titulo, texto, esperar=True):
    tela = pygame.display.get_surface()
    if tela is None:
        pygame.display.init()
        tela = pygame.display.set_mode((0, 0))
    W, H = tela.get_size()
    tela.fill((20, 10, 30))
    try:
        pygame.font.init()
        fonte = pygame.font.Font(None, max(22, W // 24))
        passo = max(20, W // 32)
        linhas = [titulo, ""]
        for bruta in str(texto).splitlines():
            linhas += [bruta[i:i + 48] for i in range(0, len(bruta), 48)] or [""]
        for i, linha in enumerate(linhas[:2] + linhas[2:][-28:]):
            tela.blit(fonte.render(linha, True, (255, 230, 120)), (16, H // 10 + i * passo))
    except Exception:
        tela.fill((150, 0, 0))
    pygame.display.flip()
    fim = time.time() + (60 if esperar else 0)
    while time.time() < fim:
        if any(e.type in (pygame.QUIT, pygame.MOUSEBUTTONDOWN) for e in pygame.event.get()):
            break
        time.sleep(0.05)

def etapa(nome):
    try:
        with open(ARQUIVO_ETAPA, "w", encoding="utf-8") as f:
            f.write(nome)
    except OSError:
        pass
    if nome != "pronto" and pygame.display.get_surface() is not None:
        pygame.event.pump()
        mostrar_aviso("Carregando...", nome, esperar=False)

def avisar_fechamento_anterior():
    try:
        with open(ARQUIVO_ETAPA, encoding="utf-8") as f:
            ultima = f.read()
    except OSError:
        return
    if ultima and ultima != "pronto":
        pygame.event.clear()
        mostrar_aviso("O jogo fechou da ultima vez.", "Parou em: " + ultima + "\nTire um print e toque na tela.")

def _ao_dar_erro(tipo, valor, rastro):
    import traceback
    texto = "".join(traceback.format_exception(tipo, valor, rastro))
    print(texto, file=sys.stderr)
    if "ANDROID_PRIVATE" in os.environ:
        mostrar_aviso("ERRO - tire um print desta tela", texto)

sys.excepthook = _ao_dar_erro

def encontrar_pasta_imagens():
    # No APK as imagens vêm dentro do app: nunca procurar na memória do celular
    if "ANDROID_ARGUMENT" in os.environ:
        return os.path.join(BASE_DIR, "Imagens OS_thechest")
    cands = [
        os.path.join(BASE_DIR, "Imagens OS_thechest"),
        os.path.join(BASE_DIR, "OS_the_chest_versões.py", "Imagens OS_thechest"),
        "/storage/emulated/0/Download/OS_the_chest_versões.py/Imagens OS_thechest",
        "/storage/emulated/0/Download/Imagens OS_thechest",
        "/storage/emulated/0/Documents/Imagens OS_thechest",
        BASE_DIR
    ]
    for c in cands:
        if os.path.exists(os.path.join(c, "croster.jpg")) or os.path.exists(os.path.join(c, "Croster.jpg")):
            return c
    for raiz_busca in ["/storage/emulated/0/Download", "/storage/emulated/0/Documents", "/storage/emulated/0"]:
        if os.path.isdir(raiz_busca):
            for pasta_at, subpastas, arqs in os.walk(raiz_busca):
                if pasta_at.count(os.sep) - raiz_busca.count(os.sep) > 3:
                    subpastas[:] = []; continue
                if "croster.jpg" in arqs or "Croster.jpg" in arqs:
                    return pasta_at
    return BASE_DIR

PASTA_IMGS = encontrar_pasta_imagens()

PERSONAGENS = [
    {"nome": "Croster", "titulo_pt": "O Capitão Caolho", "titulo_en": "The One-Eyed Captain", "ap_pt": "Pelagem parda, barba grande e um tapa olho", "ap_en": "Brown fur, big beard and an eyepatch", "arma_pt": "Pistola de pólvora antiga", "arma_en": "Old flintlock pistol", "vida": 4, "velocidade": 3, "voa": False, "status": "DESBLOQUEADO"},
    {"nome": "Vanne", "titulo_pt": "A Corsária das Sombras", "titulo_en": "The Shadow Corsair", "ap_pt": "Raposa ágil com manto rasgado e adagas gêmeas", "ap_en": "Agile fox with tattered cloak and twin daggers", "arma_pt": "Adagas de Obsidiana (Corpo a Corpo)", "arma_en": "Obsidian Daggers (Melee)", "vida": 3, "velocidade": 5, "voa": False, "status": "BLOQUEADO"},
    {"nome": "Mirella", "titulo_pt": "A Navegante das Marés", "titulo_en": "The Tide Navigator", "ap_pt": "Lontra com luneta de latão e bússola brilhante", "ap_en": "Otter with brass spyglass and glowing compass", "arma_pt": "Sabre de Coral", "arma_en": "Coral Saber", "vida": 3, "velocidade": 4, "voa": False, "status": "BLOQUEADO"},
    {"nome": "Barnaby", "titulo_pt": "O Artilheiro de Ferro", "titulo_en": "The Iron Gunner", "ap_pt": "Urso robusto com braço mecânico enferrujado", "ap_en": "Sturdy bear with rusty mechanical arm", "arma_pt": "Canhão de Mão", "arma_en": "Hand Cannon", "vida": 6, "velocidade": 2, "voa": False, "status": "BLOQUEADO"},
    {"nome": "Kael", "titulo_pt": "O Amaldiçoado", "titulo_en": "The Cursed One", "ap_pt": "Corvo encapuzado cercado por névoa roxa (Voa)", "ap_en": "Hooded crow surrounded by purple mist (Flies)", "arma_pt": "Grimório Submerso", "arma_en": "Sunken Grimoire", "vida": 2, "velocidade": 4, "voa": True, "status": "BLOQUEADO"}
]

TEXTOS = {
    "PT": {
        "sub_titulo": "Um roguelike pirata nas profundezas...", "iniciar": "INICIAR JOGO", "sair": "SAIR",
        "sel_save": "SELECIONE UM SAVE", "vazio": "VAZIO", "apagar": "APAGAR SAVE", "cancelar": "CANCELAR", "voltar": "VOLTAR",
        "hist_tit": "A LENDA DO BAÚ", "cont": "CONTINUAR >",
        "hist": ["Nos sete mares, dizem que existe um baú que não guarda ouro, mas sim o destino de quem ousa abri-lo.", "Muitos piratas partiram em busca dessa relíquia perdida, mas nenhum jamais retornou para contar o que havia lá dentro.", "Agora, com seu navio ancorado na ilha amaldiçoada, só resta descer pelas câmaras e descobrir a verdade..."],
        "jogar": "JOGAR", "config": "CONFIGURAÇÕES", "voltar_saves": "VOLTAR AOS SAVES",
        "idioma_btn": "IDIOMA: PORTUGUÊS", "sfx_on": "SFX: LIGADO", "sfx_off": "SFX: DESLIGADO",
        "aud_on": "ÁUDIO: LIGADO", "aud_off": "ÁUDIO: DESLIGADO",
        "sel_pers": "SELEÇÃO DE PERSONAGEM", "confirmar": "CONFIRMAR", "continuar_run": "CONTINUAR",
        "bloqueado": "BLOQUEADO", "desbloqueado": "DESBLOQUEADO", "run_em_curso": "RUN ATIVA EM OUTRO PIRATA",
        "pausa": "PAUSA", "retomar": "CONTINUAR", "reiniciar": "REINICIAR RUN", "sair_hub": "MENU DO SAVE",
        "conf_reiniciar": "ENCERRAR RUN E VOLTAR?", "sim": "SIM", "nao": "NÃO", "descer": "DESCER", "av_alcapao": "Um alçapão se abriu no centro da sala!", "camara": "CÂMARA",
        "av_inicio": "Explore 60% para liberar o Chefe.", "av_trancada": "Porta trancada! Explore 60%",
        "av_luta": "Derrote os inimigos para abrir as portas!", "av_limpa": "Câmara limpa! Portas abertas.",
        "av_item": "Sala de Item! Baú dourado no centro.", "av_boss": "Sala do Chefe! Toque em [R] para descer.",
        "av_boss5": "O Abismo se abre! Desça ao Andar 6.", "av_nova": "Nova câmara.",
        "av_secreta": "Passagem Secreta aberta!", "av_mirella": "Mirella se juntou à tripulação!",
        "gameover": "DIÁRIO DO NÁUFRAGO", "morto_por": "DERROTADO POR:", "itens_run": "RELÍQUIAS DA RUN:", "nenhum_item": "Nenhuma relíquia",
        "interagir": "[E] INTERAGIR", "comprar": "[E] COMPRAR", "reroll": "[E] REROLL", "status_item": "STATUS DO ITEM",
        "status_colar": "STATUS DO COLAR", "colar_lbl": "COLAR:", "especial": "ESPECIAL",
        "bau_vazio": "O baú estava vazio...", "inv_titulo": "RELÍQUIAS COLETADAS (EID)", "fechar": "FECHAR [X]",
        "rar_comum": "COMUM", "rar_incomum": "INCOMUM", "rar_raro": "RARO", "rar_lendario": "LENDÁRIO", "rar_secreta": "SECRETA",
        "modo_hist": "MODO: HISTÓRIA (10 Andares)", "modo_sobr": "MODO: SOBREVIVÊNCIA (Infinito)",
        "vitoria": "O BAÚ FOI CONQUISTADO!", "vit_sub": "Você derrotou o Kraken e abriu o verdadeiro Baú!",
        "vit_rush": "FINAL RUSH: SENHOR DO TEMPO!", "vit_rush_sub": "Você venceu todos os guardiões em tempo recorde!",
        "vit_culpa": "FINAL CULPA: O PESO DA COROA", "vit_culpa_sub": "Você derrotou sua própria tripulação nas sombras...",
        "meta_vanne": "Meta: Vença um andar do abismo profundo sem sofrer dano",
        "meta_mirella": "Meta: Encontre a Sala de Cartografia",
        "meta_barnaby": "Meta: Alcance 7 corações máximos em uma run",
        "meta_kael": "Meta: Encontre o Grimório Submerso no baú",
        "desbloq_alerta": "PERSONAGEM DESBLOQUEADO:",
        "caos_1": "CAOS: Balas Gigantes Lentas!", "caos_2": "CAOS: Tiros Teleguiados!",
        "caos_3": "CAOS: Modo Colosso (2.5x Dano)!", "caos_4": "CAOS: Metralhadora (0.5x Dano)!",
        "caos_5": "CAOS: Fúria Invencível (3x Atropelo)!",
        "bestiario": "BESTIÁRIO & RELÍQUIAS", "aba_ini": "INIMIGOS", "aba_boss": "CHEFES", "aba_rel": "RELÍQUIAS",
        "desconhecido": "???", "derrotados": "Derrotados", "coletado": "DESCOBERTO", "nao_desc": "Não descoberto",
        "progresso": "Progresso", "diario_off": "DIÁRIO: DESLIGADO", "diario_on": "DIÁRIO: LIGADO",
        "seed_lbl": "SEED", "mod_diario_0": "Mod: +1 Dano | Inimigos +20% HP",
        "mod_diario_1": "Mod: +35% Ouro | Tiros Rápidos",
        "mod_diario_2": "Mod: Inicia com Colar Aleatório",
        "mod_diario_3": "Mod: Mais Corações | Ritmo Acelerado",
        "mare_cura": "Maré Dourada! +½ Coração!", "critico": "CRÍTICO!"
    },
    "EN": {
        "sub_titulo": "A pirate roguelike in the depths...", "iniciar": "START GAME", "sair": "QUIT",
        "sel_save": "SELECT A SAVE", "vazio": "EMPTY", "apagar": "DELETE SAVE", "cancelar": "CANCEL", "voltar": "BACK",
        "hist_tit": "THE LEGEND OF THE CHEST", "cont": "CONTINUE >",
        "hist": ["Across the seven seas, they say a chest exists that holds not gold, but the fate of whoever dares open it.", "Many pirates set sail in search of this lost relic, yet none ever returned to tell what lay inside.", "Now, with your ship anchored at the cursed island, all that remains is to descend and uncover the truth..."],
        "jogar": "PLAY", "config": "SETTINGS", "voltar_saves": "BACK TO SAVES",
        "idioma_btn": "LANGUAGE: ENGLISH", "sfx_on": "SFX: ON", "sfx_off": "SFX: OFF",
        "aud_on": "AUDIO: ON", "aud_off": "AUDIO: OFF",
        "sel_pers": "CHARACTER SELECT", "confirmar": "CONFIRM", "continuar_run": "CONTINUE",
        "bloqueado": "LOCKED", "desbloqueado": "UNLOCKED", "run_em_curso": "ACTIVE RUN ON ANOTHER PIRATE",
        "pausa": "PAUSE", "retomar": "RESUME", "reiniciar": "RESTART RUN", "sair_hub": "SAVE MENU",
        "conf_reiniciar": "END RUN AND RETURN?", "sim": "YES", "nao": "NO", "descer": "GO DOWN", "av_alcapao": "A trapdoor opened in the middle of the room!", "camara": "CHAMBER",
        "av_inicio": "Explore 60% to unlock the Boss.", "av_trancada": "Door locked! Explore 60%",
        "av_luta": "Defeat all enemies to unlock doors!", "av_limpa": "Chamber cleared! Doors open.",
        "av_item": "Item Room! A golden chest shines inside.", "av_boss": "Boss Room! Tap [R] to descend.",
        "av_boss5": "The Abyss opens! Descend to Floor 6.", "av_nova": "New chamber.",
        "av_secreta": "Secret Passage opened!", "av_mirella": "Mirella joined your crew!",
        "gameover": "CASTAWAY LOG", "morto_por": "DEFEATED BY:", "itens_run": "RUN RELICS:", "nenhum_item": "No relics collected",
        "interagir": "[E] INTERACT", "comprar": "[E] BUY", "reroll": "[E] REROLL", "status_item": "ITEM STATUS",
        "status_colar": "NECKLACE STATUS", "colar_lbl": "NECKLACE:", "especial": "SPECIAL",
        "bau_vazio": "The chest was empty...", "inv_titulo": "COLLECTED RELICS (EID)", "fechar": "CLOSE [X]",
        "rar_comum": "COMMON", "rar_incomum": "UNCOMMON", "rar_raro": "RARE", "rar_lendario": "LEGENDARY", "rar_secreta": "SECRET",
        "modo_hist": "MODE: STORY (10 Floors)", "modo_sobr": "MODE: SURVIVAL (Endless)",
        "vitoria": "THE CHEST IS YOURS!", "vit_sub": "You defeated the Kraken and opened the true Chest!",
        "vit_rush": "RUSH ENDING: MASTER OF TIME!", "vit_rush_sub": "You defeated every guardian in record time!",
        "vit_culpa": "GUILT ENDING: WEIGHT OF THE CROWN", "vit_culpa_sub": "You defeated your own crew in the shadows...",
        "meta_vanne": "Goal: Clear a deep abyss floor taking zero damage",
        "meta_mirella": "Goal: Find the Cartography Room",
        "meta_barnaby": "Goal: Reach 7 max hearts in a single run",
        "meta_kael": "Goal: Find the Sunken Grimoire in a chest",
        "desbloq_alerta": "CHARACTER UNLOCKED:",
        "caos_1": "CHAOS: Giant Slow Bullets!", "caos_2": "CHAOS: Homing Shots!",
        "caos_3": "CHAOS: Colossus Mode (2.5x Dmg)!", "caos_4": "CHAOS: Rapid Fire (0.5x Dmg)!",
        "caos_5": "CHAOS: Invincible Rush (3x Trample)!",
        "bestiario": "BESTIARY & RELICS", "aba_ini": "ENEMIES", "aba_boss": "BOSSES", "aba_rel": "RELICS",
        "desconhecido": "???", "derrotados": "Defeated", "coletado": "DISCOVERED", "nao_desc": "Undiscovered",
        "progresso": "Progress", "diario_off": "DAILY: OFF", "diario_on": "DAILY: ON",
        "seed_lbl": "SEED", "mod_diario_0": "Mod: +1 Dmg | Foes +20% HP",
        "mod_diario_1": "Mod: +35% Gold | Rapid Shots",
        "mod_diario_2": "Mod: Start with Random Necklace",
        "mod_diario_3": "Mod: More Hearts | Fast Pace",
        "mare_cura": "Golden Tide! +½ Heart!", "critico": "CRITICAL!"
    }
}

RARIDADES = {
    "comum": {"peso": 10.0, "cor": (200, 200, 200), "bau": True},
    "incomum": {"peso": 5.0, "cor": (80, 210, 120), "bau": True},
    "raro": {"peso": 1.8, "cor": (80, 160, 255), "bau": True},
    "lendario": {"peso": 0.5, "cor": (245, 195, 50), "bau": True},
    "secreta": {"peso": 0.15, "cor": (210, 80, 255), "bau": False}
}

COLARES_CAT = [
    {"id": "polvora_conc", "nome": ("Pólvora Concentrada", "Concentrated Powder"), "enigma": ("A explosão guarda o dobro de fúria...", "The blast holds twice the fury..."), "desc": ("Especial: 4.5x dano e tamanho maior", "Special: 4.5x dmg & bigger size"), "cor": (235, 95, 65)},
    {"id": "bussola_comb", "nome": ("Bússola de Combate", "Combat Compass"), "enigma": ("Aponta sempre para o próximo golpe...", "Always points to the next strike..."), "desc": ("Especial carrega 40% mais rápido", "Special charges 40% faster"), "cor": (75, 190, 240)},
    {"id": "pederneira", "nome": ("Pederneira Rápida", "Quick Flint"), "enigma": ("Uma faísca basta para acender...", "One spark is enough to ignite..."), "desc": ("Especial fica verde na metade do tempo", "Special turns green in half time"), "cor": (245, 215, 70)},
    {"id": "dente_tubarao", "nome": ("Dente de Tubarão", "Shark Tooth"), "enigma": ("Atrai o brilho do ouro perdido...", "Attracts the shine of lost gold..."), "desc": ("+25% chance de ouro ao limpar salas", "+25% gold chance on room clear"), "cor": (230, 230, 245)},
    {"id": "amuleto_mares", "nome": ("Amuleto das Marés", "Tide Amulet"), "enigma": ("A maré renova o corpo ao atravessar...", "The tide restores the body on crossing..."), "desc": ("Cura ½ coração a cada 3 salas limpas", "Heals ½ heart every 3 cleared rooms"), "cor": (70, 215, 195)},
    {"id": "olho_abismo", "nome": ("Olho do Abismo", "Abyss Eye"), "enigma": ("Vê fraquezas invisíveis nas sombras...", "Sees unseen weaknesses in the shadows..."), "desc": ("20% crítico (2x) e revela Blade", "20% crit (2x dmg) & reveals Blade"), "cor": (195, 85, 255)}
]

ITENS_CAT = [
    {"id": "luneta", "rar": "comum", "cor": (218, 175, 65), "nome": ("Luneta de Latão", "Brass Spyglass"), "enigma": ("Seus olhos enxergam além da névoa...", "Your eyes see beyond the mist..."), "desc": ("+1 Dano | +18% Vel. Tiro", "+1 Dmg | +18% Shot Spd")},
    {"id": "rum", "rar": "comum", "cor": (95, 175, 75), "nome": ("Garrafa de Rum Velho", "Old Rum Bottle"), "enigma": ("A mira balança, mas o dedo não para...", "Aim wobbles, finger never stops..."), "desc": ("+35% Cadência | Tiros imprecisos", "+35% Fire Rate | Wobbly shots")},
    {"id": "limao", "rar": "comum", "cor": (235, 225, 50), "nome": ("Limão", "Lemon"), "enigma": ("Azedo o bastante para corroer o convés...", "Sour enough to corrode the deck..."), "desc": ("Deixa rastro ácido que fere e retarda", "Leaves acid trail hurting/slowing foes")},
    {"id": "chapeu_perd", "rar": "comum", "cor": (130, 95, 70), "nome": ("Chapéu de Perdedor", "Loser Hat"), "enigma": ("Atirar para frente é para covardes...", "Shooting forward is for cowards..."), "desc": ("Atira alternando pelos lados Esq/Dir", "Fires alternating Left/Right sides")},
    {"id": "tiro_preciso", "rar": "comum", "cor": (160, 200, 220), "nome": ("Tiro Preciso", "Precise Shot"), "enigma": ("Oito ventos guiam sua pólvora...", "Eight winds guide your powder..."), "desc": ("Mira travada em 8 direções", "Aim locked to 8 directions")},
    {"id": "bota", "rar": "incomum", "cor": (145, 90, 50), "nome": ("Bota de Contrabandista", "Smuggler Boot"), "enigma": ("Passos firmes em convés escorregadio...", "Firm steps on slippery decks..."), "desc": ("+1.1 Velocidade | Imune à lentidão", "+1.1 Speed | Slow immunity")},
    {"id": "coracao_coral", "rar": "incomum", "cor": (235, 75, 95), "nome": ("Coração de Coral", "Coral Heart"), "enigma": ("O mar endureceu seu peito...", "The sea hardened your chest..."), "desc": ("+1 Coração Máximo e cura 1 inteiro", "+1 Max Heart & heals 1 full heart")},
    {"id": "chiclete", "rar": "incomum", "cor": (245, 120, 185), "nome": ("Balas de Chiclete", "Bubblegum Bullets"), "enigma": ("Doces, grudentas e imparáveis...", "Sweet, sticky and unstoppable..."), "desc": ("Tiros quicam 2x (-0.4 dano)", "Shots bounce 2x (-0.4 dmg)")},
    {"id": "isca", "rar": "incomum", "cor": (85, 205, 165), "nome": ("Isca Torcida", "Twisted Bait"), "enigma": ("Nem o vento sabe para onde ela vai...", "Not even wind knows where it goes..."), "desc": ("Tiros fazem movimento em zigue-zague", "Shots travel in a zig-zag wave")},
    {"id": "chupeta", "rar": "incomum", "cor": (110, 195, 250), "nome": ("Chupeta", "Pacifier"), "enigma": ("Pequeno, birrento e rápido no gatilho...", "Tiny, cranky and fast on trigger..."), "desc": ("Encolhe hitbox e +22% cadência", "Shrinks hitbox & +22% fire rate")},
    {"id": "bala_prata", "rar": "incomum", "cor": (215, 225, 240), "nome": ("Bala de Prata", "Silver Bullet"), "enigma": ("Forjada para monstros do abismo...", "Forged for monsters of the abyss..."), "desc": ("1.5x dano em Bosses | -12% cadência", "1.5x Boss dmg | -12% fire rate")},
    {"id": "coroa_sabres", "rar": "incomum", "cor": (195, 205, 220), "nome": ("Coroa de Sabres", "Crown of Sabers"), "enigma": ("Quem te fere prova do próprio aço...", "Who hurts you tastes their own steel..."), "desc": ("Ao tomar dano: 4 espadas giram por 3s", "On hit: 4 spinning swords for 3s")},
    {"id": "polvora_negra", "rar": "raro", "cor": (75, 75, 85), "nome": ("Pólvora Negra", "Black Powder"), "enigma": ("Cheiro de enxofre e estilhaços...", "Smell of sulfur and shrapnel..."), "desc": ("Tiros maiores explodem ao acertar", "Larger shots explode on impact")},
    {"id": "arpao", "rar": "raro", "cor": (115, 235, 255), "nome": ("Arpão Fantasma", "Ghost Harpoon"), "enigma": ("Pedras e ossos não detêm sua fúria...", "Rocks and bones cannot stop your fury..."), "desc": ("Tiros atravessam inimigos e pedras", "Shots pierce enemies and rocks")},
    {"id": "detector", "rar": "raro", "cor": (95, 225, 110), "nome": ("Detector de Distância", "Range Detector"), "enigma": ("Quanto mais longe, maior o estrago...", "The further it goes, bigger the hit..."), "desc": ("Bala cresce enquanto viaja (até 2x)", "Bullet grows over distance (up to 2x)")},
    {"id": "soco", "rar": "raro", "cor": (235, 65, 65), "nome": ("Soco Retrátil", "Retractable Punch"), "enigma": ("Um gancho direto guardado na manga...", "A straight hook up your sleeve..."), "desc": ("+15% cadência | 11º tiro: 2x dano+empurrão", "+15% fire rate | 11th shot: 2x dmg+knock")},
    {"id": "halteres", "rar": "raro", "cor": (125, 135, 150), "nome": ("Halteres", "Dumbbells"), "enigma": ("Pesado como âncora, forte como maré...", "Heavy as anchor, strong as tide..."), "desc": ("+2 Dano, +2 Corações | Maior e mais lento", "+2 Dmg, +2 Hearts | Bigger & slower")},
    {"id": "veneno", "rar": "raro", "cor": (80, 235, 70), "nome": ("Bala Envenenada", "Poison Bullet"), "enigma": ("Uma gota verde basta para apodrecer...", "One green drop rots the flesh..."), "desc": ("Tiros verdes envenenam por 2s (escala dano)", "Green shots poison for 2s (scales dmg)")},
    {"id": "eletrica", "rar": "raro", "cor": (90, 220, 255), "nome": ("Balas Elétricas", "Electric Bullets"), "enigma": ("A tempestade salta de alma em alma...", "The storm leaps from soul to soul..."), "desc": ("Raio 50% em 3 alvos. Acumula: até 100% e 5", "50% bolt, 3 foes. Stacks: up to 100% and 5")},
    {"id": "mosquete", "rar": "lendario", "cor": (180, 125, 65), "nome": ("Mosquete Triplo", "Triple Musket"), "enigma": ("Três canos valem mais que um...", "Three barrels are better than one..."), "desc": ("Dispara 3 tiros em leque", "Fires 3 shots in a spread")},
    {"id": "asas", "rar": "lendario", "cor": (240, 245, 255), "nome": ("Asas de Albatroz", "Albatross Wings"), "enigma": ("Os abismos já não te prendem...", "The abyss no longer binds you..."), "desc": ("Concede voo sobre buracos e +0.6 vel.", "Grants flight over pits & +0.6 spd")},
    {"id": "terceiro_olho", "rar": "lendario", "cor": (185, 95, 245), "nome": ("Terceiro Olho", "Third Eye"), "enigma": ("A mente guia o chumbo até a carne...", "The mind guides lead to the flesh..."), "desc": ("Tiros perseguem inimigos | -15% cadência", "Homing bullets | -15% fire rate")},
    {"id": "visionario", "rar": "lendario", "cor": (255, 215, 85), "nome": ("Óculos do Visionário", "Visionary Glasses"), "enigma": ("O valor oculto das coisas se revela...", "The hidden value of things reveals..."), "desc": ("Revela a raridade oculta dos itens", "Reveals hidden rarity of items")},
    {"id": "ampulheta", "rar": "lendario", "cor": (220, 145, 65), "nome": ("Ampulheta do Caos", "Chaos Hourglass"), "enigma": ("O destino gira a cada trinta batidas...", "Fate spins every thirty beats..."), "desc": ("A cada 30s em luta: 1 de 5 eventos por 10s", "Every 30s in combat: 1 of 5 events for 10s")},
    {"id": "polvora_cresc", "rar": "lendario", "cor": (255, 110, 45), "nome": ("Pólvora Crescente", "Growing Powder"), "enigma": ("Quanto mais sangram, mais fracos ficam...", "The more they bleed, weaker they get..."), "desc": ("Dano sobe até 2x no mesmo tipo na sala", "Damage ramps up to 2x on same foe type")},
    {"id": "livro_kael", "rar": "lendario", "cor": (140, 65, 215), "nome": ("Grimório Submerso", "Sunken Grimoire"), "enigma": ("As páginas molhadas sussurram nomes dos que já caíram...", "Wet pages whisper the names of the fallen..."), "desc": ("Especial revive 3 mortos como aliados (-25% carga)", "Special revives 3 slain foes as allies (-25% charge)")}
]

PALETA_PIXEL = {
    '.': None, 'N': (20, 20, 24), 'M': (115, 70, 35), 'P': (165, 105, 55), 'L': (210, 145, 90),
    'S': (240, 185, 140), 'V': (185, 35, 35), 'O': (245, 205, 55), 'B': (248, 248, 248),
    'A': (75, 165, 230), 'C': (120, 225, 255), 'E': (50, 155, 110), 'R': (155, 85, 195),
    'G': (135, 145, 160), 'D': (220, 200, 135), 'F': (250, 120, 45), 'K': (70, 75, 88)
}

ARTE_CROSTER = [
    "........NNNNNN........", "......NNMMMMMMNN......", ".....NMMMMMMMMMMN.....", "....NMMMMMBBMMMMMN....",
    "....NMMMMMBBMMMMMN....", "...NNMMMMMMMMMMMMNN...", "..NNNNNNNNNNNNNNNNNN..", "....NMMSSSSSSSSMMN....",
    "...NMMSSBBSSSSNNNNN...", "...NMMSSBNSSSSNNNNN...", "...NMMPPPPPPPPPPPPN...", "...NMPPPPLLLLLLPPPN...",
    "....NMPPPLLLLLLPPN....", ".....NMPPPLLLLPPN.....", "......NMPPPPPPPN......", "....NNVVVVPPPPVVVVNN..",
    "...NVVVVVVPPPPVOVVVVN.", "..NVVVVVVVVPPVVVVVVVVN", "..NSSNVVVVVVVVVVVVNSSN", "..NSSNVVVNNNNNNVVVNSSN",
    "..NNNNVVNOOOOOONVVNNNN", "......NVVNNNNNNVVN....", "......NMMN....NMMN....", ".....NNNNN....NNNNN..."
]

ARTES_INIMIGOS = {
    "baiacu": [
        ".....N....N.....", "...N.NOOOON.N...", "..NNOOOOOOOONN..", ".NOOBBOOOOBBOON.",
        "NOOBNBOOOOBNBOON", "NOOOOOOOOOOOOOON", "NOOOONNNNNNOOOON", ".NOOOOOOOOOOOON.",
        "..NNOOOOOOOONN..", "...N.NOOOON.N...", ".....N....N.....", "................"
    ],
    "marujo": [
        "....NNNNNNNN....", "...NVVVVVVVVN...", "..NNNNNNNNNNNN..", "...NSSSSSSSSN...",
        "..NNSBNSBNNNN...", "...NSSSSSSSSN...", "..NNVVVVVVVVNNEE", ".NVVVVOOOOVVVNEE",
        ".NSSNVVVVVVNSSNN", "..NNMMMMMMMMNN..", "....NMM..MMN....", "...NNNN..NNNN..."
    ],
    "gaivota": [
        "NN............NN", "NNN...NNNN...NNN", "NNNN.NBBBBNN.NNN", ".NNNNNBVNBVNNNN.",
        "..NNBBBBBBBBNN..", "...NNBBOOBBNN...", ".....NOOOON.....", "......NNNN......",
        "....NN....NN....", "................", "................", "................"
    ],
    "barba": [
        ".......NF.......", "......NOON......", "....NNNNNNNN....", "...NVVVVVVVVN...",
        "..NVVVOOVVVVVN..", "...NVVVVVVVVN...", "....NMMMMMMN....", "...NMMSBNSBMN...",
        "....NMMMMMMN....", "....NMM..MMN....", "...NNNN..NNNN...", "................"
    ],
    "lude": [
        "....NNNNNNNN....", "...NAAAAAAAAAN..", "..NNNNNNNNNNNN..", "...NSSSSSSSSN...",
        "...NSBNSBNNNN...", "....NMMMMMMN..GG", "..NNAAAAAAAAANGG", ".NAANAAAAAAANGGG",
        "..NNMMMMMMMMNG..", "....NMM..MMN....", "...NNNN..NNNN...", "................"
    ],
    "chaos": [
        "....NNNNNNNN....", "...NBBBBBBBBN...", "..NBBBBBBBBBBN..", "..NBBNNBBNNBBN..",
        "..NBBNNBBNNBBN..", "...NBBBBBBBBN...", "....NBNBNBNB....", ".....NNNNNN.....",
        "...NNBBBBBBNN...", "..NBBNNNNNNBBN..", "....NBB..BBN....", "...NNNN..NNNN..."
    ],
    "whioky": [
        "....NNNNNNNN....", "...NVVVVVVVVN...", "..NNNNNNNNNNNN..", "...NBBBBBBBBN...",
        "...NBNBBBNBNN...", "....NNNNNNNN..BB", "..NNVVVVVVVVNNBB", ".NVVNVVVVVVNVVNB",
        "....NBBBBBBBN...", "....NBB..BBN....", "...NNNN..NNNN...", "................"
    ],
    "speok": [
        "....NNNNNNNN....", "...NEEEEEEEEEN..", "..NEEEEEEEEEEEN.", "..NEBBNEEBBNEE..",
        "..NEEEEEEEEEEEN.", "...NEEEEEEEEENGG", "..NEEEEEEEEENGGG", ".NEENEENEENEENG.",
        ".NEEN.NEEN.NEEN.", "................", "................", "................"
    ],
    "blade": [
        "....NNNNNNNN....", "...NCCCCCCCCCN..", "..NCCCCCCCCCCCN.", "..NCBBNCCCBBNCC.",
        "..NCCCCCCCCCCCN.", "..NCCCCCCCCCCCN.", "...NCCCCCCCCCN..", "....NCCCCCCCN...",
        ".....NCCCCCN....", "......NCCCN.....", ".......NCN......", "................"
    ],
    "jorge": [
        "....NNNNNNNN....", "...NRRRRRRRRN...", "..NRRRRRRRRRRN..", "..NRSSSSSSSSRN..",
        "..NRSBNSBNNNN...", "...NRRRRRRRRN...", "..NRRROOOORRRN..", ".NRRNRRRRRRNRRN.",
        "...NRRRRRRRRN...", "....NRR..RRN....", "...NNNN..NNNN...", "................"
    ]
}

ARTES_INIMIGOS.update({
    "davy": [
        "....NNNNNNNN....", "...NMMMMMMMMN...", "..NMPPPPPPPPMN..", ".NMMPSSSSSSPPMN.",
        ".NMMPSBNSBMPPMN.", "..NMPPPPPPPPMN..", ".NMPPPPPPPPPPMN.", ".NMPNMMMMMMNPMN.",
        "...NMMMMMMMMN...", "....NMM..MMN....", "...NNNN..NNNN...", "................"
    ],
    "mumia": [
        "....NNNNNNNN....", "...NDDDDDDDDN...", "..NDDDDDDDDDDN..", "..NDDVVNNVVDDN..",
        "..NDDDDDDDDDDN..", "..NDDDDDDDDDDN..", ".NDDDDDDDDDDDDN.", ".NDDNDDDDDDNDDN.",
        "...NDDDDDDDDN...", "....NDD..DDN....", "...NNNN..NNNN...", "................"
    ],
    "jester": [
        "..NN...NN...NN..", ".NRRN.NOON.NRRN.", "..NNRRRRRRRRNN..", "...NSSSSSSSSN...",
        "...NSBNSBNNNN...", "...NRRROOORRRN..", "..NRRRRRRRRRRRN.", ".NRRNRRRRRRNRRN.",
        "...NRRR..RRRN...", "...NNNN..NNNN...", "................", "................"
    ],
    "caixao": [
        "....NNNNNNNN....", "...NMMMMMMMMN...", "..NMMPPPPPPMMN..", ".NMMPPOOOOPPMMN.",
        ".NMMPOOOOOOPMMN.", ".NMMPPOOOOPPMMN.", ".NMMPPPPPPPPMMN.", "..NMMPPPPPPMMN..",
        "...NMMMMMMMMN...", "....NNNNNNNN....", "................", "................"
    ]
})

ALIASES_IMGS = {
    "corte.jpg": ["cortar.jpg"],
    "culpa.jpg": ["cupa.jpg"],
    "croster_cut_2.jpg": ["croter_cut_2.jpg"],
}

def _carregar_img_limpa(nome_arq, cortar_topo=True):
    etapa(nome_arq)
    base_nomes = [nome_arq] + ALIASES_IMGS.get(nome_arq.lower(), [])
    nomes = []
    for bn in base_nomes:
        raiz_bn, ext_bn = os.path.splitext(bn)
        exts_ordem = [".png", ext_bn, ".jog", ".jpeg", ".jpg"] if ext_bn.lower() in (".jpg", ".jpeg", ".jog", ".png") else [ext_bn]
        for ex_o in exts_ordem:
            cand_base = raiz_bn + ex_o
            for cand_n in (cand_base, cand_base.lower(), cand_base.capitalize()):
                if cand_n not in nomes:
                    nomes.append(cand_n)
    for n in nomes:
        if n in IMAGENS_EMBUTIDAS:
            raw_b64 = base64.b64decode(IMAGENS_EMBUTIDAS[n])
            try:
                raw_bytes = zlib.decompress(raw_b64)
            except zlib.error:
                raw_bytes = raw_b64
            raw = pygame.image.load(io.BytesIO(raw_bytes), n).convert_alpha()
            w, h = raw.get_size()
            if not cortar_topo: return raw
            rec = pygame.Surface((w, int(h * 0.69)), pygame.SRCALPHA)
            rec.blit(raw, (0, 0), (0, int(h * 0.18), w, int(h * 0.69)))
            return rec
    caminhos = []
    for n in nomes:
        caminhos.extend([
            os.path.join(PASTA_IMGS, n),
            os.path.join(BASE_DIR, "Imagens OS_thechest", n),
            os.path.join(BASE_DIR, n),
            os.path.join("/storage/emulated/0/Download/OS_the_chest_versões.py/Imagens OS_thechest", n),
            os.path.join("/storage/emulated/0/Download/Imagens OS_thechest", n)
        ])
    if "ANDROID_ARGUMENT" in os.environ:
        # o Android não deixa o app abrir arquivos da pasta Download
        caminhos = [c for c in caminhos if c.startswith(BASE_DIR)]
    arq = next((c for c in caminhos if os.path.exists(c)), None)
    if not arq: return None
    raw = pygame.image.load(arq).convert_alpha()
    w, h = raw.get_size()
    if not cortar_topo:
        return raw
    rec = pygame.Surface((w, int(h * 0.69)), pygame.SRCALPHA)
    rec.blit(raw, (0, 0), (0, int(h * 0.18), w, int(h * 0.69)))
    return rec

def _carregar_corte_vanne(tam):
    raw = _carregar_img_limpa("corte.jpg", cortar_topo=False)
    if raw is None: return None
    peq = pygame.transform.scale(raw, (128, 72)).convert_alpha()
    for y in range(72):
        for x in range(128):
            r, g, b, a = peq.get_at((x, y))
            if a == 0: continue
            brilho = max(r, g, b)
            alfa = 0 if brilho < 24 else min(a, int(brilho * 1.15))
            peq.set_at((x, y), (min(255, r + 20), min(255, g + 35), 255, alfa))
    br = peq.get_bounding_rect()
    if br.width > 4 and br.height > 4:
        rec = peq.subsurface(br).copy()
        return pygame.transform.scale(rec, tam)
    return None

def _extrair_ilhas_sheet(surf, max_ilhas, tam=None):
    if surf is None: return []
    gw, gh = 220, 72
    peq = pygame.transform.scale(surf, (gw, gh)).convert_alpha()
    tem_alfa = any(peq.get_at((cx_a, cy_a))[3] < 240 for cx_a in (1, gw - 2) for cy_a in (1, gh - 2))
    if not tem_alfa:
        for y in range(gh):
            for x in range(gw):
                cr, cg, cb, _ = peq.get_at((x, y))
                if cr > 175 and cg > 175 and cb > 175 and (max(cr, cg, cb) - min(cr, cg, cb) < 30):
                    peq.set_at((x, y), (0, 0, 0, 0))
    vis = set()
    caixas = []
    for y in range(gh):
        for x in range(gw):
            if (x, y) in vis or peq.get_at((x, y))[3] == 0: continue
            fila = [(x, y)]; vis.add((x, y))
            min_x = max_x = x; min_y = max_y = y; qtd = 0
            while fila:
                cx, cy = fila.pop(); qtd += 1
                if cx < min_x: min_x = cx
                if cx > max_x: max_x = cx
                if cy < min_y: min_y = cy
                if cy > max_y: max_y = cy
                for dx, dy in [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,-1),(-1,1),(1,1)]:
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < gw and 0 <= ny < gh and (nx, ny) not in vis and peq.get_at((nx, ny))[3] > 0:
                        vis.add((nx, ny)); fila.append((nx, ny))
            if qtd >= 45 and (max_y - min_y) >= 14:
                caixas.append((min_x, min_y, max_x - min_x + 1, max_y - min_y + 1))
    caixas.sort(key=lambda b: b[0])
    out = []
    for bx, by, bw, bh in caixas[:max_ilhas]:
        rec = peq.subsurface(pygame.Rect(bx, by, bw, bh)).copy()
        out.append(pygame.transform.scale(rec, tam) if tam else rec)
    return out

def _extrair_quadros_sheet(surf, cols, rows=1, tam=None):
    if surf is None: return []
    w, h = surf.get_size()
    cw, ch = w // cols, h // rows
    out = []
    for r in range(rows):
        for c in range(cols):
            sub = surf.subsurface(pygame.Rect(c * cw, r * ch, cw, ch)).copy()
            peq = pygame.transform.scale(sub, (64, 64)).convert_alpha()
            ja_transparente = any(peq.get_at((cx_a, cy_a))[3] < 240 for cx_a in (0, 2, 61, 63) for cy_a in (0, 2, 61, 63))
            if not ja_transparente:
                cantos_claros = []
                for cx_p in (1, 2, 3, 60, 61, 62):
                    for cy_p in (1, 2, 3, 60, 61, 62):
                        if cx_p in (1, 2, 3) or cx_p in (60, 61, 62):
                            if cy_p in (1, 2, 3) or cy_p in (60, 61, 62):
                                cor_c = peq.get_at((cx_p, cy_p))
                                cr_c, cg_c, cb_c = cor_c[0], cor_c[1], cor_c[2]
                                if cr_c > 165 and cg_c > 165 and cb_c > 165 and (max(cr_c, cg_c, cb_c) - min(cr_c, cg_c, cb_c) < 32):
                                    cantos_claros.append((cr_c, cg_c, cb_c))
                # Flood-fill a partir das 4 bordas preservando pixels internos do sprite
                vis = bytearray(64 * 64)
                fila = ([(x, 0) for x in range(64)] + [(x, 63) for x in range(64)] +
                        [(0, y) for y in range(64)] + [(63, y) for y in range(64)])
                while fila:
                    fx, fy = fila.pop()
                    if fx < 0 or fx >= 64 or fy < 0 or fy >= 64: continue
                    idx_v = fy * 64 + fx
                    if vis[idx_v]: continue
                    vis[idx_v] = 1
                    cr, cg, cb, _ = peq.get_at((fx, fy))
                    dif_rgb = max(cr, cg, cb) - min(cr, cg, cb)
                    eh_neutro_claro = (cr > 175 and cg > 175 and cb > 175 and dif_rgb < 28)
                    eh_canto = (dif_rgb < 32 and any(abs(cr - bg[0]) <= 28 and abs(cg - bg[1]) <= 28 and abs(cb - bg[2]) <= 28 for bg in cantos_claros))
                    eh_borda_div = (fx in (0, 1, 62, 63) or fy in (0, 1, 62, 63)) and (
                        (cr < 85 and cg < 85 and cb < 85 and dif_rgb < 24) or
                        (cr > 155 and cg > 155 and cb > 155 and dif_rgb < 28)
                    )
                    if eh_neutro_claro or eh_canto or eh_borda_div:
                        peq.set_at((fx, fy), (0, 0, 0, 0))
                        fila.append((fx + 1, fy))
                        fila.append((fx - 1, fy))
                        fila.append((fx, fy + 1))
                        fila.append((fx, fy - 1))
            br = peq.get_bounding_rect()
            if br.width > 3 and br.height > 3:
                rec = peq.subsurface(br).copy()
                out.append(pygame.transform.scale(rec, tam) if tam else rec)
            else:
                out.append(None)
    return out

def _extrair_cenas_2x2(nome_arq, tam):
    surf = _carregar_img_limpa(nome_arq, cortar_topo=False)
    if surf is None: return []
    w, h = surf.get_size()
    cw, ch = w // 2, h // 2
    out = []
    for r in range(2):
        for c in range(2):
            sub = surf.subsurface(pygame.Rect(c * cw + 6, r * ch + 6, cw - 12, ch - 12)).copy()
            out.append(pygame.transform.scale(sub, tam))
    return out

def _criar_versao_culpa(surf):
    s = surf.copy()
    w, h = s.get_size()
    s.fill((95, 75, 115, 255), special_flags=pygame.BLEND_RGBA_MULT)
    pygame.draw.rect(s, (10, 8, 14, 255), (int(w * 0.25), int(h * 0.24), int(w * 0.50), max(6, int(h * 0.14))))
    return s

def carregar_banco_artes_v7(tile_size, W, H):
    tam_p = (tile_size * 2, tile_size * 2)
    tam_i = (int(tile_size * 1.35), int(tile_size * 1.35))
    tam_b = (int(tile_size * 2.9), int(tile_size * 2.9))
    tam_ic = (26, 26)
    tam_cut = (min(W - 48, 580), int(min(W - 48, 580) * 0.56))
    banco = {"pers": {}, "culpa": {}, "ini": {}, "boss": {}, "itens": {}, "colares": {}, "objs": {}, "drops": {}, "cuts": {}, "rush_cuts": {}, "culpa_cuts": []}

    sp_corte_v = _carregar_corte_vanne((int(tile_size * 3.2), int(tile_size * 2.0)))
    if sp_corte_v: banco["objs"]["corte_vanne"] = sp_corte_v
    img_vd = _carregar_img_limpa("vendedor.jpg", cortar_topo=False)
    if img_vd:  # esquerda: andares 1-5; direita: andares 6-10
        meio_v = img_vd.get_width() // 2
        vendedores = []
        for x_v in (0, meio_v):
            parte = img_vd.subsurface(pygame.Rect(x_v, 0, meio_v, img_vd.get_height())).copy()
            parte = parte.subsurface(parte.get_bounding_rect(min_alpha=100)).copy()
            alt_v = int(tile_size * 1.8)
            vendedores.append(pygame.transform.smoothscale(parte, (parte.get_width() * alt_v // parte.get_height(), alt_v)))
        banco["objs"]["vendedor"] = vendedores
    img_alc = _carregar_img_limpa("alcapao.jpg", cortar_topo=False)
    if img_alc:  # metade esquerda: fechado; metade direita: aberto
        meio = img_alc.get_width() // 2
        quadros_a = []
        for x_a in (0, meio):
            parte = img_alc.subsurface(pygame.Rect(x_a, 0, meio, img_alc.get_height())).copy()
            quadros_a.append(parte.subsurface(parte.get_bounding_rect(min_alpha=100)).copy())
        escala_a = tile_size * 1.8 / quadros_a[0].get_width()  # mesma escala nos dois
        banco["objs"]["alcapao"] = [pygame.transform.smoothscale(q, (int(q.get_width() * escala_a), int(q.get_height() * escala_a))) for q in quadros_a]
    img_sab = _carregar_img_limpa("sabre.jpg", cortar_topo=False)
    if img_sab:
        sab = img_sab.subsurface(img_sab.get_bounding_rect(min_alpha=100)).copy()
        alt_s = int(tile_size * 1.0)
        banco["objs"]["sabre"] = pygame.transform.smoothscale(sab, (max(1, sab.get_width() * alt_s // sab.get_height()), alt_s))
    img_raio = _carregar_img_limpa("raio.jpg", cortar_topo=False)
    if img_raio: banco["objs"]["raio"] = separar_frames_raio(img_raio)
    q_refil = _extrair_quadros_sheet(_carregar_img_limpa("refil.jpg"), 2, 1, (int(tile_size * 1.4), int(tile_size * 1.4)))
    if any(q_refil): banco["objs"]["refil"] = q_refil

    for p_nome in ["Croster", "Vanne", "Mirella", "Barnaby", "Kael"]:
        low = p_nome.lower()
        q_fb = _extrair_quadros_sheet(_carregar_img_limpa(f"{low}.jpg"), 2, 1, tam_p)
        q_wk = _extrair_quadros_sheet(_carregar_img_limpa(f"{low}_2.jpg"), 4, 1, tam_p)
        frente = q_fb[0] if len(q_fb) > 0 and q_fb[0] else None
        costas = q_fb[1] if len(q_fb) > 1 and q_fb[1] else frente
        walk = [x for x in q_wk if x is not None]
        if frente:
            banco["pers"][p_nome] = {
                "dir": frente, "esq": pygame.transform.flip(frente, True, False), "costas": costas,
                "walk_dir": walk if walk else [frente],
                "walk_esq": [pygame.transform.flip(w, True, False) for w in walk] if walk else [pygame.transform.flip(frente, True, False)]
            }
            banco["culpa"][p_nome] = _criar_versao_culpa(frente)
        c1 = _extrair_cenas_2x2(f"{low}_cut.jpg", tam_cut)
        c2 = _extrair_cenas_2x2(f"{low}_cut_2.jpg", tam_cut)
        if c1 or c2: banco["cuts"][p_nome] = c1 + c2
        cr = _extrair_cenas_2x2(f"{low}_rush.jpg", tam_cut)
        if cr: banco["rush_cuts"][p_nome] = cr

    banco["culpa_cuts"] = _extrair_cenas_2x2("culpa.jpg", tam_cut) + _extrair_cenas_2x2("culpa_2.jpg", tam_cut)

    mapa_ini = [
        ("whioky", "whioky.jpg", "whioky_2.jpg", 2, 4, [0, 1], [2, 3]),
        ("speok", "speok.jpg", "speok_2.jpg", 2, 4, [0, 1], [2, 3]),
        ("blade", "blade.jpg", "blade_2.jpg", 2, 2, [0], [1]),
        ("lude", "lude.jpg", "lude_2.jpg", 2, 4, [0, 1], [2, 3]),
        ("chaos", "chaos.jpg", "chaos_2.jpg", 2, 4, [0, 1], [2, 3]),
        ("davy", "davy.jpg", "davy_2.jpg", 2, 4, [0, 1], [2, 3]),
        ("jorge", "jorge.jpg", "jorge_2.jpg", 2, 4, [0, 1], [2, 3]),
        ("jester", "jester.jpg", "jester_2.jpg", 3, 4, [0, 1], [2, 3]),
        ("baiacu", "baiacu_normal.jpg", "baiacu_2.jpg", 2, 4, [0, 1], [2, 3]),
        ("marujo", "marujo.jpg", "marujo_2.jpg", 2, 4, [0, 1, 2], [3]),
        ("gaivota", "gaivota.jpg", "gaivota_2.jpg", 2, 4, [0, 1], [2, 3]),
        ("barba", "barba_pol.jpg", "barba_pol_2.jpg", 2, 4, [0, 1, 2], [3]),
        ("mumia", "mumia.jpg", "mumia_2.jpg", 2, 2, [0, 1], [0, 1])
    ]
    for iid, f_est, f_ani, c_est, c_ani, idx_w, idx_a in mapa_ini:
        q1 = _extrair_quadros_sheet(_carregar_img_limpa(f_est), c_est, 1, tam_i)
        q2 = _extrair_quadros_sheet(_carregar_img_limpa(f_ani), c_ani, 1, tam_i)
        est_ok = [x for x in q1 if x]
        walk_ok = [q2[i] for i in idx_w if i < len(q2) and q2[i]]
        atk_ok = [q2[i] for i in idx_a if i < len(q2) and q2[i]]
        banco["ini"][iid] = {"est": est_ok, "walk": walk_ok or est_ok, "atk": atk_ok or walk_ok or est_ok}

    # Cobrinhas da Medusa: cobra = frente e costas, cobra_2 = 4 passos vistos de cima
    for chave_c, arq_c, n_c in [("est", "cobra.jpg", 2), ("walk", "cobra_2.jpg", 4)]:
        folha_c = _carregar_img_limpa(arq_c, cortar_topo=False)
        if folha_c is None: continue
        larg_c = folha_c.get_width() // n_c
        partes = []
        for k_c in range(n_c):
            parte = folha_c.subsurface(pygame.Rect(k_c * larg_c, 0, larg_c, folha_c.get_height())).copy()
            partes.append(parte.subsurface(parte.get_bounding_rect(min_alpha=100)).copy())
        lado_c = max(max(q.get_size()) for q in partes)  # quadrado, para não deformar
        quadros_c = []
        for q in partes:
            base_c = pygame.Surface((lado_c, lado_c), pygame.SRCALPHA)
            base_c.blit(q, q.get_rect(center=(lado_c // 2, lado_c // 2)))
            quadros_c.append(pygame.transform.smoothscale(base_c, tam_i))
        banco["ini"].setdefault("snake_boss", {"est": [], "walk": [], "atk": []})[chave_c] = quadros_c

    q_j25 = _extrair_quadros_sheet(_carregar_img_limpa("jorge_2.5.jpg"), 2, 1, tam_i)
    if any(q_j25): banco["ini"]["jorge_moeda"] = [x for x in q_j25 if x]
    q_fogo = _extrair_quadros_sheet(_carregar_img_limpa("marujo_fogo.jpg"), 1, 1, (int(tile_size * 1.1), int(tile_size * 0.9)))
    if any(q_fogo): banco["objs"]["fogo"] = q_fogo[0]
    q_anc = _extrair_quadros_sheet(_carregar_img_limpa("ancora.jpg", cortar_topo=False), 1, 1, (int(tile_size * 0.85), int(tile_size * 0.85)))
    if any(q_anc): banco["objs"]["ancora"] = q_anc[0]
    q_chn = _extrair_quadros_sheet(_carregar_img_limpa("chain.jpg", cortar_topo=False), 1, 1, (int(tile_size * 0.45), int(tile_size * 0.45)))
    if any(q_chn): banco["objs"]["chain"] = q_chn[0]
    q_tnt = _extrair_quadros_sheet(_carregar_img_limpa("bola_tinta.jpg"), 1, 1, (int(tile_size * 0.8), int(tile_size * 0.8)))
    if any(q_tnt): banco["objs"]["tinta"] = q_tnt[0]

    mapa_boss = [
        ("minotauro", "minota.jpg", "minota_2.jpg", 3, 4),
        ("aranha", "aranha.jpg", "aranha_2.jpg", 3, 4),
        ("cerberus", "cerberus.jpg", "cerberus_2.jpg", 3, 2),
        ("dragao", "dragon.jpg", "dragon_2.jpg", 2, 3)
    ]
    for bid, f_b1, f_b2, cb1, cb2 in mapa_boss:
        qb1 = _extrair_quadros_sheet(_carregar_img_limpa(f_b1), cb1, 1, tam_b)
        qb2 = _extrair_quadros_sheet(_carregar_img_limpa(f_b2), cb2, 1, tam_b)
        banco["boss"][bid] = {"est": [x for x in qb1 if x], "ani": [x for x in qb2 if x]}

    qm1 = _extrair_ilhas_sheet(_carregar_img_limpa("medusa.jpg"), 3, tam_b)
    qm2 = _extrair_ilhas_sheet(_carregar_img_limpa("medusa_2.jpg"), 4, tam_b)
    banco["boss"]["medusa"] = {"est": qm1 or qm2, "ani": qm2 or qm1}

    qb_dr25 = _extrair_quadros_sheet(_carregar_img_limpa("dragon_2.5.jpg"), 1, 1, tam_b)
    if any(qb_dr25): banco["boss"]["dragao_atk"] = qb_dr25[0]
    q_tent = _extrair_quadros_sheet(_carregar_img_limpa("tentaculo.jpg"), 2, 1, (int(tile_size * 1.8), int(tile_size * 2.4)))
    if any(q_tent): banco["boss"]["kraken_t"] = {"est": [x for x in q_tent if x], "ani": [x for x in q_tent if x]}

    q_kr1 = _extrair_quadros_sheet(_carregar_img_limpa("kraken.jpg"), 3, 1, (int(tile_size * 3.8), int(tile_size * 3.8)))
    q_kr2 = _extrair_quadros_sheet(_carregar_img_limpa("kraken_2.jpg"), 2, 1, (int(tile_size * 3.8), int(tile_size * 3.8)))
    q_kr25 = _extrair_quadros_sheet(_carregar_img_limpa("kraken_2.5.jpg"), 1, 1, (int(tile_size * 3.8), int(tile_size * 3.8)))
    if any(q_kr1):
        banco["boss"]["kraken_full"] = {
            "est": [x for x in q_kr1 if x],
            "ani": [x for x in (q_kr2 + q_kr25) if x] or [x for x in q_kr1 if x]
        }

    sheets_itens = [
        ("itens.jpg", 3, 2, ["polvora_negra", "arpao", "detector", "soco", "halteres", "veneno"]),
        ("itens_2.jpg", 4, 2, ["eletrica", "mosquete", "asas", "terceiro_olho", "visionario", "ampulheta", "polvora_cresc", None]),
        ("itens_3.jpg", 3, 2, ["luneta", "rum", "limao", "chapeu_perd", "tiro_preciso", "bota"]),
        ("itens_4.jpg", 3, 2, ["coracao_coral", "chiclete", "isca", "chupeta", "bala_prata", "coroa_sabres"])
    ]
    for arq_it, ci, ri, ids_it in sheets_itens:
        q_it = _extrair_quadros_sheet(_carregar_img_limpa(arq_it, cortar_topo=False), ci, ri, tam_ic)
        for idx_i, iid in enumerate(ids_it):
            if iid and idx_i < len(q_it) and q_it[idx_i]: banco["itens"][iid] = q_it[idx_i]
    q_lk = _extrair_quadros_sheet(_carregar_img_limpa("livro_kael.jpg", cortar_topo=False), 1, 1, tam_ic)
    if any(q_lk): banco["itens"]["livro_kael"] = q_lk[0]

    q_col = _extrair_quadros_sheet(_carregar_img_limpa("colar.jpg", cortar_topo=False), 2, 2, tam_ic)
    for idx_c, cid in enumerate(["polvora_conc", "bussola_comb", "pederneira", "dente_tubarao"]):
        if idx_c < len(q_col) and q_col[idx_c]: banco["colares"][cid] = q_col[idx_c]
    for cid, arq_c in [("amuleto_mares", "colar_mares.jpg"), ("olho_abismo", "colar_abismo.jpg")]:
        q_c1 = _extrair_quadros_sheet(_carregar_img_limpa(arq_c, cortar_topo=False), 1, 1, tam_ic)
        if any(q_c1): banco["colares"][cid] = q_c1[0]

    q_bau = _extrair_quadros_sheet(_carregar_img_limpa("bau.jpg"), 2, 1, (int(tile_size * 1.35), int(tile_size * 1.35)))
    if any(q_bau): banco["objs"]["bau"] = q_bau
    q_ped = _extrair_quadros_sheet(_carregar_img_limpa("pedra.jpg", cortar_topo=False), 1, 1, (tile_size, tile_size))
    if any(q_ped): banco["objs"]["pedra"] = q_ped[0]
    q_drp = _extrair_quadros_sheet(_carregar_img_limpa("dropaveis.jpg", cortar_topo=False), 3, 1, (22, 22))
    for idx_d, did in enumerate(["meio_cor", "coracao", "moeda"]):
        if idx_d < len(q_drp) and q_drp[idx_d]: banco["drops"][did] = q_drp[idx_d]
    return banco

def gerar_sprites_inimigos(tile_size):
    tam = int(tile_size * 1.25)
    sprites = {}
    for nome, matriz in ARTES_INIMIGOS.items():
        h_m, w_m = len(matriz), len(matriz[0])
        s = pygame.Surface((w_m, h_m), pygame.SRCALPHA)
        for y, lin in enumerate(matriz):
            for x, ch in enumerate(lin):
                cor = PALETA_PIXEL.get(ch)
                if cor: s.set_at((x, y), cor)
        sprites[nome] = pygame.transform.scale(s, (tam, tam))
    return sprites

class SistemaAudio:
    def __init__(self):
        self.ativo = True; self.sfx_on = True; self.audio_on = True; self.sons = {}
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self._gerar_arquivos()
        except Exception:
            self.ativo = False

    def _criar_wav(self, caminho, duracao, freq_ini, freq_fim, tipo="quadrada", vol=0.25):
        if os.path.exists(caminho): return
        sr = 22050; n = int(sr * duracao)
        with wave.open(caminho, "w") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
            frames = bytearray(); fase = 0.0
            for i in range(n):
                t = i / max(1, n); f = freq_ini + (freq_fim - freq_ini) * t; fase += f / sr
                if tipo == "quadrada": val = 1.0 if (fase % 1.0) < 0.5 else -1.0
                elif tipo == "ruido": val = random.uniform(-1.0, 1.0)
                else: val = math.sin(2 * math.pi * fase)
                amp = int(32767 * vol * (1.0 - t * 0.85) * val)
                frames.extend(struct.pack("<h", max(-32767, min(32767, amp))))
            wf.writeframes(bytes(frames))

    def _criar_musica(self, caminho):
        if os.path.exists(caminho): return
        sr = 22050; notas = [220, 261, 329, 293, 220, 196, 220, 246, 261, 329, 392, 329, 293, 261, 246, 196]
        with wave.open(caminho, "w") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); frames = bytearray()
            for freq in notas:
                n = int(sr * 0.28)
                for i in range(n):
                    t = i / n
                    val = math.sin(2 * math.pi * freq * (i / sr)) * 0.6 + (0.4 if ((freq * i / sr) % 1.0) < 0.5 else -0.4)
                    amp = int(32767 * 0.11 * (1.0 - t * 0.4) * val)
                    frames.extend(struct.pack("<h", max(-32767, min(32767, amp))))
            wf.writeframes(bytes(frames))

    def _gerar_arquivos(self):
        os.makedirs(PASTA_SONS, exist_ok=True)
        defs = {"tiro": ("tiro.wav", 0.14, 520, 110, "ruido", 0.30), "acerto": ("acerto.wav", 0.09, 300, 140, "quadrada", 0.22),
                "morte": ("morte.wav", 0.22, 240, 65, "quadrada", 0.28), "dano": ("dano.wav", 0.25, 180, 55, "ruido", 0.35),
                "porta": ("porta.wav", 0.28, 330, 660, "seno", 0.25), "explosao": ("explosao.wav", 0.35, 160, 40, "ruido", 0.40),
                "moeda": ("moeda.wav", 0.12, 700, 980, "seno", 0.22)}
        for k, (arq, d, fi, ff, tp, v) in defs.items():
            p = os.path.join(PASTA_SONS, arq); self._criar_wav(p, d, fi, ff, tp, v); self.sons[k] = pygame.mixer.Sound(p)
        p_bgm = os.path.join(PASTA_SONS, "bgm.wav"); self._criar_musica(p_bgm); pygame.mixer.music.load(p_bgm)

    def tocar(self, nome):
        if self.ativo and self.sfx_on and nome in self.sons: self.sons[nome].play()

    def atualizar_bgm(self):
        if not self.ativo: return
        if self.audio_on and not pygame.mixer.music.get_busy(): pygame.mixer.music.play(-1)
        elif not self.audio_on and pygame.mixer.music.get_busy(): pygame.mixer.music.stop()

CORACAO_FORMA = [".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."]

def desenhar_coracao(tela, x, y, est, esc=4):
    verm, esc_c, borda = (225, 40, 45), (55, 42, 48), (20, 18, 22)
    meio = len(CORACAO_FORMA[0]) // 2
    for r, lin in enumerate(CORACAO_FORMA):
        for c, ch in enumerate(lin):
            if ch == 'X':
                cor = verm if est == 2 else ((verm if c <= meio else esc_c) if est == 1 else esc_c)
                pygame.draw.rect(tela, borda, (x + c * esc - 1, y + r * esc - 1, esc + 2, esc + 2))
                pygame.draw.rect(tela, cor, (x + c * esc, y + r * esc, esc, esc))

def desenhar_hud_coracoes(tela, x_ini, y_ini, vida_meios, max_c, drops_imgs=None):
    for i in range(max_c):
        pts = vida_meios - (i * 2)
        est = 2 if pts >= 2 else (1 if pts == 1 else 0)
        if drops_imgs and est == 2 and "coracao" in drops_imgs:
            tela.blit(drops_imgs["coracao"], (x_ini + i * 28, y_ini))
        elif drops_imgs and est == 1 and "meio_cor" in drops_imgs:
            desenhar_coracao(tela, x_ini + i * 28, y_ini, 0, 3)
            tela.blit(drops_imgs["meio_cor"], (x_ini + i * 28, y_ini))
        else:
            desenhar_coracao(tela, x_ini + i * 28, y_ini, est, 3 if max_c > 6 else 4)

def _cifrar_save_texto(txt_json):
    raw = txt_json.encode("utf-8")
    cif = bytes(b ^ CHAVE_SAVE[i % len(CHAVE_SAVE)] for i, b in enumerate(raw))
    b64 = base64.b64encode(cif).decode("ascii")
    assinatura = hashlib.sha256(CHAVE_SAVE + raw).hexdigest()[:16]
    return f"OSCHEST_SEC_V1:{assinatura}:{b64}"

def _decifrar_save_texto(conteudo):
    conteudo = conteudo.strip()
    if conteudo.startswith("{"):
        return json.loads(conteudo)
    if not conteudo.startswith("OSCHEST_SEC_V1:"):
        return None
    partes = conteudo.split(":", 2)
    if len(partes) != 3: return None
    _, ass_lida, b64 = partes
    cif = base64.b64decode(b64.encode("ascii"))
    raw = bytes(b ^ CHAVE_SAVE[i % len(CHAVE_SAVE)] for i, b in enumerate(cif))
    ass_calc = hashlib.sha256(CHAVE_SAVE + raw).hexdigest()[:16]
    if ass_lida != ass_calc:
        return None
    return json.loads(raw.decode("utf-8"))

def carregar_saves():
    if not os.path.exists(ARQUIVO_SAVES):
        dados = {"1": None, "2": None, "3": None}
        salvar_dados(dados)
        return dados
    try:
        with open(ARQUIVO_SAVES, "r", encoding="utf-8") as f:
            dec = _decifrar_save_texto(f.read())
            if isinstance(dec, dict) and all(k in dec for k in ("1", "2", "3")):
                return dec
    except Exception:
        pass
    dados = {"1": None, "2": None, "3": None}
    salvar_dados(dados)
    return dados

def salvar_dados(dados):
    txt = json.dumps(dados, ensure_ascii=False)
    protegido = _cifrar_save_texto(txt)
    with open(ARQUIVO_SAVES, "w", encoding="utf-8") as f:
        f.write(protegido)

def criar_surface_pixel_croster(escala=7):
    w, h = len(ARTE_CROSTER[0]), len(ARTE_CROSTER)
    surf = pygame.Surface((w * escala, h * escala), pygame.SRCALPHA)
    for y, linha in enumerate(ARTE_CROSTER):
        for x, ch in enumerate(linha):
            cor = PALETA_PIXEL.get(ch)
            if cor: pygame.draw.rect(surf, cor, (x * escala, y * escala, escala, escala))
    return surf

def carregar_sprite_croster_2x2(tile_size):
    tam = (tile_size * 2, tile_size * 2)
    img_dir = pygame.transform.scale(criar_surface_pixel_croster(4), tam)
    w_b, h_b = img_dir.get_size()
    img_costas = pygame.Surface((w_b, h_b), pygame.SRCALPHA)
    for y in range(h_b):
        for x in range(w_b):
            r, g, b, a = img_dir.get_at((x, y))
            if a == 0: continue
            if r < 60 and g < 60 and b < 60: img_costas.set_at((x, y), (r, g, b, a))
            elif y < h_b * 0.28: img_costas.set_at((x, y), (110, 65, 32, 255))
            elif y < h_b * 0.54: img_costas.set_at((x, y), (155, 95, 48, 255))
            elif y < h_b * 0.85: img_costas.set_at((x, y), (165, 32, 32, 255))
            else: img_costas.set_at((x, y), (r, g, b, a))
    return img_dir, pygame.transform.flip(img_dir, True, False), img_costas

def gerar_andar(num, tipo_especial=None):
    if tipo_especial == "RUSH":
        salas = {(0, 0): "RUSH_INICIO", (0, -1): "RUSH_ARENA"}
        layouts = {(0, 0): "NORMAL", (0, -1): "GIGANTE"}
        return salas, layouts, None
    if tipo_especial == "CULPA":
        salas = {(0, 0): "CULPA_VAZIA", (0, -1): "CULPA_VAZIA", (1, -1): "CULPA_VAZIA", (1, -2): "CULPA_VAZIA", (0, -2): "CULPA_BOSS"}
        layouts = {p: "NORMAL" for p in salas}
        return salas, layouts, None

    meta = random.randint(6 + min(num, 6), 9 + min(num, 6) * 2)
    salas, fila, dirs = {(0, 0): "INICIO"}, [(0, 0)], [(0, -1), (0, 1), (-1, 0), (1, 0)]
    while len(salas) < meta and fila:
        at = random.choice(fila); random.shuffle(dirs); exp = False
        for dx, dy in dirs:
            nx, ny = at[0] + dx, at[1] + dy
            if (nx, ny) not in salas:
                salas[(nx, ny)] = "NORMAL"; fila.append((nx, ny)); exp = True
                if len(salas) >= meta: break
        if not exp: fila.remove(at)
    cand = sorted([p for p in salas if p != (0, 0)], key=lambda p: abs(p[0]) + abs(p[1]), reverse=True)
    salas[cand[0]] = "BOSS"
    rest = [p for p in cand if p != cand[0]]
    if rest:
        s_loja = random.choice(rest); salas[s_loja] = "LOJA"; rest.remove(s_loja)
    if rest and random.random() < 0.70:
        salas[random.choice(rest)] = "ITEM"
    layouts = {pos: ("NORMAL" if t != "NORMAL" else random.choice(["NORMAL", "GRANDE", "L"])) for pos, t in salas.items()}

    secreta_info = None
    if random.random() < 0.35:
        becos_grandes = []
        for pos, tp in salas.items():
            if tp == "NORMAL" and layouts[pos] == "GRANDE":
                viz = [(d, (pos[0] + dx, pos[1] + dy)) for d, (dx, dy) in [("N",(0,-1)),("S",(0,1)),("O",(-1,0)),("L",(1,0))] if (pos[0] + dx, pos[1] + dy) in salas]
                if len(viz) == 1:
                    livres_d = [(d, (pos[0] + dx, pos[1] + dy)) for d, (dx, dy) in [("N",(0,-1)),("S",(0,1)),("O",(-1,0)),("L",(1,0))] if (pos[0] + dx, pos[1] + dy) not in salas]
                    if livres_d: becos_grandes.append((pos, random.choice(livres_d)))
        if becos_grandes:
            orig_s, (dir_s, pos_sec) = random.choice(becos_grandes)
            salas[pos_sec] = "SECRETA"
            layouts[pos_sec] = "NORMAL"
            secreta_info = {"origem": orig_s, "dir": dir_s, "pos": pos_sec, "aberta": False}
    return salas, layouts, secreta_info

def criar_mapa_sala(tipo, layout, portais, andar=1, modo="HISTORIA"):
    # Arena do Kraken (história, andares 5 e 10): plataforma sem paredes e Boss do lado de fora
    arena = tipo == "BOSS" and modo == "HISTORIA" and andar in (5, 10)
    if arena: layout = "NORMAL"
    w, h = (25, 19) if layout == "GIGANTE" else ((23, 17) if layout in ["GRANDE", "L"] else (17, 13))
    paredes, portas, pedras, buracos = set(), {}, set(), set()
    if arena: w, h = 13, 9
    sem_parede_topo = arena  # na arena a borda existe só para colisão, não é desenhada
    for y in range(h):
        for x in range(w):
            if y == 0 or y == h - 1 or x == 0 or x == w - 1 or (layout == "L" and x >= w // 2 + 2 and y <= h // 2 - 1):
                paredes.add((x, y))
    if layout == "L":
        for x in range(w // 2 + 2, w): paredes.add((x, h // 2))
        for y in range(0, h // 2 + 1): paredes.add((w // 2 + 1, y))
    cx, cy = w // 2, h // 2
    if "N" in portais:
        px = w // 4 if layout == "L" else cx
        for dx in [-1, 0, 1]: paredes.discard((px + dx, 0)); portas[(px + dx, 0)] = "N"
    if "S" in portais:
        for dx in [-1, 0, 1]: paredes.discard((cx + dx, h - 1)); portas[(cx + dx, h - 1)] = "S"
    if "O" in portais:
        for dy in [-1, 0, 1]: paredes.discard((0, cy + dy)); portas[(0, cy + dy)] = "O"
    if "L" in portais:
        py = (h * 3) // 4 if layout == "L" else cy
        for dy in [-1, 0, 1]: paredes.discard((w - 1, py + dy)); portas[(w - 1, py + dy)] = "L"

    if tipo == "NORMAL":
        padrao = random.choice(["PILARES", "FOSSO_CENTRAL", "CANTOS", "LIMPA"])
        if layout == "L":
            if padrao in ["PILARES", "CANTOS"]: pedras.update({(4, 4), (4, h - 5), (w - 5, h - 5)})
            elif padrao == "FOSSO_CENTRAL": buracos.update({(5, h - 5), (6, h - 5), (5, h - 6)})
        else:
            if padrao == "PILARES": pedras.update({(4, 4), (w - 5, 4), (4, h - 5), (w - 5, h - 5)})
            elif padrao == "FOSSO_CENTRAL":
                for bx in range(cx - 1, cx + 2):
                    for by in range(cy - 1, cy + 2): buracos.add((bx, by))
            elif padrao == "CANTOS":
                pedras.update({(3, 3), (w - 4, 3), (3, h - 4), (w - 4, h - 4)})
                buracos.update({(5, cy), (w - 6, cy)})
    return w, h, paredes, portas, pedras, buracos, sem_parede_topo

def expulsar_de_buraco(gx, gy, w_s, h_s, paredes, pedras, buracos):
    ix, iy = int(gx), int(gy)
    if (ix, iy) not in buracos and (ix, iy) not in paredes and (ix, iy) not in pedras:
        return gx, gy
    melhor, d_min = (gx, gy), 999.0
    for y in range(1, h_s - 1):
        for x in range(1, w_s - 1):
            if (x, y) not in paredes and (x, y) not in pedras and (x, y) not in buracos:
                d = math.hypot((x + 0.5) - gx, (y + 0.5) - gy)
                if d < d_min:
                    d_min = d; melhor = (x + 0.5, y + 0.5)
    return melhor

TIPOS_INIMIGOS = [
    {"id": "baiacu", "nome": "Baiacu Inchado", "hp": 4, "vel": 0.9, "voa": False},
    {"id": "marujo", "nome": "Marujo Embriagado", "hp": 4, "vel": 1.6, "voa": False},
    {"id": "gaivota", "nome": "Gaivota Caolha", "hp": 3, "vel": 2.1, "voa": True},
    {"id": "barba", "nome": "Barba-Pólvora", "hp": 2, "vel": 3.2, "voa": False},
    {"id": "lude", "nome": "Lude (Âncora)", "hp": 5, "vel": 1.4, "voa": False},
    {"id": "chaos", "nome": "Chaos", "hp": 4, "vel": 1.5, "voa": False},
    {"id": "whioky", "nome": "Whioky", "hp": 4, "vel": 2.3, "voa": False},
    {"id": "speok", "nome": "Speok", "hp": 6, "vel": 1.9, "voa": False},
    {"id": "blade", "nome": "Blade", "hp": 3, "vel": 2.2, "voa": True},
    {"id": "jorge", "nome": "Jorge, o Ladrão", "hp": 3, "vel": 2.8, "voa": False},
    {"id": "davy", "nome": "Macaco Davy", "hp": 5, "vel": 1.3, "voa": False},
    {"id": "mumia", "nome": "Múmia", "hp": 4, "vel": 3.6, "voa": False},
    {"id": "jester", "nome": "Pirata Jester", "hp": 2, "vel": 1.8, "voa": False}
]

BOSSES_CAT = [
    {"id": "aranha", "nome": ("Aranha Abissal", "Abyssal Spider"), "tier": 1, "hp": 36, "cor": (135, 65, 175)},
    {"id": "minotauro", "nome": ("Minotauro da Âncora", "Anchor Minotaur"), "tier": 1, "hp": 44, "cor": (165, 95, 55)},
    {"id": "cerberus", "nome": ("Cerberus Marinho", "Sea Cerberus"), "tier": 1, "hp": 42, "cor": (85, 145, 195)},
    {"id": "kraken_t", "nome": ("Tentáculos do Kraken", "Kraken Tentacles"), "tier": 5, "hp": 60, "cor": (155, 60, 120)},
    {"id": "dragao", "nome": ("Dragão Esqueleto", "Skeleton Dragon"), "tier": 2, "hp": 62, "cor": (215, 215, 225)},
    {"id": "medusa", "nome": ("Medusa Abissal", "Abyssal Medusa"), "tier": 2, "hp": 58, "cor": (75, 185, 115)},
    {"id": "kraken_full", "nome": ("O Kraken Abissal", "The Abyssal Kraken"), "tier": 10, "hp": 140, "cor": (145, 45, 110)},
    {"id": "culpa_vanne", "nome": ("Vanne (Culpa)", "Vanne (Guilt)"), "tier": "culpa", "hp": 95, "cor": (145, 75, 195)},
    {"id": "culpa_mirella", "nome": ("Mirella (Culpa)", "Mirella (Guilt)"), "tier": "culpa", "hp": 95, "cor": (145, 75, 195)},
    {"id": "culpa_barnaby", "nome": ("Barnaby (Culpa)", "Barnaby (Guilt)"), "tier": "culpa", "hp": 95, "cor": (145, 75, 195)},
    {"id": "culpa_kael", "nome": ("Kael (Culpa)", "Kael (Guilt)"), "tier": "culpa", "hp": 95, "cor": (145, 75, 195)}
]

def criar_instancia_boss(b, andar, escala_b=1.0, bx_ini=8.5, by_ini=4.0):
    hp_tot = int((b["hp"] + (andar - 1) * 6) * escala_b)
    return {
        "id": b["id"], "nome": b["nome"], "hp": hp_tot, "max_hp": hp_tot, "cor": b["cor"],
        "x": bx_ini, "y": by_ini, "timer": 75, "estado": "idle", "sub": 0,
        "vx": 0.0, "vy": 0.0, "invul": False, "alvo_x": 8.5, "alvo_y": 6.5,
        "escala": escala_b, "terremoto_feito": False, "marcos_invoc": [0.8, 0.6, 0.4, 0.2],
        "rajadas_rest": 0, "rajada_cd": 0, "zona_segura": "ESQ", "varrida_t": 0, "olhar_t": 0
    }

def sortear_boss_andar(andar, modo, bosses_usados):
    if modo == "HISTORIA" and andar == 5:
        b = next(x for x in BOSSES_CAT if x["id"] == "kraken_t")
    elif modo == "HISTORIA" and andar == 10:
        b = next(x for x in BOSSES_CAT if x["id"] == "kraken_full")
    else:
        tier_alvo = 1 if andar <= 4 else 2
        cands = [x for x in BOSSES_CAT if x["tier"] in (1, 2) and (modo != "HISTORIA" or x["tier"] == tier_alvo) and x["id"] not in bosses_usados]
        if not cands:
            bosses_usados.clear()
            cands = [x for x in BOSSES_CAT if x["tier"] in (1, 2) and (modo != "HISTORIA" or x["tier"] == tier_alvo)]
        b = random.choice(cands)
    bosses_usados.add(b["id"])
    return criar_instancia_boss(b, andar, 1.0)

def criar_fila_rush(w_s, h_s):
    comuns = [b for b in BOSSES_CAT if b["tier"] in (1, 2)]
    random.shuffle(comuns)
    return comuns

def criar_piratas_culpa(w_s, h_s):
    nomes_c = ["Vanne", "Mirella", "Barnaby", "Kael"]
    fila = []
    for nm in nomes_c:
        p = next(x for x in PERSONAGENS if x["nome"] == nm)
        fila.append({
            "id": f"culpa_{nm.lower()}", "pers_nome": nm,
            "nome": (f"{nm} (Culpa)", f"{nm} (Guilt)"),
            "hp": 95, "max_hp": 95, "cor": (145, 75, 195),
            "x": w_s * 0.5, "y": 4.0, "timer": 50, "tiro_cd": 24,
            "vel": 3.4 + p["velocidade"] * 0.35, "esp_cd": 180,
            "dash_t": 0, "dash_vx": 0.0, "dash_vy": 0.0, "lado": "dir"
        })
    return fila

def spawnar_inimigos_sala(tipo, layout, w, h, paredes, pedras, buracos, andar):
    if tipo != "NORMAL": return []
    livres = [(x, y) for y in range(2, h - 2) for x in range(2, w - 2)
              if (x, y) not in paredes and (x, y) not in pedras and (x, y) not in buracos
              and abs(x - w // 2) + abs(y - h // 2) > 3]
    random.shuffle(livres)
    qtd = min(len(livres), random.randint(5, 9) if layout == "GRANDE" else random.randint(3, 6))
    lista = []
    comuns = [t for t in TIPOS_INIMIGOS if t["id"] != "jester"]
    for i in range(qtd):
        base = next(t for t in TIPOS_INIMIGOS if t["id"] == "jester") if (i == qtd - 1 and qtd >= 3 and random.random() < 0.25) else random.choice(comuns)
        gx, gy = livres[i]
        lista.append({
            "id": base["id"], "nome": base["nome"], "x": float(gx), "y": float(gy),
            "hp": base["hp"] + (andar - 1), "max_hp": base["hp"] + (andar - 1), "vel": base["vel"], "voa": base["voa"],
            "timer": random.randint(35, 110), "estado": "caixao" if base["id"] == "jester" else "normal",
            "dir_x": random.choice([-1.0, 1.0]), "dir_y": random.choice([-1.0, 1.0]), "inflado": 0, "invisivel": 0, "veneno": 0,
            "aliado": False, "atk_anim": 0, "andando": False, "gosma_dist": 0.0, "invocado_kraken": False
        })
    return lista

def sortear_item_v4(contagem, permitir_secreta=False):
    pool, pesos = [], []
    for it in ITENS_CAT:
        if it["id"] == "livro_kael": continue
        r_info = RARIDADES[it["rar"]]
        if not permitir_secreta and not r_info["bau"]: continue
        qtd = contagem.get(it["id"], 0)
        pool.append(it)
        pesos.append(max(0.05, r_info["peso"] * (1.0 - 0.01 * qtd)))
    return random.choices(pool, weights=pesos, k=1)[0]

def preparar_sala_v4(sala_pos, tipo, w_s, h_s, salas_dados, contagem):
    if sala_pos in salas_dados: return salas_dados[sala_pos]
    d = {"bau_aberto": False, "loot": [], "sub_secreta": None, "baus_multi": [], "refil": None}
    cx, cy = w_s // 2 + 0.5, h_s // 2 + 0.5
    if tipo == "RUSH_INICIO":
        for bx_o, by_o in [(-2.5, -1.5), (2.5, -1.5), (-2.5, 1.5), (2.5, 1.5)]:
            d["baus_multi"].append({"x": cx + bx_o, "y": cy + by_o, "aberto": False})
    elif tipo == "LOJA":
        d["loot"].append({"tipo": "coracao", "x": cx - 2.2, "y": cy + 1.0, "val": 2, "preco": 5})
        it1 = sortear_item_v4(contagem, True)
        p1 = 15 if it1["rar"] in ("lendario", "secreta") else (12 if it1["rar"] == "raro" else 8)
        d["loot"].append({"tipo": "item", "x": cx - 0.4, "y": cy + 1.0, "dado": it1, "preco": p1})
        if random.random() < 0.5:
            d["loot"].append({"tipo": "colar", "x": cx + 1.4, "y": cy + 1.0, "dado": random.choice(COLARES_CAT), "preco": 7})
        else:
            d["loot"].append({"tipo": "item", "x": cx + 1.4, "y": cy + 1.0, "dado": sortear_item_v4(contagem, True), "preco": 10})
        d["refil"] = {"x": cx + 3.2, "y": cy + 0.8, "usos": 0, "preco": 15, "quebrada": False, "exp_t": 0}
    elif tipo == "SECRETA":
        rs = random.random()
        if rs < 0.02:
            d["sub_secreta"] = "MIRELLA"
            d["loot"].append({"tipo": "mirella_npc", "x": cx, "y": cy, "preco": 0})
        elif rs < 0.36:
            d["sub_secreta"] = "ITEM_EXTRA"
        elif rs < 0.70:
            d["sub_secreta"] = "TESOURO"
            for dx, dy in [(-1.5, -0.8), (1.5, -0.8), (-1.5, 0.8), (1.5, 0.8)]:
                d["loot"].append({"tipo": "moeda", "x": cx + dx, "y": cy + dy, "val": 3, "preco": 0})
            d["loot"].append({"tipo": "coracao", "x": cx, "y": cy, "val": 2, "preco": 0})
        else:
            d["sub_secreta"] = "LOJA_SECRETA"
            for dx in [-2.0, 0.0, 2.0]:
                it_s = sortear_item_v4(contagem, True)
                d["loot"].append({"tipo": "item", "x": cx + dx, "y": cy + 0.8, "dado": it_s, "preco": 7})
    salas_dados[sala_pos] = d
    return d

def atributos_raio(copias):
    """Chance e número de alvos do raio: cada cópia das Balas Elétricas melhora os dois."""
    if copias <= 0: return 0.0, 0
    return min(1.0, 0.25 + 0.25 * copias), min(5, 2 + copias)

def raio_em_cadeia(copias, origem, alvos, alcance):
    """alvos = lista de (objeto, x, y). Devolve os alvos atingidos, na ordem dos saltos."""
    chance, maximo = atributos_raio(copias)
    if not alvos or random.random() >= chance: return []
    restantes, cadeia = list(alvos), []
    x, y = origem
    while restantes and len(cadeia) < maximo:
        i = min(range(len(restantes)), key=lambda k: math.hypot(restantes[k][1] - x, restantes[k][2] - y))
        if math.hypot(restantes[i][1] - x, restantes[i][2] - y) > alcance: break
        cadeia.append(restantes.pop(i))
        x, y = cadeia[-1][1], cadeia[-1][2]
    return cadeia

def separar_frames_raio(img):
    """raio.png: o frame 1 fica na metade de cima e o frame 2 na metade de baixo."""
    larg, alt = img.get_size()
    frames = []
    for k in range(2):
        metade = img.subsurface(pygame.Rect(0, k * (alt // 2), larg, alt // 2)).copy()
        area = metade.get_bounding_rect()
        if area.width <= 3 or area.height <= 3: continue
        metade = metade.subsurface(area).copy()
        if metade.get_height() > metade.get_width(): metade = pygame.transform.rotate(metade, 90)
        frames.append(metade)
    return frames

def desenhar_raio(tela, pontos, frames, grossura, tempo=0):
    imagem = frames[(tempo // 4) % len(frames)] if frames else None
    for (x1, y1), (x2, y2) in zip(pontos, pontos[1:]):
        dist = math.hypot(x2 - x1, y2 - y1)
        if dist < 2: continue
        if imagem:
            img = pygame.transform.scale(imagem, (int(dist), grossura))
            img = pygame.transform.rotate(img, -math.degrees(math.atan2(y2 - y1, x2 - x1)))
            tela.blit(img, img.get_rect(center=(int((x1 + x2) / 2), int((y1 + y2) / 2))))
            continue
        nx, ny = -(y2 - y1) / dist, (x2 - x1) / dist
        passos = max(3, int(dist // 22))
        linha = [(x1, y1)]
        for k in range(1, passos):
            desvio = random.uniform(-11, 11)
            linha.append((x1 + (x2 - x1) * k / passos + nx * desvio, y1 + (y2 - y1) * k / passos + ny * desvio))
        linha.append((x2, y2))
        pygame.draw.lines(tela, (90, 220, 255), False, linha, 6)
        pygame.draw.lines(tela, (245, 255, 255), False, linha, 2)

def posicoes_sabres(copias, ticks, cx, cy, tile):
    total = min(8, 2 + 2 * copias)
    return [(cx + math.cos(ticks * 0.15 + k * 2 * math.pi / total) * tile * 1.5,
             cy + math.sin(ticks * 0.15 + k * 2 * math.pi / total) * tile * 1.5) for k in range(total)]

def desenhar_hud_colar_v4(tela, ox, oy, sw, colar_eq, idioma, T, f_peq, banco_artes=None):
    ix = 0 if idioma == "PT" else 1
    lbl = f_peq.render(T["colar_lbl"], True, (235, 195, 65))
    tela.blit(lbl, (ox, oy - 28))
    cx = ox + lbl.get_width() + 6
    box_c = pygame.Rect(cx, oy - 32, 26, 26)
    pygame.draw.rect(tela, (28, 32, 42), box_c, border_radius=5)
    pygame.draw.rect(tela, (235, 185, 50), box_c, 2, border_radius=5)
    if colar_eq:
        sp_c = banco_artes["colares"].get(colar_eq["id"]) if banco_artes else None
        if sp_c: tela.blit(sp_c, sp_c.get_rect(center=box_c.center))
        else:
            pygame.draw.circle(tela, colar_eq["cor"], box_c.center, 7)
            pygame.draw.circle(tela, (255, 255, 255), box_c.center, 7, 1)
    sx = cx + 32
    box_s = pygame.Rect(sx, oy - 32, max(80, sw - (sx - ox)), 26)
    pygame.draw.rect(tela, (24, 28, 38), box_s, border_radius=5)
    pygame.draw.rect(tela, (90, 105, 130), box_s, 1, border_radius=5)
    txt_s = colar_eq["enigma"][ix] if colar_eq else T["status_colar"]
    tela.blit(f_peq.render(txt_s[:42], True, (230, 235, 245) if colar_eq else (130, 140, 160)), (sx + 6, oy - 27))

def desenhar_eid_v4(tela, W, H, itens_run_objs, idioma, T, f_txt, f_peq, banco_artes=None):
    ix = 0 if idioma == "PT" else 1
    ov = pygame.Surface((W, H), pygame.SRCALPHA); ov.fill((10, 12, 18, 220)); tela.blit(ov, (0, 0))
    larg = min(W - 56, 760); box = pygame.Rect((W - larg) // 2, 120, larg, H - 260)
    pygame.draw.rect(tela, (28, 32, 44), box, border_radius=14)
    pygame.draw.rect(tela, (235, 185, 50), box, 2, border_radius=14)
    tit = f_txt.render(T["inv_titulo"], True, (245, 200, 65))
    tela.blit(tit, (box.left + 16, box.top + 16))
    btn_fechar = pygame.Rect(box.right - 108, box.top + 10, 96, 32)
    desenhar_botao(tela, btn_fechar, T["fechar"], f_peq, (135, 45, 45), (235, 105, 105))
    yc = box.top + 54
    vistos = {}
    for it in itens_run_objs: vistos[it["id"]] = (it, vistos.get(it["id"], (it, 0))[1] + 1)
    if not vistos:
        nt = f_peq.render(T["nenhum_item"], True, (160, 170, 185))
        tela.blit(nt, nt.get_rect(center=box.center))
    for _, (it, qtd) in list(vistos.items())[-8:]:
        sp_it = banco_artes["itens"].get(it["id"]) if banco_artes else None
        if sp_it: tela.blit(sp_it, sp_it.get_rect(center=(box.left + 24, yc + 14)))
        else: pygame.draw.circle(tela, it["cor"], (box.left + 24, yc + 14), 9)
        tela.blit(f_peq.render(f"{it['nome'][ix]} (x{qtd})", True, (255, 240, 185)), (box.left + 44, yc))
        desc_it = it["desc"][ix]
        if it["id"] == "eletrica":
            ch_r, al_r = atributos_raio(qtd)
            desc_it = (f"{int(ch_r * 100)}% de chance de raio em até {al_r} inimigos" if ix == 0
                       else f"{int(ch_r * 100)}% chance of a bolt hitting up to {al_r} foes")
        tela.blit(f_peq.render(desc_it, True, (165, 220, 185)), (box.left + 44, yc + 18))
        yc += 42
    return btn_fechar

def desenhar_barra_boss(tela, ox, oy, sw, boss, idioma, f_peq, idx_y=0):
    if not boss or boss["hp"] <= 0: return
    ix = 0 if idioma == "PT" else 1
    bw = int(sw * 0.78)
    bx = ox + (sw - bw) // 2
    by = oy + 8 + idx_y * 22
    pygame.draw.rect(tela, (25, 18, 22), (bx, by, bw, 18), border_radius=5)
    pct = max(0.0, boss["hp"] / max(1.0, boss["max_hp"]))
    cor_b = (120, 120, 140) if boss.get("invul") else (215, 45, 55)
    pygame.draw.rect(tela, cor_b, (bx + 2, by + 2, int((bw - 4) * pct), 14), border_radius=4)
    pygame.draw.rect(tela, (235, 185, 50), (bx, by, bw, 18), 1, border_radius=5)
    nm = f_peq.render(boss["nome"][ix], True, (255, 245, 230))
    tela.blit(nm, nm.get_rect(center=(bx + bw // 2, by + 9)))

def desenhar_cutscene_boss(tela, W, H, boss, pers_nome, banco_artes, sp_costas_fb, idioma, f_titulo, f_sub):
    ix = 0 if idioma == "PT" else 1
    tela.fill((12, 10, 18))
    pygame.draw.rect(tela, (235, 185, 50), (24, 60, W - 48, H - 120), 3, border_radius=14)
    b_info = banco_artes["boss"].get(boss["id"])
    est_b = b_info["est"] if b_info else []
    sp_b = est_b[0] if est_b else None
    if sp_b:
        sp_b_big = pygame.transform.scale(sp_b, (180, 180))
        tela.blit(sp_b_big, sp_b_big.get_rect(center=(W // 2, H // 3 - 10)))
    else:
        pygame.draw.circle(tela, boss["cor"], (W // 2, H // 3 - 10), 72)
    vs_t = f_titulo.render("VS", True, (225, 55, 55))
    tela.blit(vs_t, vs_t.get_rect(center=(W // 2, H // 2 - 15)))
    p_info = banco_artes["pers"].get(pers_nome)
    sp_p = p_info["costas"] if p_info else sp_costas_fb
    sp_p_big = pygame.transform.scale(sp_p, (140, 140))
    tela.blit(sp_p_big, sp_p_big.get_rect(center=(W // 2, (H * 2) // 3 - 10)))
    pygame.draw.rect(tela, (32, 24, 38), (45, H - 180, W - 90, 56), border_radius=10)
    pygame.draw.rect(tela, (235, 185, 50), (45, H - 180, W - 90, 56), 2, border_radius=10)
    nm_b = f_sub.render(boss["nome"][ix].upper(), True, (245, 200, 65))
    tela.blit(nm_b, nm_b.get_rect(center=(W // 2, H - 152)))

def desenhar_cutscene_final(tela, W, H, frames_list, frame_idx, tipo_final, T, f_sub, f_peq):
    tela.fill((8, 7, 12))
    if tipo_final == "RUSH":
        cor_borda, tit_f, sub_f = (65, 215, 255), T["vit_rush"], T["vit_rush_sub"]
    elif tipo_final == "CULPA":
        cor_borda, tit_f, sub_f = (165, 65, 235), T["vit_culpa"], T["vit_culpa_sub"]
    else:
        cor_borda, tit_f, sub_f = (245, 200, 65), T["vitoria"], T["vit_sub"]

    pygame.draw.rect(tela, cor_borda, (18, 90, W - 36, H - 220), 3, border_radius=14)
    if frames_list:
        idx_c = min(len(frames_list) - 1, frame_idx)
        img = frames_list[idx_c]
        tela.blit(img, img.get_rect(center=(W // 2, H // 2 - 40)))
    t1 = f_sub.render(tit_f, True, cor_borda)
    tela.blit(t1, t1.get_rect(center=(W // 2, 135)))
    t2 = f_peq.render(sub_f[:48], True, (225, 230, 240))
    tela.blit(t2, t2.get_rect(center=(W // 2, H - 185)))
    b_cont = pygame.Rect(W // 2 - 135, H - 150, 270, 52)
    desenhar_botao(tela, b_cont, T["sair_hub"], f_sub, (35, 45, 65), cor_borda)
    return b_cont

INFO_BESTIARIO_INI = {
    "baiacu": ("Incha e dispara 8 espinhos ao ser atacado.", "Inflates and shoots 8 spines when hit."),
    "marujo": ("Cospe rajadas de fogo em curta distância.", "Spits bursts of fire at close range."),
    "gaivota": ("Voa sobre obstáculos e dá rasantes rápidos.", "Flies over obstacles and dives fast."),
    "barba": ("Corre para explodir perto do jogador.", "Rushes in to explode near the player."),
    "lude": ("Lança âncora com corrente para te puxar.", "Throws chained anchor to pull you in."),
    "chaos": ("Dispara osso que se divide em dois.", "Fires a bone that splits into two."),
    "whioky": ("Corsário ágil de ataques constantes.", "Agile corsair with steady attacks."),
    "speok": ("Espectro resistente das águas fundas.", "Sturdy specter of the deep waters."),
    "blade": ("Fica invisível longe; revele com Olho do Abismo.", "Turns invisible afar; revealed by Abyss Eye."),
    "jorge": ("Rouba seu ouro e tenta fugir com a bolsa.", "Steals your gold and flees with the bag."),
    "davy": ("Lança cocos marcados (X) e bananas lentas.", "Throws marked coconuts (X) and slowing bananas."),
    "mumia": ("Deixa rastro de gosma verde que retarda.", "Leaves a slowing green slime trail."),
    "jester": ("Sai do caixão e fortalece os aliados vivos.", "Pops out of coffin and buffs living allies.")
}

INFO_BESTIARIO_BOSS = {
    "aranha": ("Tier 1 (Andares 1–4) | Saltos e teias", "Tier 1 (Floors 1–4) | Leaps and webs"),
    "minotauro": ("Tier 1 (Andares 1–4) | Investida e âncora", "Tier 1 (Floors 1–4) | Charge and anchor"),
    "cerberus": ("Tier 1 (Andares 1–4) | Fogo azul triplo", "Tier 1 (Floors 1–4) | Triple blue fire"),
    "kraken_t": ("Andar 5 | 4 tentáculos na borda superior", "Floor 5 | 4 tentacles on upper edge"),
    "dragao": ("Tier 2 (Andares 6–9) | Abismo Sombrio", "Tier 2 (Floors 6–9) | Dark Abyss"),
    "medusa": ("Tier 2 (Andares 6–9) | Olhar petrificante", "Tier 2 (Floors 6–9) | Petrifying gaze"),
    "kraken_full": ("Andar 10 | Chefe Final do Verdadeiro Baú", "Floor 10 | Final Boss of the True Chest"),
    "culpa_vanne": ("Andar Culpa | Sombra cortante da tripulação", "Guilt Floor | Slashing shadow of the crew"),
    "culpa_mirella": ("Andar Culpa | Rajada radial corrompida", "Guilt Floor | Corrupted radial volley"),
    "culpa_barnaby": ("Andar Culpa | Investida blindada sombria", "Guilt Floor | Dark armored charge"),
    "culpa_kael": ("Andar Culpa | Invoca espectros das sombras", "Guilt Floor | Summons shadow specters")
}

def garantir_campos_save(save_obj):
    if not isinstance(save_obj, dict):
        return save_obj
    save_obj.setdefault("desbloqueados", ["Croster"])
    save_obj.setdefault("bestiario_ini", {})
    save_obj.setdefault("bestiario_boss", {})
    save_obj.setdefault("reliquias_desc", [])
    save_obj.setdefault("colares_desc", [])
    save_obj.setdefault("recorde_diario", 0)
    save_obj.setdefault("recorde_seed", 0)
    return save_obj

def registrar_bestiario_ini(save_atual, slot_atual, ini_id):
    if not save_atual or not slot_atual: return
    garantir_campos_save(save_atual)
    bi = save_atual["bestiario_ini"]
    bi[ini_id] = bi.get(ini_id, 0) + 1

def registrar_bestiario_boss(save_atual, slot_atual, boss_id):
    if not save_atual or not slot_atual: return
    garantir_campos_save(save_atual)
    bb = save_atual["bestiario_boss"]
    bb[boss_id] = bb.get(boss_id, 0) + 1

def registrar_reliquia_save(save_atual, slot_atual, item_id, eh_colar=False):
    if not save_atual or not slot_atual: return
    garantir_campos_save(save_atual)
    chave = "colares_desc" if eh_colar else "reliquias_desc"
    if item_id not in save_atual[chave]:
        save_atual[chave].append(item_id)

def gerar_seed_diaria():
    return "D-" + time.strftime("%Y%m%d")

def gerar_seed_aleatoria():
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(random.choice(chars) for _ in range(6))

def calcular_seed_num(seed_txt, andar=0):
    h = hashlib.sha256(f"{seed_txt}:{andar}".encode("utf-8")).hexdigest()
    return int(h[:12], 16)

def obter_mod_diario(seed_txt):
    return calcular_seed_num(seed_txt, 999) % 4

def desenhar_tela_bestiario(tela, W, H, aba, pagina, save_atual, banco_artes, sprites_ini, idioma, T, f_sub, f_txt, f_peq):
    garantir_campos_save(save_atual)
    ix = 0 if idioma == "PT" else 1
    hdr = f_sub.render(T["bestiario"], True, (245, 200, 65))
    tela.blit(hdr, hdr.get_rect(center=(W // 2, 36)))

    tot_ini = len(TIPOS_INIMIGOS)
    tot_boss = len(BOSSES_CAT)
    tot_rel = len(ITENS_CAT) + len(COLARES_CAT)
    desc_ini = len([x for x in TIPOS_INIMIGOS if save_atual["bestiario_ini"].get(x["id"], 0) > 0])
    desc_boss = len([x for x in BOSSES_CAT if save_atual["bestiario_boss"].get(x["id"], 0) > 0])
    desc_rel = len([x for x in ITENS_CAT if x["id"] in save_atual["reliquias_desc"]]) + len([x for x in COLARES_CAT if x["id"] in save_atual["colares_desc"]])
    prog_t = f_peq.render(f"{T['progresso']}: {desc_ini + desc_boss + desc_rel}/{tot_ini + tot_boss + tot_rel}  (I:{desc_ini}/{tot_ini} C:{desc_boss}/{tot_boss} R:{desc_rel}/{tot_rel})", True, (180, 210, 235))
    tela.blit(prog_t, prog_t.get_rect(center=(W // 2, 66)))

    ab_w = (W - 60) // 3
    b_ini = pygame.Rect(20, 88, ab_w, 44)
    b_boss = pygame.Rect(30 + ab_w, 88, ab_w, 44)
    b_rel = pygame.Rect(40 + ab_w * 2, 88, ab_w, 44)
    desenhar_botao(tela, b_ini, T["aba_ini"], f_peq, (55, 95, 130) if aba == "INI" else (35, 42, 56), (235, 185, 50) if aba == "INI" else (110, 130, 160))
    desenhar_botao(tela, b_boss, T["aba_boss"], f_peq, (130, 55, 55) if aba == "BOSS" else (35, 42, 56), (235, 185, 50) if aba == "BOSS" else (110, 130, 160))
    desenhar_botao(tela, b_rel, T["aba_rel"], f_peq, (115, 85, 35) if aba == "REL" else (35, 42, 56), (235, 185, 50) if aba == "REL" else (110, 130, 160))

    entradas = []
    if aba == "INI":
        for idx_e, ti in enumerate(TIPOS_INIMIGOS, 1):
            qtd = save_atual["bestiario_ini"].get(ti["id"], 0)
            i_art = banco_artes["ini"].get(ti["id"])
            sp = (i_art["est"][0] if (i_art and i_art["est"]) else sprites_ini.get(ti["id"]))
            desc_t = INFO_BESTIARIO_INI.get(ti["id"], ("", ""))[ix]
            entradas.append({"num": idx_e, "desc": qtd > 0, "nome": ti["nome"], "sub": f"{T['derrotados']}: {qtd} | {desc_t}", "cor": (95, 220, 145), "sp": sp})
    elif aba == "BOSS":
        for idx_e, bi in enumerate(BOSSES_CAT, 1):
            qtd = save_atual["bestiario_boss"].get(bi["id"], 0)
            if bi["id"].startswith("culpa_"):
                p_culpa = bi["id"].split("_", 1)[1].capitalize()
                sp = banco_artes["culpa"].get(p_culpa)
            else:
                b_art = banco_artes["boss"].get(bi["id"])
                sp = (b_art["est"][0] if (b_art and b_art["est"]) else None)
            desc_t = INFO_BESTIARIO_BOSS.get(bi["id"], ("", ""))[ix]
            entradas.append({"num": idx_e, "desc": qtd > 0, "nome": bi["nome"][ix], "sub": f"{T['derrotados']}: {qtd} | {desc_t}", "cor": bi["cor"], "sp": sp})
    else:
        for idx_e, it in enumerate(ITENS_CAT, 1):
            ok = it["id"] in save_atual["reliquias_desc"]
            sp = banco_artes["itens"].get(it["id"])
            rc = RARIDADES[it["rar"]]["cor"]
            entradas.append({"num": idx_e, "desc": ok, "nome": it["nome"][ix], "sub": f"[{T['rar_' + it['rar']]}] {it['desc'][ix]}", "cor": rc, "sp": sp})
        for idx_c, cl in enumerate(COLARES_CAT, len(ITENS_CAT) + 1):
            ok = cl["id"] in save_atual["colares_desc"]
            sp = banco_artes["colares"].get(cl["id"])
            entradas.append({"num": idx_c, "desc": ok, "nome": cl["nome"][ix], "sub": f"[{T['colar_lbl'][:-1]}] {cl['desc'][ix]}", "cor": cl["cor"], "sp": sp})

    b_fechar_top = pygame.Rect(W - 112, 14, 94, 38)
    desenhar_botao(tela, b_fechar_top, T["fechar"], f_peq, (135, 45, 45), (235, 105, 105))

    por_pag = max(4, min(7, (H - 310) // 68))
    max_pag = max(0, (len(entradas) - 1) // por_pag)
    pagina = max(0, min(pagina, max_pag))
    fatia = entradas[pagina * por_pag:(pagina + 1) * por_pag]

    yc = 148
    for ent in fatia:
        card = pygame.Rect(24, yc, W - 48, 60)
        pygame.draw.rect(tela, (26, 30, 42), card, border_radius=10)
        pygame.draw.rect(tela, ent["cor"] if ent["desc"] else (70, 76, 92), card, 2, border_radius=10)
        ic_rect = pygame.Rect(card.left + 8, card.top + 8, 44, 44)
        pygame.draw.rect(tela, (18, 22, 30), ic_rect, border_radius=8)
        if ent["sp"]:
            sp_sc = pygame.transform.scale(ent["sp"], (38, 38))
            if not ent["desc"]:
                sil = sp_sc.copy()
                sil.fill((25, 25, 35, 255), special_flags=pygame.BLEND_RGBA_MULT)
                sp_sc = sil
            tela.blit(sp_sc, sp_sc.get_rect(center=ic_rect.center))
        else:
            cor_c = ent["cor"] if ent["desc"] else (55, 60, 72)
            pygame.draw.circle(tela, cor_c, ic_rect.center, 14)
        nm_txt = f"#{ent['num']:02d} " + (ent["nome"] if ent["desc"] else T["desconhecido"])
        sb_txt = ent["sub"] if ent["desc"] else T["nao_desc"]
        tela.blit(f_txt.render(nm_txt[:34], True, (245, 230, 175) if ent["desc"] else (120, 128, 145)), (card.left + 62, card.top + 8))
        tela.blit(f_peq.render(sb_txt[:52], True, (185, 210, 200) if ent["desc"] else (95, 102, 118)), (card.left + 62, card.top + 32))
        yc += 68

    by = H - 144
    b_ant = pygame.Rect(24, by, 110, 46)
    b_prx = pygame.Rect(W - 134, by, 110, 46)
    pg_lbl = f_peq.render(f"{pagina + 1} / {max_pag + 1}", True, (220, 225, 235))
    tela.blit(pg_lbl, pg_lbl.get_rect(center=(W // 2, by + 23)))
    desenhar_botao(tela, b_ant, "< ANT", f_peq)
    desenhar_botao(tela, b_prx, "PRÓX >", f_peq)
    b_vol = pygame.Rect(W // 2 - 120, H - 84, 240, 48)
    desenhar_botao(tela, b_vol, T["voltar"], f_sub, (125, 45, 45), (235, 105, 105))
    return b_ini, b_boss, b_rel, b_ant, b_prx, b_vol, b_fechar_top, max_pag

def desenhar_botao(tela, rect, texto, fonte, cor_fundo=(45, 55, 72), cor_borda=(120, 140, 170), cor_texto=(255, 255, 255)):
    pygame.draw.rect(tela, cor_fundo, rect, border_radius=10)
    pygame.draw.rect(tela, cor_borda, rect, 2, border_radius=10)
    lbl = fonte.render(texto, True, cor_texto)
    tela.blit(lbl, lbl.get_rect(center=rect.center))

def quebrar_texto(texto, fonte, largura_max):
    palavras = texto.split(" ")
    linhas, atual = [], ""
    for p in palavras:
        teste = (atual + " " + p).strip()
        if fonte.size(teste)[0] <= largura_max: atual = teste
        else:
            if atual: linhas.append(atual)
            atual = p
    if atual: linhas.append(atual)
    return linhas

def aplicar_item_v4(it_id, st):
    n = st["contagem"].get(it_id, 0) + 1
    st["contagem"][it_id] = n
    primeira = n == 1  # as desvantagens só valem na primeira cópia
    if it_id == "luneta": st["dano"] += 1.0; st["vel_tiro"] *= 1.18
    elif it_id == "rum":
        st["cd_tiro"] = max(6, int(st["cd_tiro"] * 0.65))
        if primeira: st["imprecisao"] += 0.22
    elif it_id == "bota": st["vel_bonus"] += 1.1; st["imune_slow"] = True
    elif it_id == "coracao_coral": st["max_cor"] += 1; st["vida_meios"] = min(st["max_cor"] * 2, st["vida_meios"] + 2)
    elif it_id == "chiclete":
        st["quica"] += 2
        if primeira: st["dano"] = max(0.5, st["dano"] - 0.4)
    elif it_id == "chupeta": st["escala"] = max(0.55, st["escala"] * 0.85); st["cd_tiro"] = max(6, int(st["cd_tiro"] * 0.78))
    elif it_id == "bala_prata":
        if primeira: st["cd_tiro"] = int(st["cd_tiro"] * 1.12)
    elif it_id == "soco": st["cd_tiro"] = max(6, int(st["cd_tiro"] * 0.85))
    elif it_id == "halteres":
        st["dano"] += 2.0; st["max_cor"] += 2; st["vida_meios"] += 4
        if primeira: st["vel_bonus"] -= 0.7; st["escala"] = min(1.4, st["escala"] * 1.18)
    elif it_id == "mosquete":
        if primeira: st["cd_tiro"] = int(st["cd_tiro"] * 1.25)
    elif it_id == "asas": st["voa"] = True; st["vel_bonus"] += 0.6
    elif it_id == "terceiro_olho":
        if primeira: st["cd_tiro"] = int(st["cd_tiro"] * 1.15)
    elif it_id == "livro_kael": st["tem_grimorio"] = True
    # itens de efeito único: cada cópia extra soma dano
    if not primeira and it_id in ("arpao", "chapeu_perd", "tiro_preciso", "isca", "visionario"):
        st["dano"] += 0.5

def desbloquear_personagem_save(nome_p, save_atual, slot_atual, st, T):
    if nome_p not in save_atual.get("desbloqueados", ["Croster"]):
        save_atual.setdefault("desbloqueados", ["Croster"]).append(nome_p)
        saves = carregar_saves(); saves[slot_atual] = save_atual; salvar_dados(saves)
        st["msg_temp"] = f"{T['desbloq_alerta']} {nome_p}!"
        st["msg_temp_t"] = 180

def executar_interacao_v4(alvo, sd, p_gx, p_gy, st, audio, T, save_atual, slot_atual):
    if not alvo: return
    if alvo["tipo"] == "refil":
        rf = sd.get("refil")
        if not rf or rf["quebrada"]: return
        preco_r = rf["preco"]
        if st["ouro"] < preco_r: audio.tocar("dano"); return
        st["ouro"] -= preco_r; rf["usos"] += 1; audio.tocar("moeda")
        novos_loot = []
        for lt in sd["loot"]:
            if lt["tipo"] == "item":
                it_n = sortear_item_v4(st["contagem"], True)
                p_n = 15 if it_n["rar"] in ("lendario", "secreta") else (12 if it_n["rar"] == "raro" else 8)
                novos_loot.append({"tipo": "item", "x": lt["x"], "y": lt["y"], "dado": it_n, "preco": p_n})
            elif lt["tipo"] == "colar":
                novos_loot.append({"tipo": "colar", "x": lt["x"], "y": lt["y"], "dado": random.choice(COLARES_CAT), "preco": 7})
            else:
                novos_loot.append(lt)
        sd["loot"] = novos_loot
        rf["preco"] = min(24, 15 + rf["usos"] * 3)
        if rf["usos"] >= 2:
            if rf["usos"] == 2 and random.random() < 0.22:
                audio.tocar("porta")
            else:
                rf["quebrada"] = True; rf["exp_t"] = 22; audio.tocar("explosao")
        return
    if alvo["tipo"] == "bau_rush":
        if alvo["ref"]["aberto"]: return
        alvo["ref"]["aberto"] = True; audio.tocar("porta")
        sd["loot"].append({"tipo": "item", "x": alvo["x"], "y": alvo["y"] + 0.9, "dado": sortear_item_v4(st["contagem"], True), "preco": 0})
        return
    if alvo["tipo"] == "bau":
        if sd["bau_aberto"]: return
        sd["bau_aberto"] = True; audio.tocar("porta")
        r = random.random(); bx, by = alvo["x"], alvo["y"] + 1.1
        if r < 0.01:
            lk = next(it for it in ITENS_CAT if it["id"] == "livro_kael")
            sd["loot"].append({"tipo": "item", "x": bx, "y": by, "dado": lk, "preco": 0})
        elif r < 0.89: sd["loot"].append({"tipo": "item", "x": bx, "y": by, "dado": sortear_item_v4(st["contagem"], False), "preco": 0})
        elif r < 0.94:
            sd["loot"].append({"tipo": "moeda", "x": bx - 0.5, "y": by, "val": 3, "preco": 0})
            sd["loot"].append({"tipo": "coracao", "x": bx + 0.5, "y": by, "val": 2, "preco": 0})
        elif r < 0.99: sd["loot"].append({"tipo": "colar", "x": bx, "y": by, "dado": random.choice(COLARES_CAT), "preco": 0})
        else: st["msg_temp"] = T["bau_vazio"]; st["msg_temp_t"] = 120
        return
    if alvo["tipo"] == "mirella_npc":
        desbloquear_personagem_save("Mirella", save_atual, slot_atual, st, T)
        st["msg_temp"] = T["av_mirella"]; st["msg_temp_t"] = 180
        audio.tocar("porta")
        if alvo in sd["loot"]: sd["loot"].remove(alvo)
        return
    if alvo not in sd["loot"]: return  # já foi pego
    preco = alvo.get("preco", 0)
    if preco > 0 and st["ouro"] < preco: audio.tocar("dano"); return
    if alvo["tipo"] == "coracao" and st["vida_meios"] >= st["max_cor"] * 2: return
    if preco > 0: st["ouro"] -= preco
    if alvo["tipo"] == "moeda": st["ouro"] += alvo["val"]; audio.tocar("moeda")
    elif alvo["tipo"] == "coracao": st["vida_meios"] = min(st["max_cor"] * 2, st["vida_meios"] + alvo["val"]); audio.tocar("moeda")
    elif alvo["tipo"] == "item":
        it = alvo["dado"]; aplicar_item_v4(it["id"], st); st["itens_objs"].append(it); audio.tocar("moeda")
        registrar_reliquia_save(save_atual, slot_atual, it["id"], eh_colar=False)
        if it["id"] == "livro_kael": desbloquear_personagem_save("Kael", save_atual, slot_atual, st, T)
    elif alvo["tipo"] == "colar":
        ant = st["colar"]; st["colar"] = alvo["dado"]; audio.tocar("moeda")
        registrar_reliquia_save(save_atual, slot_atual, alvo["dado"]["id"], eh_colar=True)
        if ant: sd["loot"].append({"tipo": "colar", "x": p_gx, "y": p_gy + 0.5, "dado": ant, "preco": 0})
    if alvo in sd["loot"]: sd["loot"].remove(alvo)

def mover_inimigo_inteligente(ini, tx_alvo, ty_alvo, v_passo, paredes, pedras, buracos, portas, w_s, h_s):
    dx = tx_alvo - (ini["x"] + 0.5)
    dy = ty_alvo - (ini["y"] + 0.5)
    dist = max(0.01, math.hypot(dx, dy))
    sx, sy = (dx / dist) * v_passo, (dy / dist) * v_passo
    def livre(nx, ny):
        gx, gy = int(nx + 0.5), int(ny + 0.5)
        if gx < 1 or gx >= w_s - 1 or gy < 1 or gy >= h_s - 1: return False
        return (gx, gy) not in paredes and (gx, gy) not in pedras and (gx, gy) not in portas and (ini["voa"] or (gx, gy) not in buracos)
    moveu = False
    if livre(ini["x"] + sx, ini["y"]): ini["x"] += sx; moveu = True
    elif livre(ini["x"], ini["y"] + (v_passo if dy >= 0 else -v_passo)): ini["y"] += (v_passo if dy >= 0 else -v_passo); moveu = True
    if livre(ini["x"], ini["y"] + sy): ini["y"] += sy; moveu = True
    elif livre(ini["x"] + (v_passo if dx >= 0 else -v_passo), ini["y"]): ini["x"] += (v_passo if dx >= 0 else -v_passo); moveu = True
    ini["andando"] = moveu
    return moveu

def disparar_espinhos_baiacu(ini, TILE, tiros_in, audio):
    ini["inflado"] = 45; ini["atk_anim"] = 45; ini["timer"] = 135; audio.tocar("tiro")
    for k in range(8):
        a = k * (math.pi / 4)
        tiros_in.append({"x": (ini["x"] + 0.5) * TILE, "y": (ini["y"] + 0.5) * TILE, "vx": math.cos(a) * 4.3, "vy": math.sin(a) * 4.3, "tipo": "espinho", "dist": 0, "oid": "baiacu", "onome": ini["nome"]})

def atualizar_inimigos_v7(inimigos, p_cx, p_cy, w_s, h_s, paredes, pedras, buracos, portas, TILE, st, tiros_in, cocos, gosmas, audio, tomar_dano, mult_buff, on_kill=None):
    for ini in inimigos[:]:
        if ini["atk_anim"] > 0: ini["atk_anim"] -= 1
        if ini["veneno"] > 0:
            ini["veneno"] -= 1
            if ini["veneno"] % 30 == 0: ini["hp"] -= max(0.5, st["dano"] * 0.5) * (1.0 + 0.5 * max(0, st["contagem"].get("veneno", 0) - 1))
        if ini["hp"] <= 0:
            audio.tocar("morte")
            if not ini.get("aliado"):
                st["mortos_recentes"].append({"id": ini["id"], "nome": ini["nome"], "max_hp": ini["max_hp"], "vel": ini["vel"], "voa": ini["voa"]})
                if len(st["mortos_recentes"]) > 3: st["mortos_recentes"].pop(0)
                if on_kill: on_kill(ini["id"])
            inimigos.remove(ini)
            for j in inimigos:
                if j["id"] == "jester" and j["estado"] == "caixao" and not j.get("aliado"):
                    j["estado"] = "dancando"; j["atk_anim"] = 30
            continue
        if ini["id"] == "jester" and ini["estado"] == "caixao" and not ini.get("aliado"): continue

        if ini.get("aliado"):
            alvos_vivos = [x for x in inimigos if not x.get("aliado") and not (x["id"] == "jester" and x["estado"] == "caixao")]
            if alvos_vivos:
                alvo = min(alvos_vivos, key=lambda x: math.hypot(x["x"] - ini["x"], x["y"] - ini["y"]))
                mover_inimigo_inteligente(ini, alvo["x"] + 0.5, alvo["y"] + 0.5, (ini["vel"] * 1.15) / 60.0, paredes, pedras, buracos, portas, w_s, h_s)
                if math.hypot(alvo["x"] - ini["x"], alvo["y"] - ini["y"]) < 0.95 and ini["timer"] <= 0:
                    alvo["hp"] -= max(1.0, st["dano"] * 0.9); ini["timer"] = 35; ini["atk_anim"] = 20; audio.tocar("acerto")
            else:
                mover_inimigo_inteligente(ini, p_cx, p_cy, (ini["vel"] * 0.9) / 60.0, paredes, pedras, buracos, portas, w_s, h_s)
            ini["timer"] -= 1; continue

        ini["timer"] -= 1
        iid = ini["id"]
        dx_i, dy_i = p_cx - (ini["x"] + 0.5), p_cy - (ini["y"] + 0.5)
        dist_i = max(0.01, math.hypot(dx_i, dy_i))
        v_passo = (ini["vel"] * mult_buff) / 60.0

        if iid == "baiacu":
            mover_inimigo_inteligente(ini, p_cx, p_cy, v_passo, paredes, pedras, buracos, portas, w_s, h_s)
            if ini["inflado"] > 0: ini["inflado"] -= 1
            elif dist_i < 2.8 and ini["timer"] <= 0:
                disparar_espinhos_baiacu(ini, TILE, tiros_in, audio)
        elif iid == "marujo":
            mover_inimigo_inteligente(ini, p_cx, p_cy, v_passo, paredes, pedras, buracos, portas, w_s, h_s)
            if dist_i < 4.2 and ini["timer"] <= 0:
                ini["timer"] = 115; ini["atk_anim"] = 32; ang = math.atan2(dy_i, dx_i); audio.tocar("tiro")
                for da in [-0.26, 0.0, 0.26]:
                    tiros_in.append({"x": (ini["x"] + 0.5) * TILE, "y": (ini["y"] + 0.5) * TILE, "vx": math.cos(ang + da) * 4.4, "vy": math.sin(ang + da) * 4.4, "tipo": "fogo", "dist": 0, "max_dist": TILE * 3.8, "oid": iid, "onome": ini["nome"]})
        elif iid == "gaivota":
            if ini["estado"] == "rasante":
                ini["andando"] = True; ini["atk_anim"] = 10
                ini["x"] = max(1.0, min(w_s - 2.0, ini["x"] + ini["dir_x"] * v_passo * 2.2))
                ini["y"] = max(1.0, min(h_s - 2.0, ini["y"] + ini["dir_y"] * v_passo * 2.2))
                if ini["timer"] <= 0 or ini["x"] <= 1.05 or ini["x"] >= w_s - 2.05 or ini["y"] <= 1.05 or ini["y"] >= h_s - 2.05:
                    ini["estado"] = "normal"; ini["timer"] = 95
            else:
                mover_inimigo_inteligente(ini, p_cx + math.sin(ini["timer"] * 0.08) * 2.0, p_cy - 2.0, v_passo, paredes, pedras, buracos, portas, w_s, h_s)
                if ini["timer"] <= 0:
                    ini["estado"] = "rasante"; ini["timer"] = 38; ini["atk_anim"] = 38; ini["dir_x"] = dx_i / dist_i; ini["dir_y"] = dy_i / dist_i
        elif iid == "barba":
            if ini["estado"] == "explodindo":
                ini["andando"] = False; ini["atk_anim"] = 10
                if ini["timer"] <= 0: inimigos.remove(ini)
                continue
            mover_inimigo_inteligente(ini, p_cx, p_cy, v_passo, paredes, pedras, buracos, portas, w_s, h_s)
            if dist_i < 1.35:
                audio.tocar("explosao"); tomar_dano(2, iid, ini["nome"])
                ini["estado"] = "explodindo"; ini["timer"] = 16; ini["atk_anim"] = 16; ini["andando"] = False
                continue
        elif iid == "lude":
            mover_inimigo_inteligente(ini, p_cx, p_cy, v_passo * 0.85, paredes, pedras, buracos, portas, w_s, h_s)
            if dist_i < 6.0 and ini["timer"] <= 0:
                ini["timer"] = 155; ini["atk_anim"] = 35; audio.tocar("tiro")
                tiros_in.append({"x": (ini["x"] + 0.5) * TILE, "y": (ini["y"] + 0.5) * TILE, "vx": (dx_i / dist_i) * 6.5, "vy": (dy_i / dist_i) * 6.5, "tipo": "ancora", "dist": 0, "owner": ini, "oid": iid, "onome": ini["nome"]})
        elif iid == "chaos":
            mover_inimigo_inteligente(ini, p_cx, p_cy, v_passo, paredes, pedras, buracos, portas, w_s, h_s)
            if ini["timer"] <= 0:
                ini["timer"] = 120; ini["atk_anim"] = 28; audio.tocar("tiro")
                tiros_in.append({"x": (ini["x"] + 0.5) * TILE, "y": (ini["y"] + 0.5) * TILE, "vx": (dx_i / dist_i) * 4.6, "vy": (dy_i / dist_i) * 4.6, "tipo": "osso_pai", "dist": 0, "oid": iid, "onome": ini["nome"]})
        elif iid == "whioky":
            mover_inimigo_inteligente(ini, p_cx, p_cy, v_passo, paredes, pedras, buracos, portas, w_s, h_s)
        elif iid == "speok":
            mover_inimigo_inteligente(ini, p_cx, p_cy, v_passo * 1.15, paredes, pedras, buracos, portas, w_s, h_s)
            if dist_i < 1.45: ini["atk_anim"] = 20
        elif iid == "blade":
            ini["invisivel"] = 1 if dist_i > 2.2 else 0
            mover_inimigo_inteligente(ini, p_cx, p_cy, v_passo * 1.15, paredes, pedras, buracos, portas, w_s, h_s)
            if dist_i < 1.6: ini["atk_anim"] = 18

        elif iid == "jorge":
            if ini["estado"] == "fugindo":
                mover_inimigo_inteligente(ini, (w_s - p_cx), (h_s - p_cy), v_passo * 1.25, paredes, pedras, buracos, portas, w_s, h_s)
                if ini["timer"] <= 0: ini["estado"] = "normal"
            else:
                mover_inimigo_inteligente(ini, p_cx, p_cy, v_passo, paredes, pedras, buracos, portas, w_s, h_s)
        elif iid == "davy":
            mover_inimigo_inteligente(ini, p_cx, p_cy, v_passo * 0.8, paredes, pedras, buracos, portas, w_s, h_s)
            if ini["timer"] <= 0:
                ini["timer"] = 130; ini["atk_anim"] = 28
                if random.random() < 0.5: cocos.append({"x": p_cx, "y": p_cy, "tempo": 70, "bn": ini["nome"], "oid": iid})
                else: tiros_in.append({"x": (ini["x"] + 0.5) * TILE, "y": (ini["y"] + 0.5) * TILE, "vx": (dx_i / dist_i) * 4.2, "vy": (dy_i / dist_i) * 4.2, "tipo": "banana", "dist": 0, "oid": iid, "onome": ini["nome"]})
        elif iid == "mumia":
            if ini["timer"] <= 0:
                ini["timer"] = random.randint(45, 95)
                ang_r = random.uniform(0, 2 * math.pi)
                ini["dir_x"], ini["dir_y"] = math.cos(ang_r), math.sin(ang_r)
            if not mover_inimigo_inteligente(ini, ini["x"] + 0.5 + ini["dir_x"] * 2.0, ini["y"] + 0.5 + ini["dir_y"] * 2.0, v_passo * 0.95, paredes, pedras, buracos, portas, w_s, h_s):
                ini["timer"] = 0
            ini["gosma_dist"] = ini.get("gosma_dist", 0.0) + v_passo * 0.95
            if ini["gosma_dist"] >= 0.5:
                ini["gosma_dist"] = 0.0
                gosmas.append({"x": ini["x"] + 0.5, "y": ini["y"] + 0.5, "tempo": 180, "aliada": False})
        elif iid == "snake_boss":
            mover_inimigo_inteligente(ini, p_cx, p_cy, v_passo, paredes, pedras, buracos, portas, w_s, h_s)
        elif iid == "jester":
            mover_inimigo_inteligente(ini, (w_s - p_cx), (h_s - p_cy), v_passo * 1.15, paredes, pedras, buracos, portas, w_s, h_s)

        if dist_i < 0.92 and ini["estado"] != "explodindo" and iid != "jester":
            if iid == "jorge" and ini["estado"] != "fugindo":
                st["ouro"] = max(0, st["ouro"] - 2); ini["estado"] = "fugindo"; ini["timer"] = 140; ini["atk_anim"] = 24; audio.tocar("dano")
            elif iid != "jorge":
                ini["atk_anim"] = 18; tomar_dano(1, iid, ini["nome"])

def atualizar_boss_v7(boss, p_cx, p_cy, lado_p, w_s, h_s, TILE, st, tiros_in, cocos, inimigos, audio, tomar_dano, idioma, andar):
    if not boss or boss["hp"] <= 0: return
    ix = 0 if idioma == "PT" else 1
    bn = boss["nome"][ix]
    bid = boss["id"]
    boss["timer"] -= 1
    dx, dy = p_cx - boss["x"], p_cy - boss["y"]
    dist = max(0.01, math.hypot(dx, dy))
    esc_b = boss.get("escala", 1.0)

    if bid == "aranha":
        if boss["timer"] <= 0:
            boss["timer"] = 95
            boss["vx"], boss["vy"] = (dx / dist) * 0.08, (dy / dist) * 0.08
            ang = math.atan2(dy, dx)
            for d_a in [-0.35, 0.0, 0.35]:
                tiros_in.append({"x": boss["x"] * TILE, "y": boss["y"] * TILE, "vx": math.cos(ang + d_a) * 5.2, "vy": math.sin(ang + d_a) * 5.2, "tipo": "banana", "dist": 0, "oid": bid, "onome": bn})
        boss["x"] = max(2.0, min(w_s - 2.0, boss["x"] + boss["vx"]))
        boss["y"] = max(2.0, min(h_s - 2.0, boss["y"] + boss["vy"]))

    elif bid == "minotauro":
        if boss["estado"] == "idle" and boss["timer"] <= 0:
            if dist < 5.5 and random.random() < 0.45:
                boss["estado"] = "ancora"; boss["timer"] = 85
                tiros_in.append({"x": boss["x"] * TILE, "y": boss["y"] * TILE, "vx": (dx / dist) * 6.8, "vy": (dy / dist) * 6.8, "tipo": "ancora_boss", "dist": 0, "owner": boss, "oid": bid, "onome": bn})
            else:
                boss["estado"] = "aviso_charge"; boss["timer"] = 45
                boss["vx"], boss["vy"] = (dx / dist) * 0.17, (dy / dist) * 0.17
                boss["alvo_x"] = max(2.0, min(w_s - 2.0, boss["x"] + (dx / dist) * 9.0))
                boss["alvo_y"] = max(2.0, min(h_s - 2.0, boss["y"] + (dy / dist) * 9.0))
        elif boss["estado"] == "aviso_charge":
            if boss["timer"] <= 0: boss["estado"] = "charge"; boss["timer"] = 55; audio.tocar("explosao")
        elif boss["estado"] == "charge":
            nx, ny = boss["x"] + boss["vx"], boss["y"] + boss["vy"]
            if nx < 1.8 or nx > w_s - 1.8 or ny < 1.8 or ny > h_s - 1.8 or boss["timer"] <= 0:
                boss["estado"] = "idle"; boss["timer"] = 75
            else:
                boss["x"], boss["y"] = nx, ny
            if dist < 1.25 * esc_b:
                tomar_dano(2, bid, bn); boss["estado"] = "idle"; boss["timer"] = 85
        elif boss["estado"] == "tapa":
            if boss["timer"] <= 0:
                if dist < 2.1 * esc_b:
                    tomar_dano(1, bid, bn)
                    st["empurrao"] = ((dx / dist) * 14.0, (dy / dist) * 14.0)
                boss["estado"] = "idle"; boss["timer"] = 80
        else:
            boss["x"] += (dx / dist) * 0.03; boss["y"] += (dy / dist) * 0.03

    elif bid == "cerberus":
        if boss["estado"] == "idle" and boss["timer"] <= 0:
            if random.random() < 0.55:
                boss["estado"] = "salto"; boss["timer"] = 90; boss["invul"] = True
                boss["alvo_x"], boss["alvo_y"] = p_cx, p_cy
            else:
                boss["timer"] = 105
                for k in range(-3, 4):
                    if k == 0: continue
                    a = math.atan2(dy, dx) + k * 0.22
                    tiros_in.append({"x": boss["x"] * TILE, "y": boss["y"] * TILE, "vx": math.cos(a) * 5.0, "vy": math.sin(a) * 5.0, "tipo": "fogo_azul", "dist": 0, "oid": bid, "onome": bn})
        elif boss["estado"] == "salto":
            if boss["timer"] > 30:
                boss["alvo_x"] = max(2.2, min(w_s - 2.2, p_cx))
                boss["alvo_y"] = max(2.2, min(h_s - 2.2, p_cy))
            elif boss["timer"] <= 0:
                boss["x"], boss["y"] = boss["alvo_x"], boss["alvo_y"]
                boss["invul"] = False; boss["estado"] = "idle"; boss["timer"] = 95; audio.tocar("explosao")
                for k in range(10):
                    a = k * (math.pi / 5)
                    tiros_in.append({"x": boss["x"] * TILE, "y": boss["y"] * TILE, "vx": math.cos(a) * 4.6, "vy": math.sin(a) * 4.6, "tipo": "fogo", "dist": 0, "oid": bid, "onome": bn})

    elif bid == "dragao":
        e = boss["estado"]
        cx_s, cy_s = w_s // 2 + 0.5, h_s // 2 + 0.5
        if e != "furia" and boss["hp"] <= boss["max_hp"] * 0.25:  # 3º ataque: fúria final
            e = boss["estado"] = "furia"; boss["timer"] = 50; boss["invul"] = False; audio.tocar("explosao")

        if e == "idle":
            if boss["timer"] <= 0:
                boss["estado"] = "alinhar"; boss["timer"] = 40; boss["sub"] = 0
        elif e == "alinhar":  # aparece na esquerda, na altura do jogador, e avisa antes de correr
            boss["x"] = 2.0
            if boss["timer"] > 14: boss["y"] = max(2.0, min(h_s - 2.0, p_cy))
            if boss["timer"] <= 0:
                boss["estado"] = "correr"; audio.tocar("explosao")
        elif e == "correr":  # 1º ataque: atravessa a sala da esquerda para a direita
            boss["x"] += 0.22
            if boss["x"] >= w_s - 2.0:
                boss["x"] = w_s - 2.0; boss["sub"] += 1
                if boss["sub"] < 3: boss["estado"] = "alinhar"; boss["timer"] = 40
                else: boss["estado"] = "centro"; boss["timer"] = 45; boss["invul"] = True
        elif e == "centro":  # vai para o meio, já invencível
            boss["x"] += (cx_s - boss["x"]) * 0.12; boss["y"] += (cy_s - boss["y"]) * 0.12
            if boss["timer"] <= 0:
                boss["x"], boss["y"] = cx_s, cy_s
                boss["estado"] = "ondas"; boss["timer"] = 1; boss["sub"] = 0
        elif e == "ondas":  # 2º ataque: ondas alternadas
            if boss["timer"] <= 0:
                if boss["sub"] >= 8:
                    boss["estado"] = "idle"; boss["timer"] = 60; boss["invul"] = False
                else:
                    passo = 2 * math.pi / 14
                    # onda par mira no jogador; a ímpar cobre os vãos: parado, sempre leva tiro
                    if boss["sub"] % 2 == 0: boss["ang_onda"] = math.atan2(dy, dx)
                    base = boss["ang_onda"] + (passo / 2 if boss["sub"] % 2 else 0.0)
                    for k in range(14):
                        a = base + k * passo
                        tiros_in.append({"x": boss["x"] * TILE, "y": boss["y"] * TILE, "vx": math.cos(a) * 3.6, "vy": math.sin(a) * 3.6, "tipo": "fogo_azul", "dist": 0, "oid": bid, "onome": bn})
                    boss["sub"] += 1; boss["timer"] = 30; audio.tocar("tiro")
        elif e == "furia":  # persegue devagar e solta rajadas triplas
            boss["x"] += (dx / dist) * 0.022; boss["y"] += (dy / dist) * 0.022
            if boss["timer"] <= 0:
                boss["timer"] = 75; audio.tocar("tiro")
                for k in (-1, 0, 1):
                    a = math.atan2(dy, dx) + k * 0.24
                    tiros_in.append({"x": boss["x"] * TILE, "y": boss["y"] * TILE, "vx": math.cos(a) * 5.0, "vy": math.sin(a) * 5.0, "tipo": "fogo_azul", "dist": 0, "oid": bid, "onome": bn})

    elif bid == "medusa":
        cobras_vivas = [i for i in inimigos if i["id"] == "snake_boss"]
        if boss["estado"] == "olhar":
            boss["invul"] = True
            boss["x"] += (w_s * 0.5 - boss["x"]) * 0.18
            boss["y"] += (2.3 - boss["y"]) * 0.18
            if boss["timer"] == 1:
                audio.tocar("explosao")
                if p_cy >= boss["y"]:
                    st["petrificado"] = 105
                    boss["estado"] = "bote"; boss["timer"] = 50; boss["invul"] = False
                else:
                    boss["estado"] = "idle"; boss["timer"] = 95; boss["invul"] = False
            elif boss["timer"] <= 0:
                boss["estado"] = "idle"; boss["timer"] = 95; boss["invul"] = False
        elif boss["estado"] == "bote":
            boss["invul"] = False
            boss["x"] += (dx / dist) * 0.16; boss["y"] += (dy / dist) * 0.16
            if dist < 1.15 * esc_b: tomar_dano(1, bid, bn); boss["estado"] = "idle"; boss["timer"] = 90
        else:
            boss["invul"] = len(cobras_vivas) > 0
            boss["x"] += (dx / dist) * 0.025; boss["y"] += (dy / dist) * 0.025
            if boss["timer"] <= 0 and not boss["invul"]:
                if random.random() < 0.65:
                    boss["estado"] = "olhar"; boss["timer"] = 60; boss["invul"] = True
                else:
                    boss["timer"] = 140
                    for _ in range(5):
                        inimigos.append({"id": "snake_boss", "nome": bn, "x": float(random.randint(2, w_s - 3)), "y": float(random.randint(2, h_s - 3)), "hp": 2, "max_hp": 2, "vel": 2.4, "voa": False, "timer": 40, "estado": "normal", "dir_x": 1.0, "dir_y": 0.0, "inflado": 0, "invisivel": 0, "veneno": 0, "aliado": False, "atk_anim": 0, "andando": False})

    elif bid == "kraken_t":
        boss["x"], boss["y"] = w_s * (0.35 if p_cx < w_s * 0.5 else 0.65), 0.4  # acerta o tentáculo do seu lado
        if boss["timer"] <= 0:
            boss["timer"] = 80
            for _ in range(4):
                cocos.append({"x": random.uniform(2.0, w_s - 2.0), "y": random.uniform(2.5, h_s - 2.0), "tempo": 75, "bn": bn, "oid": bid, "dano": 1})
            for tx_k in [w_s * 0.35, w_s * 0.65]:
                a = math.atan2(p_cy - 0.5, p_cx - tx_k)
                tiros_in.append({"x": tx_k * TILE, "y": 1.2 * TILE, "vx": math.cos(a) * 4.8, "vy": math.sin(a) * 4.8, "tipo": "fogo_azul", "dist": 0, "oid": bid, "onome": bn})

    elif bid == "kraken_full":
        boss["x"], boss["y"] = w_s * 0.5, 0.4
        pct_hp = boss["hp"] / max(1.0, boss["max_hp"])

        invocados_vivos = [i for i in inimigos if i.get("invocado_kraken")]
        if boss["marcos_invoc"] and pct_hp <= boss["marcos_invoc"][0] and not invocados_vivos:
            boss["marcos_invoc"].pop(0)
            boss["invul"] = True; audio.tocar("porta")
            comuns_k = [t for t in TIPOS_INIMIGOS if t["id"] not in ("jester", "mumia")]
            for _ in range(random.randint(4, 6)):
                base = random.choice(comuns_k)
                inimigos.append({
                    "id": base["id"], "nome": base["nome"], "x": float(random.randint(2, w_s - 3)), "y": float(random.randint(3, h_s - 3)),
                    "hp": base["hp"] + 4, "max_hp": base["hp"] + 4, "vel": base["vel"], "voa": base["voa"],
                    "timer": 40, "estado": "normal", "dir_x": 1.0, "dir_y": 0.0, "inflado": 0, "invisivel": 0, "veneno": 0,
                    "aliado": False, "atk_anim": 0, "andando": False, "gosma_dist": 0.0, "invocado_kraken": True
                })
        elif boss["invul"] and not invocados_vivos:
            boss["invul"] = False

        if not boss["terremoto_feito"] and pct_hp <= 0.50:
            boss["terremoto_feito"] = True
            st["shake_t"] = 45; audio.tocar("explosao")
            for _ in range(6):
                cocos.append({"x": random.uniform(2.0, w_s - 2.0), "y": random.uniform(2.2, h_s - 2.0), "tempo": 85, "bn": bn, "oid": bid, "dano": 2})

        if boss["rajadas_rest"] > 0:
            boss["rajada_cd"] -= 1
            if boss["rajada_cd"] <= 0:
                boss["rajadas_rest"] -= 1; boss["rajada_cd"] = 18; audio.tocar("tiro")
                ang_k = math.atan2(p_cy - 0.5, p_cx - boss["x"])
                for k_i in [-2, -1, 0, 1, 2]:
                    a = ang_k + k_i * 0.22
                    tiros_in.append({"x": boss["x"] * TILE, "y": 1.2 * TILE, "vx": math.cos(a) * 5.2, "vy": math.sin(a) * 5.2, "tipo": "tinta", "dist": 0, "oid": bid, "onome": bn})

        if boss["varrida_t"] > 0:
            boss["varrida_t"] -= 1
            if boss["varrida_t"] == 1:
                audio.tocar("explosao")
                zona_ok = (p_cx < 4.2) if boss["zona_segura"] == "ESQ" else (p_cx > w_s - 4.2)
                if not zona_ok: tomar_dano(2, bid, bn)

        if boss["timer"] <= 0 and boss["rajadas_rest"] == 0 and boss["varrida_t"] == 0:
            if random.random() < 0.55:
                boss["rajadas_rest"] = 3; boss["rajada_cd"] = 4; boss["timer"] = 135
            else:
                boss["zona_segura"] = random.choice(["ESQ", "DIR"])
                boss["varrida_t"] = 75; boss["timer"] = 145

    if dist < 1.25 * esc_b and bid not in ("medusa", "kraken_t", "kraken_full") and not boss.get("invul") and boss.get("estado") != "alinhar":
        tomar_dano(1, bid, bn)

def atualizar_boss_culpa(bc, p_cx, p_cy, w_s, h_s, TILE, st, tiros_in, inimigos, audio, tomar_dano, idioma):
    if not bc or bc["hp"] <= 0: return
    ix = 0 if idioma == "PT" else 1
    bn = bc["nome"][ix]
    bid = bc["id"]
    p_nome = bc["pers_nome"]
    dx, dy = p_cx - bc["x"], p_cy - bc["y"]
    dist = max(0.01, math.hypot(dx, dy))
    bc["lado"] = "esq" if dx < -0.2 else ("costas" if dy < -abs(dx) else "dir")

    if bc["dash_t"] > 0:
        bc["dash_t"] -= 1
        nx = max(1.8, min(w_s - 1.8, bc["x"] + bc["dash_vx"]))
        ny = max(1.8, min(h_s - 1.8, bc["y"] + bc["dash_vy"]))
        bc["x"], bc["y"] = nx, ny
        if dist < 1.35:
            tomar_dano(2, bid, bn); bc["dash_t"] = 0
        return

    v_p = bc["vel"] / 60.0
    if dist > 2.2:
        bc["x"] = max(1.8, min(w_s - 1.8, bc["x"] + (dx / dist) * v_p))
        bc["y"] = max(1.8, min(h_s - 1.8, bc["y"] + (dy / dist) * v_p))

    bc["tiro_cd"] -= 1
    if bc["tiro_cd"] <= 0:
        bc["tiro_cd"] = 28 if p_nome == "Vanne" else (48 if p_nome == "Barnaby" else 36)
        ang = math.atan2(dy, dx); audio.tocar("tiro")
        tiros_in.append({"x": bc["x"] * TILE, "y": bc["y"] * TILE, "vx": math.cos(ang) * 5.6, "vy": math.sin(ang) * 5.6, "tipo": "espectro", "dist": 0, "oid": bid, "onome": bn})

    bc["esp_cd"] -= 1
    if bc["esp_cd"] <= 0:
        bc["esp_cd"] = 210; audio.tocar("explosao")
        ang = math.atan2(dy, dx)
        if p_nome == "Vanne":
            bc["dash_t"] = 18; bc["dash_vx"] = math.cos(ang) * 0.24; bc["dash_vy"] = math.sin(ang) * 0.24
        elif p_nome == "Mirella":
            for k in range(12):
                a = k * (math.pi / 6)
                tiros_in.append({"x": bc["x"] * TILE, "y": bc["y"] * TILE, "vx": math.cos(a) * 5.4, "vy": math.sin(a) * 5.4, "tipo": "fogo_azul", "dist": 0, "oid": bid, "onome": bn})
        elif p_nome == "Barnaby":
            bc["dash_t"] = 50; bc["dash_vx"] = math.cos(ang) * 0.20; bc["dash_vy"] = math.sin(ang) * 0.20
        elif p_nome == "Kael":
            for _ in range(3):
                inimigos.append({"id": "speok", "nome": "Espectro de Kael", "x": float(random.randint(2, w_s - 3)), "y": float(random.randint(2, h_s - 3)), "hp": 5, "max_hp": 5, "vel": 2.1, "voa": True, "timer": 30, "estado": "normal", "dir_x": 1.0, "dir_y": 0.0, "inflado": 0, "invisivel": 0, "veneno": 0, "aliado": False, "atk_anim": 0, "andando": False, "gosma_dist": 0.0, "invocado_kraken": False})

def main():
    pygame.init()
    info = pygame.display.Info()
    RW, RH = (info.current_w, info.current_h) if info.current_w > 0 else (1280, 720)
    RW, RH = max(RW, RH), min(RW, RH)
    # O jogo é desenhado numa tela deitada de 720 de altura e depois ampliado para o aparelho.
    H = 720
    W = max(960, int(round(H * RW / RH)))
    os.environ["SDL_RENDER_SCALE_QUALITY"] = "1"  # ampliação suave, sem serrilhar o texto
    try:
        if not pygame.SCALED: raise pygame.error("sem SCALED")
        pygame.display.set_mode((W, H), pygame.SCALED | pygame.FULLSCREEN)
    except pygame.error:
        pygame.display.set_mode((RW, RH))
    tela = pygame.Surface((W, H)).convert()

    def mostrar():
        real = pygame.display.get_surface()
        if real.get_size() == (W, H): real.blit(tela, (0, 0))
        else: pygame.transform.smoothscale(tela, real.get_size(), real)
        pygame.display.flip()

    def para_tela(pos):
        larg, alt = pygame.display.get_surface().get_size()
        return (int(pos[0] * W / larg), int(pos[1] * H / alt))
    pygame.display.set_caption("O S (THE CHEST) - v7.1 / 1.1")
    clock = pygame.time.Clock()
    avisar_fechamento_anterior()
    etapa("audio")
    audio = SistemaAudio()
    etapa("fontes")

    f_titulo = pygame.font.SysFont("arial", max(32, H // 14), bold=True)
    f_sub = pygame.font.SysFont("arial", max(20, H // 24), bold=True)
    f_txt = pygame.font.SysFont("arial", max(16, H // 26))
    f_peq = pygame.font.SysFont("arial", max(14, H // 31))
    TILE = max(26, min((W - 500) // 13, (H - 72) // 11))
    banco_artes = carregar_banco_artes_v7(TILE, W, H)
    sp_dir, sp_esq, sp_costas = carregar_sprite_croster_2x2(TILE)
    etapa("sprites dos inimigos")
    sprites_ini = gerar_sprites_inimigos(TILE)
    sprites_ini["snake_boss"] = sprites_ini["speok"]
    sp_pixel_sel = criar_surface_pixel_croster(max(5, H // 105))

    idioma = "PT"
    estado, slot_atual, save_atual, idx_pers, apagando, ticks = "TITULO", None, None, 0, False, 0
    pausado, confirmando_reset, game_over, eid_aberto = False, False, False, False
    modo_jogo = "HISTORIA"
    best_aba, best_pag = "INI", 0
    ticks_prontos = 0
    etapa("primeira tela")
    diario_ativo = False
    seed_ativa = ""
    seed_editando = False
    esp_finger = None
    esp_press_t = 0
    esp_usou_finger = False
    quer_descer = False
    rota_especial = None
    bosses_usados = set()
    bosses_ativos = []
    fila_rush = []
    fila_culpa = []
    cutscene_boss_t = 0
    bosses_vistos_run = set()
    causa_morte_id, causa_morte_nome = "chaos", "Chaos"

    bau_final_ativo = False
    bau_final_y = 0.0
    porta_rush_aberta = False
    porta_culpa_aberta = False
    cutscene_final_tipo = None
    cutscene_final_frames = []
    cutscene_final_t = 0

    st = {"dano": 1.0, "cd_tiro": 17, "vel_tiro": 7.8, "vel_bonus": 0.0, "max_cor": 4, "vida_meios": 8,
          "ouro": 0, "voa": False, "imune_slow": False, "imprecisao": 0.0, "quica": 0, "escala": 1.0,
          "contagem": {}, "itens_objs": [], "colar": None, "carga_esp": 0.0, "seg_esp": False,
          "tempo_esp": 0.0, "foco_tipo": {}, "sabres_t": 0, "msg_temp": "", "msg_temp_t": 0,
          "amp_cd": 1800, "amp_ativo": 0, "amp_evento": 0, "tiro_num": 0, "lado_alt": 1,
          "petrificado": 0, "empurrao": (0.0, 0.0), "tem_grimorio": False, "mortos_recentes": [],
          "dash_t": 0, "dash_vx": 0.0, "dash_vy": 0.0, "dash_tipo": None, "dano_no_andar": 0,
          "tinta_t": 0, "shake_t": 0, "ancora_puxao": None, "ancora_mov_acum": 0.0, "ancora_ang_ult": None, "joy_ult": (0.0, 0.0),
          "tempo_1_5": 0.0, "tempo_6_10": 0.0, "slash_t": 0, "slash_ang": 0.0,
          "salas_mare": 0, "esp_mira_ang": 0.0}
    vel_base = 3.8
    invencivel_frames, lento_frames, tiro_cd = 0, 0, 0
    andar, salas, layouts, at, vis, salas_limpas, boss_ok, msg_key = 1, {}, {}, (0, 0), set(), set(), False, "av_inicio"
    secreta_info = None
    salas_dados = {}
    w_s, h_s, paredes, portas, pedras, buracos, sem_parede_topo = 17, 13, set(), {}, set(), set(), False
    px, py, vx_p, vy_p, lado, andando = 0.0, 0.0, 0.0, 0.0, "dir", False

    inimigos, tiros_player, tiros_inimigos, cocos_alvos, gosmas = [], [], [], [], []
    raios, explosoes = [], []
    dedos = {}
    finger_esq, finger_dir = None, None
    joy_esq_pos, joy_dir_pos = None, None

    def _serializar_salas_dados():
        out_sd = {}
        for k_pos, v_sd in salas_dados.items():
            ks = f"{k_pos[0]},{k_pos[1]}"
            loot_s = []
            for lt in v_sd.get("loot", []):
                item_s = {"tipo": lt["tipo"], "x": lt["x"], "y": lt["y"], "preco": lt.get("preco", 0)}
                if "val" in lt: item_s["val"] = lt["val"]
                if "dado" in lt: item_s["dado_id"] = lt["dado"]["id"]
                loot_s.append(item_s)
            out_sd[ks] = {
                "bau_aberto": v_sd.get("bau_aberto", False),
                "sub_secreta": v_sd.get("sub_secreta"),
                "baus_multi": v_sd.get("baus_multi", []),
                "refil": v_sd.get("refil"),
                "loot": loot_s
            }
        return out_sd

    def _restaurar_salas_dados(raw_sd):
        res_sd = {}
        for ks, v_sd in raw_sd.items():
            px_s, py_s = map(int, ks.split(","))
            loot_r = []
            for lt in v_sd.get("loot", []):
                item_r = {"tipo": lt["tipo"], "x": lt["x"], "y": lt["y"], "preco": lt.get("preco", 0)}
                if "val" in lt: item_r["val"] = lt["val"]
                if lt["tipo"] == "item":
                    dd = next((x for x in ITENS_CAT if x["id"] == lt.get("dado_id")), None)
                    if dd: item_r["dado"] = dd
                    else: continue
                elif lt["tipo"] == "colar":
                    dd = next((c for c in COLARES_CAT if c["id"] == lt.get("dado_id")), None)
                    if dd: item_r["dado"] = dd
                    else: continue
                loot_r.append(item_r)
            res_sd[(px_s, py_s)] = {
                "bau_aberto": v_sd.get("bau_aberto", False),
                "sub_secreta": v_sd.get("sub_secreta"),
                "baus_multi": v_sd.get("baus_multi", []),
                "refil": v_sd.get("refil"),
                "loot": loot_r
            }
        return res_sd

    def salvar_estado_run_completo(ativa=True):
        if not save_atual or not slot_atual: return
        save_atual["run_ativa"] = ativa
        if ativa:
            sec_s = None
            if secreta_info:
                sec_s = {
                    "origem": list(secreta_info["origem"]), "dir": secreta_info["dir"],
                    "pos": list(secreta_info["pos"]), "aberta": secreta_info["aberta"]
                }
            save_atual["run_data"] = {
                "andar": andar, "modo": modo_jogo, "rota_especial": rota_especial,
                "diario_ativo": diario_ativo, "seed_ativa": seed_ativa,
                "vida_meios": st["vida_meios"], "max_cor": st["max_cor"], "ouro": st["ouro"],
                "salas_mare": st.get("salas_mare", 0),
                "itens_ids": [it["id"] for it in st["itens_objs"]],
                "colar_id": st["colar"]["id"] if st["colar"] else None,
                "tempo_1_5": st["tempo_1_5"], "tempo_6_10": st["tempo_6_10"],
                "at": list(at), "px": px, "py": py, "boss_ok": boss_ok,
                "salas": {f"{k[0]},{k[1]}": v for k, v in salas.items()},
                "layouts": {f"{k[0]},{k[1]}": v for k, v in layouts.items()},
                "vis": [list(p) for p in vis],
                "salas_limpas": [list(p) for p in salas_limpas],
                "secreta_info": sec_s,
                "salas_dados": _serializar_salas_dados()
            }
        else:
            save_atual.pop("run_data", None)
        saves = carregar_saves(); saves[slot_atual] = save_atual; salvar_dados(saves)

    def carregar_sala_atual():
        nonlocal w_s, h_s, paredes, portas, pedras, buracos, sem_parede_topo, inimigos, tiros_player, tiros_inimigos, cocos_alvos, gosmas, msg_key, bosses_ativos, cutscene_boss_t, fila_rush, fila_culpa
        portais = [d for d, (dx, dy) in [("N",(0,-1)),("S",(0,1)),("O",(-1,0)),("L",(1,0))]
                   if (at[0]+dx, at[1]+dy) in salas and (salas[(at[0]+dx, at[1]+dy)] != "SECRETA" or (secreta_info and secreta_info["aberta"]))]
        t_sala = salas[at]
        w_s, h_s, paredes, portas, pedras, buracos, sem_parede_topo = criar_mapa_sala(t_sala, layouts[at], portais, andar, modo_jogo)
        preparar_sala_v4(at, t_sala, w_s, h_s, salas_dados, st["contagem"])
        raios.clear(); explosoes.clear(); tiros_player.clear(); tiros_inimigos.clear(); cocos_alvos.clear(); gosmas.clear(); st["foco_tipo"].clear()
        st["ancora_puxao"] = None; st["ancora_mov_acum"] = 0.0; st["ancora_ang_ult"] = None
        bosses_ativos = []
        if at not in salas_limpas and t_sala == "NORMAL":
            inimigos = spawnar_inimigos_sala(t_sala, layouts[at], w_s, h_s, paredes, pedras, buracos, andar)
            if modo_jogo == "SOBREVIVENCIA" and (diario_ativo or seed_ativa) and obter_mod_diario(seed_ativa or gerar_seed_diaria()) == 0:
                for ini_m in inimigos:
                    ini_m["hp"] = round(ini_m["hp"] * 1.2, 1)
                    ini_m["max_hp"] = ini_m["hp"]
            if not inimigos: salas_limpas.add(at)
            else: msg_key = "av_luta"
        elif at not in salas_limpas and t_sala == "BOSS":
            inimigos = []
            b_inst = sortear_boss_andar(andar, modo_jogo, bosses_usados)
            bosses_ativos = [b_inst]
            if at not in bosses_vistos_run:
                bosses_vistos_run.add(at); cutscene_boss_t = 105
            msg_key = "av_luta"
        elif at not in salas_limpas and t_sala == "RUSH_ARENA":
            inimigos = []
            fila_rush = criar_fila_rush(w_s, h_s)
            trio = fila_rush[:3]; fila_rush = fila_rush[3:]
            pos_r = [(w_s * 0.25, 4.5), (w_s * 0.50, 4.5), (w_s * 0.75, 4.5)]
            bosses_ativos = [criar_instancia_boss(b, 10, 2.2, pos_r[idx][0], pos_r[idx][1]) for idx, b in enumerate(trio)]
            msg_key = "av_luta"
        elif at not in salas_limpas and t_sala == "CULPA_BOSS":
            inimigos = []
            fila_culpa = criar_piratas_culpa(w_s, h_s)
            prim = fila_culpa.pop(0)
            bosses_ativos = [prim]
            msg_key = "av_luta"
        else:
            inimigos = []; salas_limpas.add(at)

    def iniciar_andar(num, resetar_run=False, restaurar_save=False, tipo_esp=None):
        nonlocal andar, rota_especial, salas, layouts, secreta_info, at, vis, salas_limpas, boss_ok, msg_key, px, py, vx_p, vy_p, pausado, confirmando_reset, game_over, eid_aberto, vel_base, invencivel_frames, lento_frames, dedos, finger_esq, finger_dir, joy_esq_pos, joy_dir_pos, salas_dados, bosses_usados, bosses_ativos, bosses_vistos_run, bau_final_ativo, bau_final_y, porta_rush_aberta, porta_culpa_aberta, cutscene_final_tipo, diario_ativo, seed_ativa, esp_finger
        garantir_campos_save(save_atual)
        if restaurar_save and save_atual.get("run_data"):
            rd_pre = save_atual["run_data"]
            diario_ativo = rd_pre.get("diario_ativo", False)
            seed_ativa = rd_pre.get("seed_ativa", "")
        if modo_jogo == "SOBREVIVENCIA" and (diario_ativo or seed_ativa):
            s_ref = seed_ativa if seed_ativa else gerar_seed_diaria()
            random.seed(calcular_seed_num(s_ref, num))
        rota_especial = tipo_esp
        andar = num; salas, layouts, secreta_info = gerar_andar(andar, tipo_esp); salas_dados = {}; bosses_ativos = []; bosses_vistos_run = set()
        at, vis, salas_limpas, boss_ok = (0, 0), {(0, 0)}, {(0, 0)}, False
        pausado, confirmando_reset, game_over, eid_aberto = False, False, False, False
        bau_final_ativo, bau_final_y, porta_rush_aberta, porta_culpa_aberta, cutscene_final_tipo = False, 0.0, False, False, None
        invencivel_frames, lento_frames = 0, 0; vx_p, vy_p = 0.0, 0.0
        st["dano_no_andar"] = 0; st["sabres_t"] = 0; st["dash_t"] = 0; st["tinta_t"] = 0; st["shake_t"] = 0
        st["ancora_puxao"] = None; st["ancora_mov_acum"] = 0.0; st["ancora_ang_ult"] = None; st["slash_t"] = 0
        st["seg_esp"] = False; esp_finger = None
        dedos.clear(); finger_esq = None; finger_dir = None; joy_esq_pos = None; joy_dir_pos = None
        pers_info = next((p for p in PERSONAGENS if p["nome"] == save_atual["personagem"]), PERSONAGENS[0])
        vel_base = 2.6 + pers_info["velocidade"] * 0.45
        if resetar_run or st["vida_meios"] <= 0:
            bosses_usados = set()
            st.update({"dano": 1.0, "cd_tiro": 17, "vel_tiro": 7.8, "vel_bonus": 0.0, "max_cor": pers_info["vida"],
                       "vida_meios": pers_info["vida"] * 2, "ouro": 0, "voa": pers_info["voa"], "imune_slow": False,
                       "imprecisao": 0.0, "quica": 0, "escala": 1.0, "contagem": {}, "itens_objs": [], "colar": None,
                       "carga_esp": 0.0, "seg_esp": False, "tempo_esp": 0.0, "foco_tipo": {}, "sabres_t": 0,
                       "msg_temp": "", "msg_temp_t": 0, "amp_cd": 1800, "amp_ativo": 0, "amp_evento": 0,
                       "tiro_num": 0, "lado_alt": 1, "petrificado": 0, "empurrao": (0.0, 0.0),
                       "tem_grimorio": (pers_info["nome"] == "Kael"), "mortos_recentes": [], "dash_t": 0, "dano_no_andar": 0,
                       "tinta_t": 0, "shake_t": 0, "ancora_puxao": None, "ancora_mov_acum": 0.0, "ancora_ang_ult": None, "joy_ult": (0.0, 0.0),
                       "tempo_1_5": 0.0, "tempo_6_10": 0.0, "slash_t": 0, "slash_ang": 0.0,
                       "salas_mare": 0, "esp_mira_ang": 0.0})
            if modo_jogo == "SOBREVIVENCIA" and (diario_ativo or seed_ativa):
                s_ref = seed_ativa if seed_ativa else gerar_seed_diaria()
                mod_d = obter_mod_diario(s_ref)
                if mod_d == 0:
                    st["dano"] += 1.0
                elif mod_d == 1:
                    st["cd_tiro"] = max(8, int(st["cd_tiro"] * 0.80))
                elif mod_d == 2 and not restaurar_save:
                    col_rng = random.Random(calcular_seed_num(s_ref, 77))
                    st["colar"] = col_rng.choice(COLARES_CAT)
                    registrar_reliquia_save(save_atual, slot_atual, st["colar"]["id"], eh_colar=True)
                elif mod_d == 3:
                    st["max_cor"] += 1; st["vida_meios"] = st["max_cor"] * 2; st["vel_bonus"] += 0.5
        rd = save_atual.get("run_data") if restaurar_save else None
        if rd:
            st["ouro"] = rd.get("ouro", 0)
            st["salas_mare"] = rd.get("salas_mare", 0)
            st["tempo_1_5"] = rd.get("tempo_1_5", 0.0)
            st["tempo_6_10"] = rd.get("tempo_6_10", 0.0)
            for iid_s in rd.get("itens_ids", []):
                it_obj = next((x for x in ITENS_CAT if x["id"] == iid_s), None)
                if it_obj:
                    aplicar_item_v4(iid_s, st); st["itens_objs"].append(it_obj)
            cid_s = rd.get("colar_id")
            if cid_s:
                st["colar"] = next((c for c in COLARES_CAT if c["id"] == cid_s), None)
            st["max_cor"] = max(st["max_cor"], rd.get("max_cor", st["max_cor"]))
            st["vida_meios"] = min(st["max_cor"] * 2, rd.get("vida_meios", st["vida_meios"]))
            if "salas" in rd and rd["salas"]:
                salas = {tuple(map(int, k.split(","))): v for k, v in rd["salas"].items()}
                layouts = {tuple(map(int, k.split(","))): v for k, v in rd.get("layouts", {}).items()}
                vis = {tuple(p) for p in rd.get("vis", [[0, 0]])}
                salas_limpas = {tuple(p) for p in rd.get("salas_limpas", [[0, 0]])}
                at = tuple(rd.get("at", [0, 0]))
                boss_ok = rd.get("boss_ok", False)
                salas_dados = _restaurar_salas_dados(rd.get("salas_dados", {}))
                sec_r = rd.get("secreta_info")
                if sec_r:
                    secreta_info = {"origem": tuple(sec_r["origem"]), "dir": sec_r["dir"], "pos": tuple(sec_r["pos"]), "aberta": sec_r["aberta"]}
        carregar_sala_atual()
        if rd and "px" in rd and "py" in rd:
            px, py = rd["px"], rd["py"]
        else:
            px, py = (w_s // 2 - 1) * TILE, (h_s // 2 - 1) * TILE
        msg_key = "av_inicio"
        if modo_jogo == "SOBREVIVENCIA" and diario_ativo and andar > save_atual.get("recorde_diario", 0):
            save_atual["recorde_diario"] = andar
        elif modo_jogo == "SOBREVIVENCIA" and seed_ativa and andar > save_atual.get("recorde_seed", 0):
            save_atual["recorde_seed"] = andar
        salvar_estado_run_completo(True)

    def tomar_dano(qtd_meios=1, origem_id="chaos", origem_nome="Chaos"):
        nonlocal invencivel_frames, game_over, causa_morte_id, causa_morte_nome
        if invencivel_frames > 0 or game_over or st["dash_t"] > 0: return
        if st.get("amp_ativo", 0) > 0 and st.get("amp_evento") == 5: return
        st["vida_meios"] = max(0, st["vida_meios"] - qtd_meios)
        st["dano_no_andar"] += 1
        invencivel_frames = 75; audio.tocar("dano")
        if st["contagem"].get("coroa_sabres", 0) > 0: st["sabres_t"] = 120 + 60 * st["contagem"]["coroa_sabres"]
        if st["vida_meios"] <= 0:
            causa_morte_id = origem_id; causa_morte_nome = origem_nome; game_over = True
            salvar_estado_run_completo(False)

    def explodir(x, y, atingido, dano):
        n = st["contagem"].get("polvora_negra", 0)
        if n <= 0: return
        raio_ex = TILE * (1.5 + 0.35 * (n - 1))
        for i in inimigos:
            if i is not atingido and not i.get("aliado") and not (i["id"] == "jester" and i["estado"] == "caixao") and math.hypot((i["x"] + 0.5) * TILE - x, (i["y"] + 0.5) * TILE - y) <= raio_ex:
                i["hp"] -= dano * 0.5
        for b in bosses_ativos:
            if b is not atingido and not b.get("invul") and math.hypot(b["x"] * TILE - x, b["y"] * TILE - y) <= raio_ex + TILE:
                b["hp"] -= dano * 0.5
        explosoes.append({"x": x, "y": y, "r": raio_ex, "t": 10})

    def mult_crescente(tipo):
        """Pólvora Crescente: cada acerto no mesmo tipo, na mesma sala, aumenta o dano."""
        n = st["contagem"].get("polvora_cresc", 0)
        if n <= 0: return 1.0
        acertos = st["foco_tipo"].get(tipo, 0)
        st["foco_tipo"][tipo] = acertos + 1
        return min(2.0 + 0.5 * (n - 1), 1.0 + 0.1 * n * acertos)

    def empurrar(ini, vx, vy):
        mag = math.hypot(vx, vy) or 1.0
        nx, ny = ini["x"] + vx / mag * 0.8, ini["y"] + vy / mag * 0.8
        casa = (int(nx + 0.5), int(ny + 0.5))
        if 0 < casa[0] < w_s - 1 and 0 < casa[1] < h_s - 1 and casa not in paredes and casa not in pedras and casa not in buracos:
            ini["x"], ini["y"] = nx, ny

    def soltar_raio(x, y, atingido, dano):
        explodir(x, y, atingido, dano)
        copias = st["contagem"].get("eletrica", 0)
        if copias <= 0: return
        alvos = [(i, (i["x"] + 0.5) * TILE, (i["y"] + 0.5) * TILE) for i in inimigos
                 if i is not atingido and i["hp"] > 0 and not i.get("aliado") and not (i["id"] == "jester" and i["estado"] == "caixao")]
        alvos += [(b, b["x"] * TILE, b["y"] * TILE)
                  for b in bosses_ativos if b is not atingido and b["hp"] > 0 and not b.get("invul")]
        cadeia = raio_em_cadeia(copias, (x, y), alvos, TILE * 6)
        for alvo, _, _ in cadeia:
            alvo["hp"] -= dano * 0.5
        if cadeia:
            raios.append({"pontos": [(x, y)] + [(cx, cy) for _, cx, cy in cadeia], "t": 14})

    LM = min(W, 800)          # largura do painel central
    MX = (W - LM) // 2        # onde o painel começa
    painel = tela.subsurface(pygame.Rect(MX, 0, LM, H))

    def no_painel(lista):
        return [pygame.event.Event(e.type, dict(e.dict, pos=(e.pos[0] - MX, e.pos[1])))
                if e.type == pygame.MOUSEBUTTONDOWN else e for e in lista]

    while True:
        ticks += 1
        audio.atualizar_bgm()
        T = TEXTOS[idioma]
        tela.fill((12, 10, 16) if (andar >= 6 or rota_especial == "CULPA") else ((10, 18, 36) if rota_especial == "RUSH" else (18, 20, 26)))
        eventos = [pygame.event.Event(e.type, dict(e.dict, pos=para_tela(e.pos)))
                   if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION) else e
                   for e in pygame.event.get()]
        for ev in eventos:
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            elif ev.type == pygame.FINGERDOWN: dedos[ev.finger_id] = (ev.x * W, ev.y * H)
            elif ev.type == pygame.FINGERMOTION: dedos[ev.finger_id] = (ev.x * W, ev.y * H)
            elif ev.type == pygame.FINGERUP:
                dedos.pop(ev.finger_id, None)
                if ev.finger_id == finger_esq: finger_esq = None; joy_esq_pos = None
                if ev.finger_id == finger_dir: finger_dir = None; joy_dir_pos = None
                if not dedos: esp_usou_finger = False

        if estado == "TITULO":
            pygame.draw.rect(painel, (235, 185, 50), (30, H // 5, LM - 60, 4))
            t1 = f_titulo.render("O S  (THE CHEST)", True, (245, 200, 65))
            painel.blit(t1, t1.get_rect(center=(LM // 2, H // 5 + 55)))
            pygame.draw.rect(painel, (235, 185, 50), (30, H // 5 + 105, LM - 60, 4))
            sub = f_txt.render(T["sub_titulo"], True, (200, 205, 215))
            painel.blit(sub, sub.get_rect(center=(LM // 2, H // 5 + 150)))
            btn_jogar = pygame.Rect(LM // 2 - 140, H // 2, 280, 64)
            btn_sair = pygame.Rect(LM // 2 - 140, H // 2 + 85, 280, 56)
            desenhar_botao(painel, btn_jogar, T["iniciar"], f_sub, (40, 115, 70), (90, 210, 130))
            desenhar_botao(painel, btn_sair, T["sair"], f_sub, (110, 40, 40), (200, 90, 90))
            for ev in no_painel(eventos):
                if ev.type == pygame.KEYDOWN and ev.key in [pygame.K_RETURN, pygame.K_SPACE]: estado = "SAVES"
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    if btn_jogar.collidepoint(ev.pos): estado = "SAVES"
                    elif btn_sair.collidepoint(ev.pos): pygame.quit(); sys.exit()

        elif estado == "SAVES":
            saves = carregar_saves()
            hdr = f_sub.render(T["sel_save"], True, (90, 215, 235))
            painel.blit(hdr, hdr.get_rect(center=(LM // 2, 55)))
            slots_r = {}
            for i, s in enumerate(["1", "2", "3"]):
                r = pygame.Rect(35, 130 + i * 95, LM - 70, 76); slots_r[s] = r; inf = saves[s]
                marca_c = " [♛]" if (inf and inf.get("final_culpa")) else (" [⚡]" if (inf and inf.get("final_rush")) else "")
                txt = f"[{s}] --- {T['vazio']} ---" if inf is None else f"[{s}] {inf['personagem']}{marca_c} | Andar: {inf['andar']}/10 | Runs: {inf['runs']}"
                cor_b = (80, 90, 110) if inf is None else ((220, 70, 70) if apagando else (235, 185, 50))
                desenhar_botao(painel, r, txt, f_txt, (35, 42, 56), cor_b)
            btn_del = pygame.Rect(35, 440, (LM - 85) // 2, 56)
            btn_v = pygame.Rect(50 + (LM - 85) // 2, 440, (LM - 85) // 2, 56)
            desenhar_botao(painel, btn_del, T["cancelar"] if apagando else T["apagar"], f_peq, (125, 45, 45), (220, 95, 95))
            desenhar_botao(painel, btn_v, T["voltar"], f_peq)
            for ev in no_painel(eventos):
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    if btn_v.collidepoint(ev.pos): apagando = False; estado = "TITULO"
                    elif btn_del.collidepoint(ev.pos): apagando = not apagando
                    for s, r in slots_r.items():
                        if r.collidepoint(ev.pos):
                            if apagando:
                                if saves[s]: saves[s] = None; salvar_dados(saves)
                                apagando = False
                            else:
                                slot_atual = s
                                if saves[s] is None: estado = "HISTORIA"
                                else:
                                    save_atual = garantir_campos_save(saves[s]); idioma = save_atual.get("idioma", idioma)
                                    audio.sfx_on = save_atual.get("sfx", True); audio.audio_on = save_atual.get("audio", True); estado = "HUB"

        elif estado == "HISTORIA":
            hdr = f_sub.render(T["hist_tit"], True, (245, 200, 65))
            painel.blit(hdr, hdr.get_rect(center=(LM // 2, 55)))
            yh = 120
            for b in T["hist"]:
                for l in quebrar_texto(b, f_txt, LM - 70):
                    painel.blit(f_txt.render(l, True, (225, 230, 240)), (35, yh)); yh += 28
                yh += 14
            btn_c = pygame.Rect(LM // 2 - 140, yh + 20, 280, 60)
            desenhar_botao(painel, btn_c, T["cont"], f_sub, (40, 115, 70), (90, 210, 130))
            for ev in no_painel(eventos):
                if (ev.type == pygame.KEYDOWN and ev.key == pygame.K_RETURN) or (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1):
                    saves = carregar_saves()
                    saves[slot_atual] = garantir_campos_save({"personagem": "Croster", "andar": 1, "runs": 1, "desbloqueados": ["Croster"], "idioma": idioma, "sfx": audio.sfx_on, "audio": audio.audio_on, "run_ativa": False})
                    salvar_dados(saves); save_atual = saves[slot_atual]; estado = "HUB"

        elif estado == "HUB":
            garantir_campos_save(save_atual)
            caixa_esq = pygame.Rect(25, 130, (LM // 2) - 35, 340)
            pygame.draw.rect(painel, (26, 30, 40), caixa_esq, border_radius=12)
            pygame.draw.rect(painel, (235, 185, 50), caixa_esq, 2, border_radius=12)
            t_o = f_titulo.render("O S", True, (245, 200, 65))
            t_c = f_sub.render("(THE CHEST)", True, (245, 200, 65))
            painel.blit(t_o, t_o.get_rect(center=(caixa_esq.centerx, caixa_esq.top + 65)))
            painel.blit(t_c, t_c.get_rect(center=(caixa_esq.centerx, caixa_esq.top + 115)))
            painel.blit(f_peq.render(f"Save {slot_atual} | Runs: {save_atual['runs']}", True, (180, 190, 210)), (caixa_esq.left + 14, caixa_esq.bottom - 90))
            painel.blit(f_peq.render(f"Andar/Floor: {save_atual['andar']}/10", True, (180, 190, 210)), (caixa_esq.left + 14, caixa_esq.bottom - 64))
            painel.blit(f_peq.render(f"Diário/Daily: {save_atual.get('recorde_diario', 0)}", True, (245, 205, 85)), (caixa_esq.left + 14, caixa_esq.bottom - 38))
            bx, bw_hub = (LM // 2) + 10, (LM // 2) - 35
            b_jogar = pygame.Rect(bx, 130, bw_hub, 74)
            b_best = pygame.Rect(bx, 216, bw_hub, 74)
            b_cfg = pygame.Rect(bx, 302, bw_hub, 74)
            b_vsaves = pygame.Rect(bx, 388, bw_hub, 82)
            desenhar_botao(painel, b_jogar, T["jogar"], f_sub, (40, 115, 70), (90, 210, 130))
            desenhar_botao(painel, b_best, T["bestiario"], f_peq, (75, 58, 28), (245, 200, 65))
            desenhar_botao(painel, b_cfg, T["config"], f_peq)
            desenhar_botao(painel, b_vsaves, T["voltar_saves"], f_peq, (95, 45, 45), (190, 95, 95))
            for ev in no_painel(eventos):
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    if b_jogar.collidepoint(ev.pos):
                        if save_atual.get("run_ativa"):
                            idx_pers = next((i for i, p in enumerate(PERSONAGENS) if p["nome"] == save_atual["personagem"]), 0)
                        else:
                            idx_pers = 0
                        estado = "SELECAO"
                    elif b_best.collidepoint(ev.pos): best_aba = "INI"; best_pag = 0; estado = "BESTIARIO"
                    elif b_cfg.collidepoint(ev.pos): estado = "CONFIG"
                    elif b_vsaves.collidepoint(ev.pos): estado = "SAVES"

        elif estado == "BESTIARIO":
            b_ini, b_boss, b_rel, b_ant_b, b_prx_b, b_vol_b, b_fechar_b, max_pg_b = desenhar_tela_bestiario(
                painel, LM, H, best_aba, best_pag, save_atual, banco_artes, sprites_ini, idioma, T, f_sub, f_txt, f_peq
            )
            for ev in no_painel(eventos):
                if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, getattr(pygame, "K_AC_BACK", -1)):
                    estado = "HUB"
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    if b_ini.collidepoint(ev.pos): best_aba = "INI"; best_pag = 0
                    elif b_boss.collidepoint(ev.pos): best_aba = "BOSS"; best_pag = 0
                    elif b_rel.collidepoint(ev.pos): best_aba = "REL"; best_pag = 0
                    elif b_ant_b.collidepoint(ev.pos): best_pag = (best_pag - 1) % (max_pg_b + 1)
                    elif b_prx_b.collidepoint(ev.pos): best_pag = (best_pag + 1) % (max_pg_b + 1)
                    elif b_vol_b.collidepoint(ev.pos) or b_fechar_b.collidepoint(ev.pos): estado = "HUB"

        elif estado == "CONFIG":
            hdr = f_sub.render(T["config"], True, (90, 215, 235))
            painel.blit(hdr, hdr.get_rect(center=(LM // 2, 95)))
            b_lang = pygame.Rect(LM // 2 - 165, 175, 330, 68); b_sfx = pygame.Rect(LM // 2 - 165, 265, 330, 68)
            b_aud = pygame.Rect(LM // 2 - 165, 355, 330, 68); b_back = pygame.Rect(LM // 2 - 165, 455, 330, 68)
            desenhar_botao(painel, b_lang, T["idioma_btn"], f_sub, (45, 75, 115), (100, 175, 240))
            desenhar_botao(painel, b_sfx, T["sfx_on"] if audio.sfx_on else T["sfx_off"], f_sub, (40, 110, 75) if audio.sfx_on else (110, 45, 45))
            desenhar_botao(painel, b_aud, T["aud_on"] if audio.audio_on else T["aud_off"], f_sub, (40, 110, 75) if audio.audio_on else (110, 45, 45))
            desenhar_botao(painel, b_back, T["voltar"], f_sub)
            for ev in no_painel(eventos):
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    if b_lang.collidepoint(ev.pos): idioma = "EN" if idioma == "PT" else "PT"; save_atual["idioma"] = idioma
                    elif b_sfx.collidepoint(ev.pos): audio.sfx_on = not audio.sfx_on; save_atual["sfx"] = audio.sfx_on; audio.tocar("moeda")
                    elif b_aud.collidepoint(ev.pos): audio.audio_on = not audio.audio_on; save_atual["audio"] = audio.audio_on
                    elif b_back.collidepoint(ev.pos): estado = "HUB"
                    saves = carregar_saves(); saves[slot_atual] = save_atual; salvar_dados(saves)

        elif estado == "SELECAO":
            p = PERSONAGENS[idx_pers]
            desbl = p["nome"] in save_atual.get("desbloqueados", ["Croster"])
            run_at = save_atual.get("run_ativa", False)
            eh_pers_run = run_at and (p["nome"] == save_atual.get("personagem"))
            pode_jogar_p = desbl and (not run_at or eh_pers_run)
            tit_p = p["titulo_pt"] if idioma == "PT" else p["titulo_en"]
            ap_p = p["ap_pt"] if idioma == "PT" else p["ap_en"]
            ar_p = p["arma_pt"] if idioma == "PT" else p["arma_en"]
            st_txt = T["desbloqueado"] if desbl else T["bloqueado"]
            painel.blit(f_sub.render(T["sel_pers"], True, (90, 215, 235)), (35, 35))
            painel.blit(f_sub.render(f"{p['nome']} - {tit_p}", True, (245, 200, 65)), (35, 80))
            cor_st = (80, 225, 120) if desbl else (235, 80, 80)
            painel.blit(f_txt.render(f"Status: {st_txt}", True, cor_st), (35, 118))
            yi = 152
            for lap in quebrar_texto(ap_p, f_txt, LM - 300):
                painel.blit(f_txt.render(lap, True, (220, 225, 235)), (35, yi)); yi += 24
            painel.blit(f_txt.render(ar_p, True, (220, 225, 235)), (35, yi + 4))
            painel.blit(f_txt.render(f"Vida/HP: {p['vida']}   Vel/Spd: {p['velocidade']} pixels", True, (245, 210, 70)), (35, yi + 34))
            box = pygame.Rect(LM - 240, 40, 190, 175)
            pygame.draw.rect(painel, (28, 32, 42), box, border_radius=12); pygame.draw.rect(painel, (110, 130, 160), box, 2, border_radius=12)
            off_i = int(math.sin(ticks * 0.12) * 4)
            p_art = banco_artes["pers"].get(p["nome"])
            sp_sel = pygame.transform.scale(p_art["dir"], (128, 128)) if p_art else (sp_pixel_sel if p["nome"] == "Croster" else None)
            if sp_sel:
                if not desbl:
                    sil = sp_sel.copy(); sil.fill((30, 30, 40, 255), special_flags=pygame.BLEND_RGBA_MULT)
                    painel.blit(sil, sil.get_rect(center=(box.centerx, box.centery - 18)))
                    meta_k = f"meta_{p['nome'].lower()}"
                    if meta_k in T:
                        ym_t = box.bottom - 42
                        for lm in quebrar_texto(T[meta_k], f_peq, box.w - 14):
                            mt = f_peq.render(lm, True, (235, 120, 120))
                            painel.blit(mt, mt.get_rect(center=(box.centerx, ym_t))); ym_t += 16
                else:
                    painel.blit(sp_sel, sp_sel.get_rect(center=(box.centerx, box.centery + off_i)))
            else:
                blq = f_sub.render(T["bloqueado"], True, (180, 80, 80)); painel.blit(blq, blq.get_rect(center=box.center))
            by = max(yi + 80, 300)
            b_ant = pygame.Rect(35, by, 100, 52); b_ok = pygame.Rect(145, by, LM - 290, 52); b_prx = pygame.Rect(LM - 135, by, 100, 52)
            b_vol = pygame.Rect(LM // 2 - 85, by + 65, 170, 46)
            b_modo = pygame.Rect(LM // 2 - 155, by + 125, 310, 48)
            txt_btn_ok = T["continuar_run"] if eh_pers_run else (T["confirmar"] if pode_jogar_p else T["bloqueado"])
            desenhar_botao(painel, b_ant, "< ANT", f_peq)
            desenhar_botao(painel, b_ok, txt_btn_ok, f_peq, (40, 115, 70) if pode_jogar_p else (70, 70, 80))
            desenhar_botao(painel, b_prx, "PRÓX >", f_peq)
            desenhar_botao(painel, b_vol, T["voltar"], f_peq)
            desenhar_botao(painel, b_modo, T["modo_hist"] if modo_jogo == "HISTORIA" else T["modo_sobr"], f_peq, (55, 45, 85), (165, 120, 235))
            b_diario = None
            b_seed = None
            if modo_jogo == "SOBREVIVENCIA":
                b_diario = pygame.Rect(LM // 2 - 155, by + 184, 150, 44)
                b_seed = pygame.Rect(LM // 2 + 5, by + 184, 150, 44)
                desenhar_botao(painel, b_diario, T["diario_on"] if diario_ativo else T["diario_off"], f_peq, (115, 82, 22) if diario_ativo else (40, 46, 62), (245, 205, 65) if diario_ativo else (110, 130, 160))
                txt_sd = f"{T['seed_lbl']}: {seed_ativa if seed_ativa else 'OFF'}"
                desenhar_botao(painel, b_seed, txt_sd, f_peq, (35, 78, 95) if seed_ativa else (40, 46, 62), (95, 215, 240) if seed_editando else (110, 130, 160))
                if diario_ativo or seed_ativa:
                    s_ref_sel = seed_ativa if seed_ativa else gerar_seed_diaria()
                    mod_idx = obter_mod_diario(s_ref_sel)
                    m_lbl = f_peq.render(f"[{s_ref_sel}] {T['mod_diario_' + str(mod_idx)]}", True, (245, 215, 95))
                    painel.blit(m_lbl, m_lbl.get_rect(center=(LM // 2, by + 244)))
            if run_at and not eh_pers_run and desbl:
                av_r_t = f_peq.render(T["run_em_curso"], True, (235, 145, 75))
                painel.blit(av_r_t, av_r_t.get_rect(center=(LM // 2, by + (266 if modo_jogo == "SOBREVIVENCIA" else 190))))
            for ev in no_painel(eventos):
                if ev.type == pygame.KEYDOWN and seed_editando and not run_at and modo_jogo == "SOBREVIVENCIA":
                    if ev.key == pygame.K_BACKSPACE: seed_ativa = seed_ativa[:-1]
                    elif ev.key in (pygame.K_RETURN, pygame.K_ESCAPE): seed_editando = False
                    elif len(seed_ativa) < 10 and ev.unicode.isalnum():
                        seed_ativa += ev.unicode.upper(); diario_ativo = False
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    if b_ant.collidepoint(ev.pos): idx_pers = (idx_pers - 1) % len(PERSONAGENS)
                    elif b_prx.collidepoint(ev.pos): idx_pers = (idx_pers + 1) % len(PERSONAGENS)
                    elif b_vol.collidepoint(ev.pos): seed_editando = False; estado = "HUB"
                    elif b_modo.collidepoint(ev.pos) and not run_at:
                        modo_jogo = "SOBREVIVENCIA" if modo_jogo == "HISTORIA" else "HISTORIA"
                        if modo_jogo == "HISTORIA": diario_ativo = False; seed_ativa = ""; seed_editando = False
                    elif b_diario and b_diario.collidepoint(ev.pos) and not run_at:
                        diario_ativo = not diario_ativo
                        if diario_ativo: seed_ativa = ""; seed_editando = False
                    elif b_seed and b_seed.collidepoint(ev.pos) and not run_at:
                        diario_ativo = False
                        if not seed_ativa: seed_ativa = gerar_seed_aleatoria()
                        else: seed_ativa = gerar_seed_aleatoria()
                        seed_editando = True
                    elif b_ok.collidepoint(ev.pos) and pode_jogar_p:
                        seed_editando = False
                        if eh_pers_run and save_atual.get("run_data"):
                            rd = save_atual["run_data"]
                            modo_jogo = rd.get("modo", "HISTORIA")
                            iniciar_andar(rd.get("andar", save_atual["andar"]), resetar_run=True, restaurar_save=True, tipo_esp=rd.get("rota_especial"))
                        else:
                            save_atual["personagem"] = p["nome"]
                            saves = carregar_saves(); saves[slot_atual] = save_atual; salvar_dados(saves)
                            iniciar_andar(save_atual["andar"], resetar_run=True)
                        estado = "JOGO"

        elif estado == "TRANSICAO":
            pygame.draw.rect(painel, (245, 200, 65), (40, H // 2 - 60, LM - 80, 4))
            ta = f_titulo.render(f"ANDAR / FLOOR {andar}", True, (245, 200, 65))
            painel.blit(ta, ta.get_rect(center=(LM // 2, H // 2)))
            pygame.draw.rect(painel, (245, 200, 65), (40, H // 2 + 60, LM - 80, 4))
            mostrar(); time.sleep(1.3); estado = "JOGO"

        elif estado == "JOGO":
            if cutscene_final_tipo:
                cutscene_final_t += 1
                mapa_frames = [0, 0, 1, 2, 2, 3, 4, 4, 5, 6, 6, 7, 7, 7]
                idx_seq = min(len(mapa_frames) - 1, cutscene_final_t // 24)
                b_cont_f = desenhar_cutscene_final(painel, LM, H, cutscene_final_frames, mapa_frames[idx_seq], cutscene_final_tipo, T, f_sub, f_peq)
                for ev in no_painel(eventos):
                    if ev.type == pygame.MOUSEBUTTONDOWN and b_cont_f.collidepoint(ev.pos):
                        save_atual["andar"] = 1; salvar_estado_run_completo(False)
                        cutscene_final_tipo = None; estado = "HUB"
                mostrar(); clock.tick(60); continue

            if cutscene_boss_t > 0 and bosses_ativos:
                cutscene_boss_t -= 1
                desenhar_cutscene_boss(painel, LM, H, bosses_ativos[0], save_atual["personagem"], banco_artes, sp_costas, idioma, f_titulo, f_sub)
                for ev in eventos:
                    if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN, pygame.KEYDOWN): cutscene_boss_t = 0
                mostrar(); clock.tick(60); continue

            if not pausado and not game_over and not eid_aberto and rota_especial is None and modo_jogo == "HISTORIA":
                if 1 <= andar <= 5: st["tempo_1_5"] += 1.0 / 60.0
                elif 6 <= andar <= 10: st["tempo_6_10"] += 1.0 / 60.0

            for b_morto in [b for b in bosses_ativos if b["hp"] <= 0]:
                registrar_bestiario_boss(save_atual, slot_atual, b_morto["id"])
            bosses_ativos = [b for b in bosses_ativos if b["hp"] > 0]
            if not bosses_ativos and salas[at] == "RUSH_ARENA" and fila_rush:
                trio = fila_rush[:3]; fila_rush = fila_rush[3:]
                pos_r = [(w_s * 0.25, 4.5), (w_s * 0.50, 4.5), (w_s * 0.75, 4.5)]
                bosses_ativos = [criar_instancia_boss(b, 10, 2.2, pos_r[idx][0], pos_r[idx][1]) for idx, b in enumerate(trio)]
            elif not bosses_ativos and salas[at] == "CULPA_BOSS" and fila_culpa:
                bosses_ativos = [fila_culpa.pop(0)]

            salas_visiveis_tot = len([k for k, v in salas.items() if v != "SECRETA"])
            pct = min(100, int((len([v for v in vis if salas.get(v) != "SECRETA"]) / max(1, salas_visiveis_tot)) * 100))
            boss_lib = pct >= 60 or rota_especial in ("RUSH", "CULPA")
            vivos_nao_caixao = [i for i in inimigos if not i.get("aliado") and not (i["id"] == "jester" and i["estado"] == "caixao")]
            if not vivos_nao_caixao and inimigos:
                for j in inimigos:
                    if not j.get("aliado"): j["estado"] = "dancando"; j["atk_anim"] = 20

            inimigos_hostis = [i for i in inimigos if not i.get("aliado")]
            boss_vivo = len(bosses_ativos) > 0
            sala_trancada = len(inimigos_hostis) > 0 or boss_vivo
            if not sala_trancada and at not in salas_limpas:
                salas_limpas.add(at); msg_key = "av_limpa"; audio.tocar("porta")
                if salas[at] == "NORMAL":
                    sd_l = salas_dados[at]
                    mod_d_at = obter_mod_diario(seed_ativa or gerar_seed_diaria()) if (modo_jogo == "SOBREVIVENCIA" and (diario_ativo or seed_ativa)) else -1
                    ch_o = 0.65 if (st["colar"] and st["colar"]["id"] == "dente_tubarao") else 0.40
                    if mod_d_at == 1: ch_o = min(0.85, ch_o + 0.35)
                    ch_c = 0.48 if (st["vida_meios"] <= st["max_cor"] or mod_d_at == 3) else 0.40
                    if random.random() < ch_o:
                        sd_l["loot"].append({"tipo": "moeda", "x": w_s // 2 + 0.5, "y": h_s // 2 + 0.5, "val": 3 if random.random() < 0.25 else 1, "preco": 0})
                    if random.random() < ch_c:
                        off_hx = 0.8 if sd_l["loot"] else 0.0
                        sd_l["loot"].append({"tipo": "coracao", "x": w_s // 2 + 0.5 + off_hx, "y": h_s // 2 + 0.5, "val": 2 if random.random() < 0.42 else 1, "preco": 0})
                    if st["colar"] and st["colar"]["id"] == "amuleto_mares":
                        st["salas_mare"] = st.get("salas_mare", 0) + 1
                        if st["salas_mare"] >= 3:
                            st["salas_mare"] = 0
                            if st["vida_meios"] < st["max_cor"] * 2:
                                st["vida_meios"] = min(st["max_cor"] * 2, st["vida_meios"] + 1)
                                st["msg_temp"] = T["mare_cura"]; st["msg_temp_t"] = 110
                    salvar_estado_run_completo(True)

#apenas um easter egg para aquelas pessoas que vivem fuçando o código de qualquer jogo ou para as pessoas que perguntam pra uma inteligência artificial se foi feito por uma IA

                elif salas[at] == "BOSS":
                    st["ouro"] += 5; audio.tocar("moeda")
                    if not (modo_jogo == "HISTORIA" and andar >= 10):  # no último andar vem o baú final
                        salas_dados[at]["loot"].append({"tipo": "item", "x": w_s // 2 + 0.5, "y": h_s // 2 - 1.3, "dado": sortear_item_v4(st["contagem"], False), "preco": 0})
                        if rota_especial is None:
                            st["msg_temp"] = T["av_alcapao"]; st["msg_temp_t"] = 180
                    if andar >= 6 and st["dano_no_andar"] == 0:
                        desbloquear_personagem_save("Vanne", save_atual, slot_atual, st, T)
                    if modo_jogo == "HISTORIA" and andar >= 10:
                        bau_final_ativo = True; bau_final_y = 1.0
                        ja_zerou = save_atual.get("final_normal", False)
                        save_atual["final_normal"] = True
                        v_pers = save_atual.setdefault("zerados_pers", [])
                        if save_atual["personagem"] not in v_pers: v_pers.append(save_atual["personagem"])
                        if ja_zerou and (st["tempo_1_5"] + st["tempo_6_10"]) < 1500.0:
                            porta_rush_aberta = True
                        if len(v_pers) >= 5 and save_atual["personagem"] == "Croster":
                            porta_culpa_aberta = True
                        salvar_estado_run_completo(False)
                    else:
                        salvar_estado_run_completo(True)
                elif salas[at] == "RUSH_ARENA":
                    save_atual["final_rush"] = True; salvar_estado_run_completo(False)
                    cutscene_final_tipo = "RUSH"; cutscene_final_t = 0
                    cutscene_final_frames = banco_artes["rush_cuts"].get(save_atual["personagem"], [])
                elif salas[at] == "CULPA_BOSS":
                    save_atual["final_culpa"] = True; salvar_estado_run_completo(False)
                    cutscene_final_tipo = "CULPA"; cutscene_final_t = 0
                    cutscene_final_frames = banco_artes["culpa_cuts"]
            if salas[at] in ("BOSS", "RUSH_ARENA", "CULPA_BOSS") and not sala_trancada: boss_ok = True
            if st["max_cor"] >= 7: desbloquear_personagem_save("Barnaby", save_atual, slot_atual, st, T)

            desenhar_hud_coracoes(tela, 20, 16, st["vida_meios"], st["max_cor"], banco_artes["drops"])
            lim_and = "RUSH" if rota_especial == "RUSH" else ("CULPA" if rota_especial == "CULPA" else ("10" if modo_jogo == "HISTORIA" else "INF"))
            tela.blit(f_peq.render(f"Save {slot_atual} | {andar}/{lim_and} | {pct}% | Ouro: {st['ouro']}", True, (245, 200, 65)), (20, 48))
            btn_eid = pygame.Rect(W - 195, 16, 52, 44); btn_pausa = pygame.Rect(W - 135, 16, 115, 44)
            desenhar_botao(tela, btn_eid, "EID", f_peq, (50, 65, 90), (130, 195, 240))
            desenhar_botao(tela, btn_pausa, T["pausa"], f_peq, (75, 55, 40), (235, 185, 50))

            xs, ys = [p[0] for p in salas], [p[1] for p in salas]; mc = 18
            mm_ox = max(10, (W - 13 * TILE) // 4 - ((max(xs) - min(xs) + 1) * mc) // 2)
            for ym in range(min(ys), max(ys) + 1):
                for xm in range(min(xs), max(xs) + 1):
                    pm = (xm, ym)
                    if pm not in salas: continue
                    if salas[pm] == "SECRETA" and pm not in vis: continue
                    rc = pygame.Rect(mm_ox + (xm - min(xs)) * mc, 84 + (ym - min(ys)) * mc, mc - 3, mc - 3)
                    if pm == at: pygame.draw.rect(tela, (70, 220, 110), rc, border_radius=4)
                    elif pm in vis:
                        tp = salas[pm]
                        c_mm = (235, 195, 55) if tp == "ITEM" else ((220, 65, 65) if tp in ("BOSS", "RUSH_ARENA", "CULPA_BOSS") else ((90, 200, 240) if tp == "LOJA" else ((185, 95, 245) if tp == "SECRETA" else (110, 125, 150))))
                        pygame.draw.rect(tela, c_mm, rc, border_radius=4)
                    elif any((xm + dx, ym + dy) in vis for dx, dy in [(0,1),(0,-1),(1,0),(-1,0)]):
                        pygame.draw.rect(tela, (65, 45, 45) if (salas[pm] == "BOSS" and not boss_lib) else (55, 62, 75), rc, border_radius=4)

            view_w = min(W - 36, 13 * TILE)
            view_h = 11 * TILE
            shk_x = random.randint(-5, 5) if st["shake_t"] > 0 else 0
            shk_y = random.randint(-5, 5) if st["shake_t"] > 0 else 0
            vx_box, vy_box = (W - view_w) // 2 + shk_x, H - view_h - 8 + shk_y
            sw, sh = w_s * TILE, h_s * TILE
            cam_x = max(0, min(sw - view_w, (px + TILE) - view_w // 2))
            cam_y = max(0, min(sh - view_h, (py + TILE) - view_h // 2))
            if sem_parede_topo:
                cam_x, cam_y = (sw - view_w) // 2, -int(TILE * 2.4)
            ox, oy = vx_box - cam_x, vy_box - cam_y
            tat = salas[at]
            dark_abismo = andar >= 6 or rota_especial == "CULPA"
            cp = (65, 215, 255) if rota_especial == "RUSH" else ((135, 45, 185) if rota_especial == "CULPA" else ((195, 55, 55) if tat == "BOSS" else ((225, 180, 45) if tat == "ITEM" else ((90, 200, 240) if tat == "LOJA" else ((175, 85, 235) if tat == "SECRETA" else ((85, 65, 115) if dark_abismo else (130, 140, 160)))))))
            desenhar_hud_colar_v4(tela, vx_box, vy_box, view_w, st["colar"], idioma, T, f_peq, banco_artes)

            clip_ant = tela.get_clip()
            tela.set_clip(pygame.Rect(vx_box, vy_box, view_w, view_h))
            if sem_parede_topo:
                pygame.draw.rect(tela, (6, 10, 24), (vx_box, vy_box, view_w, view_h))  # mar em volta
                for k_m in range(14):
                    x_m = vx_box + (k_m * 97 + ticks // 3) % view_w
                    y_m = vy_box + (k_m * 53) % view_h
                    pygame.draw.line(tela, (20, 40, 70), (x_m, y_m), (x_m + TILE // 2, y_m), 2)
                pygame.draw.rect(tela, (20, 14, 30), (ox + TILE - 4, oy + TILE - 4, sw - 2 * TILE + 8, sh - 2 * TILE + 14))
            for yt in range(h_s):
                for xt in range(w_s):
                    rt = pygame.Rect(ox + xt * TILE, oy + yt * TILE, TILE, TILE)
                    if (xt, yt) in portas: pygame.draw.rect(tela, (190, 45, 45) if sala_trancada else (65, 195, 225), rt)
                    elif (xt, yt) in paredes and sem_parede_topo: continue
                    elif (xt, yt) in paredes: pygame.draw.rect(tela, cp, rt); pygame.draw.rect(tela, (20, 16, 28) if dark_abismo else (30, 32, 40), rt, 1)
                    elif (xt, yt) in buracos: pygame.draw.rect(tela, (6, 5, 10) if dark_abismo else (10, 11, 15), rt); pygame.draw.rect(tela, (25, 28, 35), rt, 1)
                    else:
                        cor_chao = (16, 28, 54) if rota_especial == "RUSH" else ((12, 10, 18) if rota_especial == "CULPA" else ((22, 18, 30) if dark_abismo else (32, 36, 46)))
                        pygame.draw.rect(tela, cor_chao, rt)
                        pygame.draw.rect(tela, (32, 26, 42) if dark_abismo else (42, 47, 58), rt, 1)
                        if (xt, yt) in pedras:
                            sp_ped = banco_artes["objs"].get("pedra")
                            if sp_ped: tela.blit(sp_ped, rt)
                            else: pygame.draw.rect(tela, (80, 75, 100), rt.inflate(-4, -4), border_radius=6)

            for b_kr in bosses_ativos:
                if b_kr["id"] == "kraken_full" and b_kr.get("varrida_t", 0) > 0:
                    ov_v = pygame.Surface((sw, sh), pygame.SRCALPHA)
                    faixa_seg = int(4.2 * TILE)
                    if b_kr["zona_segura"] == "ESQ":
                        pygame.draw.rect(ov_v, (235, 35, 35, 95), (faixa_seg, 0, sw - faixa_seg, sh))
                    else:
                        pygame.draw.rect(ov_v, (235, 35, 35, 95), (0, 0, sw - faixa_seg, sh))
                    if sem_parede_topo: tela.blit(ov_v, (ox + TILE, oy + TILE), pygame.Rect(TILE, TILE, sw - 2 * TILE, sh - 2 * TILE))
                    else: tela.blit(ov_v, (ox, oy))
                elif b_kr["id"] == "medusa" and b_kr.get("estado") == "olhar":
                    ov_m = pygame.Surface((sw, sh), pygame.SRCALPHA)
                    ym_cut = int(b_kr["y"] * TILE)
                    pygame.draw.rect(ov_m, (45, 235, 95, 105), (0, ym_cut, sw, sh - ym_cut))
                    tela.blit(ov_m, (ox, oy))

            if porta_rush_aberta:
                pygame.draw.rect(tela, (65, 225, 255), (ox, oy + (h_s // 2 - 1) * TILE, TILE, TILE * 3))
            if porta_culpa_aberta:
                pygame.draw.rect(tela, (155, 55, 235), (ox + (w_s - 1) * TILE, oy + (h_s // 2 - 1) * TILE, TILE, TILE * 3))

            sd_at = salas_dados[at]
            if tat == "RUSH_INICIO":
                sp_baus = banco_artes["objs"].get("bau")
                for bm in sd_at["baus_multi"]:
                    rb = pygame.Rect(ox + (bm["x"] - 0.5) * TILE - 4, oy + (bm["y"] - 0.5) * TILE - 4, TILE + 8, TILE + 8)
                    if sp_baus and len(sp_baus) >= 2: tela.blit(sp_baus[1 if bm["aberto"] else 0], rb)
                    else: pygame.draw.rect(tela, (125, 85, 42) if bm["aberto"] else (65, 225, 255), rb, border_radius=5)
            elif tat == "ITEM" or (tat == "SECRETA" and sd_at.get("sub_secreta") == "ITEM_EXTRA"):
                rb = pygame.Rect(ox + (w_s // 2) * TILE - 4, oy + (h_s // 2) * TILE - 4, TILE + 8, TILE + 8)
                sp_baus = banco_artes["objs"].get("bau")
                if sp_baus and len(sp_baus) >= 2: tela.blit(sp_baus[1 if sd_at["bau_aberto"] else 0], rb)
                else: pygame.draw.rect(tela, (125, 85, 42) if sd_at["bau_aberto"] else (240, 195, 45), rb, border_radius=5)
            elif tat == "LOJA" or (tat == "SECRETA" and sd_at.get("sub_secreta") == "LOJA_SECRETA"):
                mx_l, my_l = int(ox + (w_s // 2 + 0.5) * TILE), int(oy + (h_s // 2 - 1.2) * TILE)
                sp_vd = banco_artes["objs"].get("vendedor")
                if sp_vd:
                    img_v = sp_vd[0 if (andar - 1) % 10 < 5 else 1]
                    tela.blit(img_v, img_v.get_rect(center=(mx_l, my_l)))
                else:
                    pygame.draw.circle(tela, (145, 85, 200), (mx_l, my_l), int(TILE * 0.55))
                    pygame.draw.circle(tela, (245, 240, 230), (mx_l, my_l - 4), int(TILE * 0.32))
                rf = sd_at.get("refil")
                if rf:
                    rx_f, ry_f = int(ox + rf["x"] * TILE), int(oy + rf["y"] * TILE)
                    sp_rf = banco_artes["objs"].get("refil")
                    if sp_rf and len(sp_rf) >= 2:
                        img_rf = sp_rf[1] if rf["quebrada"] else sp_rf[0]
                        tela.blit(img_rf, img_rf.get_rect(center=(rx_f, ry_f)))
                    else:
                        pygame.draw.rect(tela, (70, 75, 85) if rf["quebrada"] else (95, 195, 115), (rx_f - 14, ry_f - 18, 28, 36), border_radius=5)
                    if not rf["quebrada"]:
                        pr_rf = f_peq.render(f"{rf['preco']}G", True, (245, 210, 70))
                        tela.blit(pr_rf, pr_rf.get_rect(center=(rx_f, ry_f + 24)))
                    if rf.get("exp_t", 0) > 0:
                        rf["exp_t"] -= 1
                        pygame.draw.circle(tela, (255, 145, 45), (rx_f, ry_f), int(TILE * 1.3 * (rf["exp_t"] / 22.0)))
                        pygame.draw.circle(tela, (245, 230, 120), (rx_f, ry_f), int(TILE * 0.7 * (rf["exp_t"] / 22.0)))

            if bau_final_ativo:
                alvo_by = h_s // 2 + 0.5
                if bau_final_y < alvo_by: bau_final_y = min(alvo_by, bau_final_y + 0.04)
                bx_f, by_f = int(ox + (w_s // 2 + 0.5) * TILE), int(oy + bau_final_y * TILE)
                luz = pygame.Surface((TILE * 3, int(TILE * 5)), pygame.SRCALPHA)
                pygame.draw.polygon(luz, (255, 225, 95, 75), [(TILE, 0), (TILE * 2, 0), (TILE * 3, TILE * 5), (0, TILE * 5)])
                tela.blit(luz, (bx_f - int(TILE * 1.5), by_f - int(TILE * 4.5)))
                sp_baus = banco_artes["objs"].get("bau")
                if sp_baus: tela.blit(sp_baus[0], sp_baus[0].get_rect(center=(bx_f, by_f)))
                else: pygame.draw.rect(tela, (245, 205, 55), (bx_f - 18, by_f - 18, 36, 36), border_radius=6)

            tem_alcapao = (salas[at] == "BOSS" and boss_ok and not sala_trancada and rota_especial is None
                           and (modo_jogo == "SOBREVIVENCIA" or andar < 10))
            if tem_alcapao:
                ax, ay = int(ox + (w_s // 2 + 0.5) * TILE), int(oy + (h_s // 2 + 0.5) * TILE)
                sp_alc = banco_artes["objs"].get("alcapao")
                if sp_alc:
                    # abre quando o jogador chega perto; a moldura fica no mesmo lugar
                    fechado, aberto = sp_alc
                    r_fec = fechado.get_rect(center=(ax, ay))
                    if math.hypot((px + TILE) / TILE - (w_s // 2 + 0.5), (py + TILE) / TILE - (h_s // 2 + 0.5)) < 1.5:
                        tela.blit(aberto, aberto.get_rect(bottomleft=r_fec.bottomleft))
                    else: tela.blit(fechado, r_fec)
                else:  # desenho provisório até a imagem alcapao.png existir
                    lado_a = int(TILE * 1.6)
                    r_alc = pygame.Rect(ax - lado_a // 2, ay - lado_a // 2, lado_a, lado_a)
                    pygame.draw.rect(tela, (105, 70, 40), r_alc, border_radius=6)
                    pygame.draw.rect(tela, (20, 14, 10), r_alc.inflate(-12, -12))
                    for k_a in range(1, 4):
                        y_a = r_alc.top + 6 + k_a * (lado_a - 12) // 4
                        pygame.draw.line(tela, (105, 70, 40), (r_alc.left + 8, y_a), (r_alc.right - 9, y_a), 4)
                    pygame.draw.rect(tela, (235, 185, 50), r_alc, 3, border_radius=6)

            for lt in sd_at["loot"]:
                lt["x"], lt["y"] = expulsar_de_buraco(lt["x"], lt["y"], w_s, h_s, paredes, pedras, buracos)
                lx, ly = int(ox + lt["x"] * TILE), int(oy + lt["y"] * TILE)
                if lt["tipo"] == "moeda":
                    sp_m = banco_artes["drops"].get("moeda")
                    if sp_m: tela.blit(sp_m, sp_m.get_rect(center=(lx, ly)))
                    else: pygame.draw.circle(tela, (245, 200, 55), (lx, ly), 7)
                elif lt["tipo"] == "coracao":
                    sp_h = banco_artes["drops"].get("coracao" if lt["val"] >= 2 else "meio_cor")
                    if sp_h: tela.blit(sp_h, sp_h.get_rect(center=(lx, ly)))
                    else: pygame.draw.circle(tela, (225, 45, 55), (lx, ly), 8 if lt["val"] >= 2 else 5)
                elif lt["tipo"] == "item":
                    pygame.draw.rect(tela, (100, 105, 115), (lx - 9, ly + 7, 18, 5))
                    sp_it = banco_artes["itens"].get(lt["dado"]["id"])
                    if sp_it: tela.blit(sp_it, sp_it.get_rect(center=(lx, ly - 3)))
                    else: pygame.draw.circle(tela, lt["dado"]["cor"], (lx, ly - 2), 9)
                elif lt["tipo"] == "colar":
                    sp_cl = banco_artes["colares"].get(lt["dado"]["id"])
                    if sp_cl: tela.blit(sp_cl, sp_cl.get_rect(center=(lx, ly)))
                    else: pygame.draw.polygon(tela, lt["dado"]["cor"], [(lx, ly - 9), (lx + 8, ly), (lx, ly + 9), (lx - 8, ly)])
                elif lt["tipo"] == "mirella_npc":
                    pm_art = banco_artes["pers"].get("Mirella")
                    if pm_art: tela.blit(pm_art["dir"], pm_art["dir"].get_rect(center=(lx, ly)))
                    else: pygame.draw.circle(tela, (90, 215, 235), (lx, ly), 16)
                if lt.get("preco", 0) > 0:
                    pr_s = f_peq.render(f"{lt['preco']}G", True, (245, 210, 70))
                    tela.blit(pr_s, pr_s.get_rect(center=(lx, ly + 18)))

            for g in gosmas[:]:
                g["tempo"] -= 1
                if g["tempo"] <= 0: gosmas.remove(g); continue
                cor_g = (235, 225, 55) if g.get("aliada") else (90, 195, 75)
                pygame.draw.circle(tela, cor_g, (int(ox + g["x"] * TILE), int(oy + g["y"] * TILE)), TILE // 2)

            for c in cocos_alvos[:]:
                c["tempo"] -= 1
                cx_t, cy_t = int(ox + c["x"] * TILE), int(oy + c["y"] * TILE)
                pygame.draw.line(tela, (235, 65, 65), (cx_t - 10, cy_t - 10), (cx_t + 10, cy_t + 10), 3)
                pygame.draw.line(tela, (235, 65, 65), (cx_t + 10, cy_t - 10), (cx_t - 10, cy_t + 10), 3)
                if c["tempo"] <= 0:
                    audio.tocar("explosao")
                    if math.hypot((px + TILE) - c["x"] * TILE, (py + TILE) - c["y"] * TILE) < TILE * 1.4:
                        tomar_dano(c.get("dano", 1), c.get("oid", "davy"), c.get("bn", "Macaco Davy"))
                    cocos_alvos.remove(c)
            tela.set_clip(clip_ant)

            pcy = H - 140
            lateral = max(105, (W - view_w) // 4)
            j_esq_c = (lateral, pcy); j_dir_c = (W - lateral, pcy); j_raio = 82
            p_gx, p_gy = (px + TILE) / TILE, (py + TILE) / TILE
            alvo_perto = None
            if bau_final_ativo and bau_final_y >= h_s // 2 and math.hypot(p_gx - (w_s // 2 + 0.5), p_gy - (h_s // 2 + 0.5)) < 2.0:
                alvo_perto = {"tipo": "bau_final", "preco": 0}
            elif tat == "RUSH_INICIO":
                for bm in sd_at["baus_multi"]:
                    if not bm["aberto"] and math.hypot(p_gx - bm["x"], p_gy - bm["y"]) < 1.8:
                        alvo_perto = {"tipo": "bau_rush", "x": bm["x"], "y": bm["y"], "ref": bm, "preco": 0}; break
            elif (tat == "ITEM" or (tat == "SECRETA" and sd_at.get("sub_secreta") == "ITEM_EXTRA")) and not sd_at["bau_aberto"] and math.hypot(p_gx - (w_s // 2 + 0.5), p_gy - (h_s // 2 + 0.5)) < 1.8:
                alvo_perto = {"tipo": "bau", "x": w_s // 2 + 0.5, "y": h_s // 2 + 0.5, "preco": 0}
            if not alvo_perto:
                rf = sd_at.get("refil")
                if rf and not rf["quebrada"] and math.hypot(p_gx - rf["x"], p_gy - rf["y"]) < 1.7:
                    alvo_perto = {"tipo": "refil", "preco": rf["preco"]}
            if not alvo_perto:
                d_min = 1.6
                for lt in sd_at["loot"]:
                    dl = math.hypot(p_gx - lt["x"], p_gy - lt["y"])
                    if dl < d_min: d_min, alvo_perto = dl, lt
            if not alvo_perto and tem_alcapao and math.hypot(p_gx - (w_s // 2 + 0.5), p_gy - (h_s // 2 + 0.5)) < 1.5:
                alvo_perto = {"tipo": "alcapao", "preco": 0}

            ix_id = 0 if idioma == "PT" else 1
            ix_id = 0 if idioma == "PT" else 1
            msg_st, cor_mst = "", (245, 225, 165)
            if alvo_perto and alvo_perto["tipo"] in ("item", "colar"):
                dd = alvo_perto["dado"]; msg_st = dd["enigma"][ix_id]; cor_mst = (245, 225, 165)
                if alvo_perto["tipo"] == "item" and st["contagem"].get("visionario", 0) > 0:
                    msg_st = f"[{T['rar_' + dd['rar']]}] {msg_st}"; cor_mst = RARIDADES[dd["rar"]]["cor"]
            elif st["msg_temp_t"] > 0: msg_st, cor_mst = st["msg_temp"], (245, 200, 65)
            aliados_vivos = [i for i in inimigos if i.get("aliado")]
            esp_bloq_kael = (st["tem_grimorio"] and len(aliados_vivos) > 0)
            btn_esp = pygame.Rect(j_dir_c[0] - 74, 270, 148, 42)
            esp_ok = st["carga_esp"] >= 100 and not esp_bloq_kael
            pygame.draw.rect(tela, (40, 125, 70) if esp_ok else (38, 42, 52), btn_esp, border_radius=8)
            pct_c = min(1.0, st["carga_esp"] / 100.0)
            if not esp_ok and pct_c > 0:
                pygame.draw.rect(tela, (125, 70, 185) if esp_bloq_kael else (215, 165, 45), (btn_esp.x + 2, btn_esp.y + 2, int((btn_esp.w - 4) * pct_c), btn_esp.h - 4), border_radius=6)
            pygame.draw.rect(tela, (95, 225, 135) if esp_ok else (110, 130, 160), btn_esp, 2, border_radius=8)
            es_l = f_txt.render(T["especial"], True, (255, 255, 255)); tela.blit(es_l, es_l.get_rect(center=btn_esp.center))

            btn_e = pygame.Rect(j_dir_c[0] - 72, 325, 144, 48)
            if alvo_perto:
                pr_l = alvo_perto.get("preco", 0)
                if alvo_perto["tipo"] == "refil": txt_e = f"{T['reroll']} ({pr_l}G)"
                elif alvo_perto["tipo"] == "alcapao": txt_e = T["descer"]
                else: txt_e = f"{T['comprar']} ({pr_l}G)" if pr_l > 0 else T["interagir"]
                desenhar_botao(tela, btn_e, txt_e, f_peq, (40, 115, 70), (235, 185, 50))

            def _calcular_angulo_especial():
                if joy_dir_pos:
                    return math.atan2(joy_dir_pos[1] - j_dir_c[1], joy_dir_pos[0] - j_dir_c[0])
                if math.hypot(vx_p, vy_p) > 0.35:
                    return math.atan2(vy_p, vx_p)
                return math.pi if lado == "esq" else (-math.pi / 2 if lado == "costas" else 0.0)

            def ativar_especial_personagem(ang_forcado=None):
                nonlocal secreta_info
                pers_n = save_atual["personagem"]
                ang_e = ang_forcado if ang_forcado is not None else _calcular_angulo_especial()
                mult_e = 4.5 if (st["colar"] and st["colar"]["id"] == "polvora_conc") else 3.0
                if secreta_info and secreta_info["origem"] == at and not secreta_info["aberta"]:
                    secreta_info["aberta"] = True
                    st["msg_temp"] = T["av_secreta"]; st["msg_temp_t"] = 160; audio.tocar("porta")
                    carregar_sala_atual()
                if st["tem_grimorio"]:
                    if st["mortos_recentes"] and len([x for x in inimigos if x.get("aliado")]) == 0:
                        for m in st["mortos_recentes"][-3:]:
                            inimigos.append({"id": m["id"], "nome": m["nome"], "x": p_gx, "y": p_gy, "hp": m["max_hp"] * 1.5, "max_hp": m["max_hp"] * 1.5, "vel": m["vel"], "voa": m["voa"], "timer": 15, "estado": "normal", "dir_x": 1.0, "dir_y": 0.0, "inflado": 0, "invisivel": 0, "veneno": 0, "aliado": True, "atk_anim": 0, "andando": False, "gosma_dist": 0.0, "invocado_kraken": False})
                        st["carga_esp"] = 0.0; audio.tocar("porta")
                    return
                if pers_n == "Croster":
                    raio_e = TILE * (1.25 if mult_e > 3.0 else 1.0)
                    tiros_player.append({"x": px + TILE, "y": py + TILE, "vx": math.cos(ang_e) * 9.5, "vy": math.sin(ang_e) * 9.5, "dano": st["dano"] * mult_e, "raio": raio_e, "perfura": True, "esp": True, "quica": 0, "hits": set(), "idade": 0})
                elif pers_n == "Vanne":
                    st["dash_t"] = 16; st["dash_tipo"] = "vanne"; st["dash_vx"] = math.cos(ang_e) * 14.0; st["dash_vy"] = math.sin(ang_e) * 14.0
                    for ini in inimigos:
                        if not ini.get("aliado") and math.hypot((ini["x"] + 0.5) - p_gx, (ini["y"] + 0.5) - p_gy) < 3.2: ini["hp"] -= st["dano"] * mult_e
                    for b_a in bosses_ativos:
                        if not b_a.get("invul") and math.hypot(b_a["x"] - p_gx, b_a["y"] - p_gy) < 3.5: b_a["hp"] -= st["dano"] * mult_e
                elif pers_n == "Mirella":
                    novas_vis = set()
                    for vx_s, vy_s in vis:
                        for dx_v, dy_v in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
                            cand_v = (vx_s + dx_v, vy_s + dy_v)
                            if cand_v in salas and salas[cand_v] != "SECRETA":
                                novas_vis.add(cand_v)
                    vis.update(novas_vis)
                    for k in range(12):
                        a = k * (math.pi / 6)
                        tiros_player.append({"x": px + TILE, "y": py + TILE, "vx": math.cos(a) * 8.5, "vy": math.sin(a) * 8.5, "dano": st["dano"] * (mult_e * 0.7), "raio": 10, "perfura": True, "esp": True, "quica": 0, "hits": set(), "idade": 0})
                elif pers_n == "Barnaby":
                    st["dash_t"] = 65; st["dash_tipo"] = "barnaby"; st["dash_vx"] = math.cos(ang_e) * 11.5; st["dash_vy"] = math.sin(ang_e) * 11.5
                st["carga_esp"] = 0.0; audio.tocar("explosao"); salvar_estado_run_completo(True)

            def disparar_interacao():
                nonlocal cutscene_final_tipo, cutscene_final_t, cutscene_final_frames, quer_descer
                if not alvo_perto: return
                if alvo_perto["tipo"] == "bau_final":
                    cutscene_final_tipo = "NORMAL"; cutscene_final_t = 0
                    cutscene_final_frames = banco_artes["cuts"].get(save_atual["personagem"], [])
                    audio.tocar("porta"); return
                if alvo_perto["tipo"] == "alcapao":
                    quer_descer = True; return
                executar_interacao_v4(alvo_perto, sd_at, p_gx, p_gy, st, audio, T, save_atual, slot_atual)
                salvar_estado_run_completo(True)

            if st["seg_esp"]:
                st["esp_mira_ang"] = _calcular_angulo_especial()
            for ev in eventos:
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_e: disparar_interacao()
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_q and esp_ok:
                    ativar_especial_personagem(_calcular_angulo_especial())
                elif ev.type == pygame.FINGERDOWN:
                    fx_e, fy_e = ev.x * W, ev.y * H
                    if btn_e.collidepoint(fx_e, fy_e): disparar_interacao()
                    elif btn_esp.collidepoint(fx_e, fy_e) and esp_ok and not st["seg_esp"]:
                        esp_usou_finger = True
                        esp_finger = ev.finger_id
                        esp_press_t = ticks
                        st["seg_esp"] = True
                        st["esp_mira_ang"] = _calcular_angulo_especial()
                elif ev.type == pygame.FINGERUP and esp_finger is not None and ev.finger_id == esp_finger:
                    esp_finger = None
                    if st["seg_esp"]:
                        st["seg_esp"] = False
                        if esp_ok:
                            ativar_especial_personagem(st["esp_mira_ang"])
                # No celular cada toque também gera um clique "falso" (ev.touch); ignorar para não agir 2 vezes
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and not esp_usou_finger and not getattr(ev, "touch", False):
                    if btn_e.collidepoint(ev.pos): disparar_interacao()
                    elif btn_esp.collidepoint(ev.pos) and esp_ok and not st["seg_esp"]:
                        esp_press_t = ticks
                        st["seg_esp"] = True
                        st["esp_mira_ang"] = _calcular_angulo_especial()
                elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and st["seg_esp"] and esp_finger is None:
                    st["seg_esp"] = False
                    if esp_ok:
                        ativar_especial_personagem(st["esp_mira_ang"])

            if not pausado and not game_over and not eid_aberto:
                if invencivel_frames > 0: invencivel_frames -= 1
                if lento_frames > 0: lento_frames -= 1
                if tiro_cd > 0: tiro_cd -= 1
                if st["msg_temp_t"] > 0: st["msg_temp_t"] -= 1
                if st["petrificado"] > 0: st["petrificado"] -= 1
                if st["tinta_t"] > 0: st["tinta_t"] -= 1
                if st["shake_t"] > 0: st["shake_t"] -= 1
                if st.get("slash_t", 0) > 0: st["slash_t"] -= 1

                if st["contagem"].get("ampulheta", 0) > 0:
                    if st["amp_ativo"] > 0:
                        st["amp_ativo"] -= 1
                        if st["amp_ativo"] == 0: st["amp_evento"] = 0
                    elif sala_trancada:
                        st["amp_cd"] -= 1
                        if st["amp_cd"] <= 0:
                            st["amp_cd"] = max(900, 2100 - 300 * st["contagem"]["ampulheta"])
                            st["amp_ativo"] = 600
                            st["amp_evento"] = random.randint(1, 5)
                            st["msg_temp"] = T[f"caos_{st['amp_evento']}"]
                            st["msg_temp_t"] = 150
                            audio.tocar("porta")

                ev_caos = st["amp_evento"] if st["amp_ativo"] > 0 else 0
                inp_x, inp_y, atirar_vec = 0.0, 0.0, None
                vel_atual = max(1.8, (vel_base + st["vel_bonus"]) * (0.55 if lento_frames > 0 else 1.0))
                if ev_caos == 5: vel_atual *= 1.85
                if st["petrificado"] == 0 and st["dash_t"] == 0:
                    keys = pygame.key.get_pressed()
                    if keys[pygame.K_w]: inp_y -= 1.0
                    if keys[pygame.K_s]: inp_y += 1.0
                    if keys[pygame.K_a]: inp_x -= 1.0
                    if keys[pygame.K_d]: inp_x += 1.0
                    if keys[pygame.K_UP]: atirar_vec = (0.0, -1.0)
                    elif keys[pygame.K_DOWN]: atirar_vec = (0.0, 1.0)
                    elif keys[pygame.K_LEFT]: atirar_vec = (-1.0, 0.0)
                    elif keys[pygame.K_RIGHT]: atirar_vec = (1.0, 0.0)

                    if dedos:
                        for fid, pos_f in dedos.items():
                            if btn_esp.collidepoint(pos_f) or btn_e.collidepoint(pos_f): continue
                            if finger_esq is None and fid != finger_dir and pos_f[0] < W * 0.45 and math.hypot(pos_f[0] - j_esq_c[0], pos_f[1] - j_esq_c[1]) <= j_raio * 2.2:
                                finger_esq = fid
                            elif finger_dir is None and fid != finger_esq and pos_f[0] > W * 0.55 and math.hypot(pos_f[0] - j_dir_c[0], pos_f[1] - j_dir_c[1]) <= j_raio * 2.2:
                                finger_dir = fid
                        if finger_esq in dedos:
                            fx, fy = dedos[finger_esq]; ang = math.atan2(fy - j_esq_c[1], fx - j_esq_c[0]); dist_c = min(j_raio, math.hypot(fx - j_esq_c[0], fy - j_esq_c[1]))
                            joy_esq_pos = (j_esq_c[0] + math.cos(ang) * dist_c, j_esq_c[1] + math.sin(ang) * dist_c)
                            if dist_c > 12: inp_x, inp_y = math.cos(ang), math.sin(ang)
                        if finger_dir in dedos:
                            fx, fy = dedos[finger_dir]; ang = math.atan2(fy - j_dir_c[1], fx - j_dir_c[0]); dist_c = min(j_raio, math.hypot(fx - j_dir_c[0], fy - j_dir_c[1]))
                            joy_dir_pos = (j_dir_c[0] + math.cos(ang) * dist_c, j_dir_c[1] + math.sin(ang) * dist_c)
                            if dist_c > 12: atirar_vec = (math.cos(ang), math.sin(ang))
                    else:
                        mp, mpos = pygame.mouse.get_pressed(), para_tela(pygame.mouse.get_pos())
                        if mp[0] and not btn_esp.collidepoint(mpos) and not btn_e.collidepoint(mpos):
                            de, dd = math.hypot(mpos[0] - j_esq_c[0], mpos[1] - j_esq_c[1]), math.hypot(mpos[0] - j_dir_c[0], mpos[1] - j_dir_c[1])
                            if mpos[0] < W * 0.45 and de <= j_raio * 2.2:
                                ang = math.atan2(mpos[1] - j_esq_c[1], mpos[0] - j_esq_c[0]); dist_c = min(j_raio, de)
                                joy_esq_pos = (j_esq_c[0] + math.cos(ang) * dist_c, j_esq_c[1] + math.sin(ang) * dist_c)
                                if dist_c > 12: inp_x, inp_y = math.cos(ang), math.sin(ang)
                            elif mpos[0] > W * 0.55 and dd <= j_raio * 2.2:
                                ang = math.atan2(mpos[1] - j_dir_c[1], mpos[0] - j_dir_c[0]); dist_c = min(j_raio, dd)
                                joy_dir_pos = (j_dir_c[0] + math.cos(ang) * dist_c, j_dir_c[1] + math.sin(ang) * dist_c)
                                if dist_c > 12: atirar_vec = (math.cos(ang), math.sin(ang))
                        else: joy_esq_pos, joy_dir_pos = None, None

                if st["dash_t"] > 0:
                    st["dash_t"] -= 1; vx_p, vy_p = st["dash_vx"], st["dash_vy"]
                    if st["dash_tipo"] == "barnaby":
                        for ini in inimigos:
                            if not ini.get("aliado") and math.hypot((ini["x"] + 0.5) * TILE - (px + TILE), (ini["y"] + 0.5) * TILE - (py + TILE)) < TILE * 1.4:
                                ini["hp"] -= st["dano"] * 1.5; audio.tocar("acerto")
                        for b_a in bosses_ativos:
                            if not b_a.get("invul") and math.hypot(b_a["x"] * TILE - (px + TILE), b_a["y"] * TILE - (py + TILE)) < TILE * 1.8:
                                b_a["hp"] -= st["dano"] * 1.2; st["dash_t"] = 0; audio.tocar("explosao")
                else:
                    mag_in = math.hypot(inp_x, inp_y)
                    if mag_in > 0.15:
                        tx, ty = (inp_x / mag_in) * vel_atual, (inp_y / mag_in) * vel_atual
                        vx_p += (tx - vx_p) * 0.24; vy_p += (ty - vy_p) * 0.24
                    else:
                        vx_p *= 0.82; vy_p *= 0.82
                        if abs(vx_p) < 0.08: vx_p = 0.0
                        if abs(vy_p) < 0.08: vy_p = 0.0

                if ev_caos == 5 and ticks % 6 == 0:
                    for ini in inimigos:
                        if not ini.get("aliado") and math.hypot((ini["x"] + 0.5) * TILE - (px + TILE), (ini["y"] + 0.5) * TILE - (py + TILE)) < TILE * 1.45:
                            ini["hp"] -= st["dano"] * 3.0; audio.tocar("acerto")
                    for b_a in bosses_ativos:
                        if not b_a.get("invul") and math.hypot(b_a["x"] * TILE - (px + TILE), b_a["y"] * TILE - (py + TILE)) < TILE * 1.8:
                            b_a["hp"] -= st["dano"] * 3.0; audio.tocar("acerto")

                if st["ancora_puxao"]:
                    ow = st["ancora_puxao"]["owner"]
                    if not ow or ow.get("hp", 0) <= 0:
                        st["ancora_puxao"] = None; st["ancora_mov_acum"] = 0.0; st["ancora_ang_ult"] = None
                    else:
                        ux, uy = st["joy_ult"]
                        mag_in_anc = math.hypot(inp_x, inp_y)
                        delta_lin = math.hypot(inp_x - ux, inp_y - uy)
                        delta_ang = 0.0
                        if mag_in_anc > 0.25:
                            ang_in = math.atan2(inp_y, inp_x)
                            if st.get("ancora_ang_ult") is not None:
                                delta_ang = abs((ang_in - st["ancora_ang_ult"] + math.pi) % (2 * math.pi) - math.pi)
                            st["ancora_ang_ult"] = ang_in
                        st["ancora_mov_acum"] += delta_ang + delta_lin * 0.65 + mag_in_anc * 0.15
                        st["joy_ult"] = (inp_x, inp_y)
                        if st["ancora_mov_acum"] >= 4.5:
                            st["ancora_puxao"] = None; st["ancora_mov_acum"] = 0.0; st["ancora_ang_ult"] = None
                        else:
                            ox_w = (ow["x"] + (0.5 if "vel" in ow and "pers_nome" not in ow and "escala" not in ow else 0.0)) * TILE
                            oy_w = (ow["y"] + (0.5 if "vel" in ow and "pers_nome" not in ow and "escala" not in ow else 0.0)) * TILE
                            adx, ady = ox_w - (px + TILE), oy_w - (py + TILE)
                            adist = max(1.0, math.hypot(adx, ady))
                            vx_p += (adx / adist) * 5.2; vy_p += (ady / adist) * 5.2
                            if adist < TILE * 1.35:
                                if st["ancora_puxao"]["tipo"] == "ancora_boss":
                                    ow["estado"] = "tapa"; ow["timer"] = 45
                                st["ancora_puxao"] = None; st["ancora_mov_acum"] = 0.0; st["ancora_ang_ult"] = None

                ex, ey = st["empurrao"]
                if abs(ex) > 0.1 or abs(ey) > 0.1:
                    vx_p += ex; vy_p += ey; st["empurrao"] = (ex * 0.5, ey * 0.5)

                esc_efetiva = min(1.5, st["escala"] * (1.38 if ev_caos == 3 else 1.0))
                andando = math.hypot(vx_p, vy_p) > 0.35
                if andando:
                    if abs(vy_p) > abs(vx_p) and vy_p < 0: lado = "costas"
                    elif vx_p < -0.2: lado = "esq"
                    else: lado = "dir"
                    hbw, hbh = TILE * 0.82 * esc_efetiva, TILE * 0.82 * esc_efetiva
                    hox, hoy = (TILE * 2 - hbw) / 2, (TILE * 2 - hbh) / 2
                    def col_player(nx, ny):
                        rp = pygame.Rect(nx + hox, ny + hoy, hbw, hbh)
                        for (pxt, pyt) in paredes | pedras:
                            if rp.colliderect(pygame.Rect(pxt * TILE, pyt * TILE, TILE, TILE)): return "P"
                        if not st["voa"]:
                            for (bxt, byt) in buracos:
                                if rp.colliderect(pygame.Rect(bxt * TILE, byt * TILE, TILE, TILE)): return "P"
                        for (ptx, pty), dp in portas.items():
                            if rp.colliderect(pygame.Rect(ptx * TILE, pty * TILE, TILE, TILE)): return "P" if sala_trancada else dp
                        return None
                    rx = col_player(px + vx_p, py)
                    if rx is None: px += vx_p
                    elif st["dash_tipo"] == "barnaby" and st["dash_t"] > 0: st["dash_t"] = 0; vx_p = 0.0
                    elif col_player(px + vx_p, py - 4) is None: py -= 2.2
                    elif col_player(px + vx_p, py + 4) is None: py += 2.2
                    else: vx_p = 0.0
                    ry = col_player(px, py + vy_p)
                    if ry is None: py += vy_p
                    elif st["dash_tipo"] == "barnaby" and st["dash_t"] > 0: st["dash_t"] = 0; vy_p = 0.0
                    elif col_player(px - 4, py + vy_p) is None: px -= 2.2
                    elif col_player(px + 4, py + vy_p) is None: px += 2.2
                    else: vy_p = 0.0
                    if st["contagem"].get("limao", 0) > 0 and ticks % max(4, 12 - 2 * st["contagem"]["limao"]) == 0:
                        gosmas.append({"x": (px + TILE) / TILE, "y": (py + TILE) / TILE, "tempo": 75 + 45 * st["contagem"]["limao"], "aliada": True})
                    pt = rx if rx in ["N","S","O","L"] else (ry if ry in ["N","S","O","L"] else None)
                    if pt:
                        ddx, ddy = {"N": (0, -1), "S": (0, 1), "O": (-1, 0), "L": (1, 0)}[pt]
                        dest = (at[0] + ddx, at[1] + ddy)
                        if salas[dest] == "BOSS" and not boss_lib: msg_key = "av_trancada"
                        else:
                            at = dest; vis.add(at); vx_p, vy_p = 0.0, 0.0; st["dash_t"] = 0; carregar_sala_atual()
                            if pt == "N": px, py = (w_s // 2 - 1) * TILE, (h_s - 3) * TILE
                            elif pt == "S": px, py = ((w_s // 4 - 1) if layouts[at] == "L" else (w_s // 2 - 1)) * TILE, TILE
                            elif pt == "O": px, py = (w_s - 3) * TILE, (((h_s * 3) // 4 - 1) if layouts[at] == "L" else (h_s // 2 - 1)) * TILE
                            elif pt == "L": px, py = TILE, (h_s // 2 - 1) * TILE
                            salvar_estado_run_completo(True)

                if porta_rush_aberta and (px + TILE) < TILE * 1.4 and abs((py + TILE) - (h_s // 2 + 0.5) * TILE) < TILE * 1.6:
                    iniciar_andar(10, resetar_run=False, tipo_esp="RUSH"); estado = "TRANSICAO"
                elif porta_culpa_aberta and (px + TILE) > (w_s - 1.4) * TILE and abs((py + TILE) - (h_s // 2 + 0.5) * TILE) < TILE * 1.6:
                    iniciar_andar(10, resetar_run=False, tipo_esp="CULPA"); estado = "TRANSICAO"

                if not st["voa"]:
                    egx, egy = expulsar_de_buraco((px + TILE) / TILE, (py + TILE) / TILE, w_s, h_s, paredes, pedras, buracos)
                    px, py = (egx - 1.0) * TILE, (egy - 1.0) * TILE

                if atirar_vec and st["dash_t"] == 0 and st["petrificado"] == 0:
                    if abs(atirar_vec[1]) > abs(atirar_vec[0]) and atirar_vec[1] < 0: lado = "costas"
                    elif atirar_vec[0] < -0.2: lado = "esq"
                    else: lado = "dir"
                    if tiro_cd == 0:
                        pers_n = save_atual["personagem"]
                        ang_t = math.atan2(atirar_vec[1], atirar_vec[0])
                        if st["contagem"].get("tiro_preciso", 0) > 0: ang_t = round(ang_t / (math.pi / 4)) * (math.pi / 4)
                        if pers_n == "Vanne":
                            tiro_cd = max(5, int(st["cd_tiro"] * (0.42 if ev_caos == 4 else 0.85)))
                            st["slash_t"] = 10; st["slash_ang"] = ang_t; audio.tocar("tiro")
                            n_det = st["contagem"].get("detector", 0); alcance_v = TILE * (min(3.1, 2.1 + 0.25 * n_det) if n_det else 1.85)
                            dano_v = st["dano"] * 1.45 * (2.5 if ev_caos == 3 else (0.5 if ev_caos == 4 else 1.0))
                            if st["colar"] and st["colar"]["id"] == "olho_abismo" and random.random() < 0.20:
                                dano_v *= 2.0; st["msg_temp"] = T["critico"]; st["msg_temp_t"] = 35
                            ganho_esp = 16.8 if (st["colar"] and st["colar"]["id"] == "bussola_comb") else 12.0
                            soltou_v = False
                            for ini in inimigos:
                                if ini.get("aliado") or (ini["id"] == "jester" and ini["estado"] == "caixao"): continue
                                dx_v, dy_v = (ini["x"] + 0.5) * TILE - (px + TILE), (ini["y"] + 0.5) * TILE - (py + TILE)
                                if math.hypot(dx_v, dy_v) <= alcance_v and abs((math.atan2(dy_v, dx_v) - ang_t + math.pi) % (2 * math.pi) - math.pi) <= 1.15:
                                    ini["hp"] -= dano_v * mult_crescente(ini["id"]); audio.tocar("acerto")
                                    if not soltou_v:
                                        soltou_v = True; soltar_raio((ini["x"] + 0.5) * TILE, (ini["y"] + 0.5) * TILE, ini, dano_v)
                                    st["carga_esp"] = min(100.0, st["carga_esp"] + ganho_esp)
                                    if st["contagem"].get("veneno", 0) > 0: ini["veneno"] = 60 + 60 * st["contagem"]["veneno"]
                                    if ini["id"] == "baiacu" and ini["hp"] > 0 and ini["inflado"] <= 0:
                                        disparar_espinhos_baiacu(ini, TILE, tiros_inimigos, audio)
                            for b_a in bosses_ativos:
                                if b_a.get("invul"): continue
                                by_hit = b_a["y"] * TILE
                                dx_v, dy_v = b_a["x"] * TILE - (px + TILE), by_hit - (py + TILE)
                                if math.hypot(dx_v, dy_v) <= alcance_v + TILE * 0.9 and abs((math.atan2(dy_v, dx_v) - ang_t + math.pi) % (2 * math.pi) - math.pi) <= 1.25:
                                    n_prata = st["contagem"].get("bala_prata", 0); mult_b = min(2.5, 1.25 + 0.25 * n_prata) if n_prata else 1.0
                                    b_a["hp"] -= dano_v * mult_b; audio.tocar("acerto")
                                    if not soltou_v:
                                        soltou_v = True; soltar_raio(b_a["x"] * TILE, by_hit, b_a, dano_v)
                                    st["carga_esp"] = min(100.0, st["carga_esp"] + ganho_esp)
                            for ti in tiros_inimigos[:]:
                                dx_t, dy_t = ti["x"] - (px + TILE), ti["y"] - (py + TILE)
                                if math.hypot(dx_t, dy_t) <= alcance_v and abs((math.atan2(dy_t, dx_t) - ang_t + math.pi) % (2 * math.pi) - math.pi) <= 1.15:
                                    if ti["tipo"] not in ("ancora", "ancora_boss"): tiros_inimigos.remove(ti)
                        else:
                            cd_mult = (1.35 if pers_n == "Barnaby" else 1.0) * (0.42 if ev_caos == 4 else 1.0)
                            dano_mult_p = (1.65 if pers_n == "Barnaby" else 1.0) * (2.5 if ev_caos == 3 else (0.5 if ev_caos == 4 else 1.0))
                            vel_t_ef = st["vel_tiro"] * (0.52 if ev_caos == 1 else 1.0)
                            tiro_cd = max(4, int(st["cd_tiro"] * cd_mult)); audio.tocar("tiro")
                            if st["contagem"].get("chapeu_perd", 0) > 0: st["lado_alt"] = -st["lado_alt"]; ang_t += (math.pi / 2) * st["lado_alt"]
                            st["tiro_num"] += 1
                            eh_soco = st["contagem"].get("soco", 0) > 0 and (st["tiro_num"] % max(5, 13 - 2 * st["contagem"]["soco"]) == 0)
                            n_mosq = st["contagem"].get("mosquete", 0)
                            total = min(5, n_mosq + 2) if n_mosq else 1
                            angs = [ang_t + (k - (total - 1) / 2) * 0.22 for k in range(total)]
                            for a_f in angs:
                                af = a_f + random.uniform(-st["imprecisao"], st["imprecisao"])
                                r_base = 10 if (eh_soco or pers_n == "Barnaby") else 5
                                if ev_caos == 1: r_base *= 2
                                if st["contagem"].get("polvora_negra", 0) > 0: r_base += 3
                                tiros_player.append({"x": px + TILE, "y": py + TILE, "vx": math.cos(af) * vel_t_ef, "vy": math.sin(af) * vel_t_ef, "ang_base": af, "vel_mag": vel_t_ef, "dano": st["dano"] * dano_mult_p * (2.0 if eh_soco else 1.0), "raio": r_base, "perfura": st["contagem"].get("arpao", 0) > 0, "esp": False, "soco": eh_soco, "quica": st["quica"], "hits": set(), "idade": 0})

                if st["sabres_t"] > 0:
                    st["sabres_t"] -= 1
                    for sx, sy in posicoes_sabres(st["contagem"]["coroa_sabres"], ticks, px + TILE, py + TILE, TILE):
                        if ticks % 10: break
                        for ini in inimigos:
                            if not ini.get("aliado") and not (ini["id"] == "jester" and ini["estado"] == "caixao") and math.hypot((ini["x"] + 0.5) * TILE - sx, (ini["y"] + 0.5) * TILE - sy) < TILE * 0.8:
                                ini["hp"] -= st["dano"] * 0.8
                        for b_a in bosses_ativos:
                            if not b_a.get("invul") and math.hypot(b_a["x"] * TILE - sx, b_a["y"] * TILE - sy) < TILE * 1.4:
                                b_a["hp"] -= st["dano"] * 0.8

                tem_homing = st["contagem"].get("terceiro_olho", 0) > 0 or (ev_caos == 2)
                for tp in tiros_player[:]:
                    tp["idade"] = tp.get("idade", 0) + 1
                    if tem_homing and not tp.get("esp"):
                        alvos_h = []
                        for ini in inimigos:
                            if not ini.get("aliado") and not (ini["id"] == "jester" and ini["estado"] == "caixao"):
                                alvos_h.append(((ini["x"] + 0.5) * TILE, (ini["y"] + 0.5) * TILE))
                        for b_a in bosses_ativos:
                            if not b_a.get("invul"):
                                by_h = b_a["y"] * TILE
                                alvos_h.append((b_a["x"] * TILE, by_h))
                        if alvos_h:
                            ax_h, ay_h = min(alvos_h, key=lambda p_h: math.hypot(p_h[0] - tp["x"], p_h[1] - tp["y"]))
                            ang_at = math.atan2(tp["vy"], tp["vx"])
                            ang_alvo = math.atan2(ay_h - tp["y"], ax_h - tp["x"])
                            diff_h = (ang_alvo - ang_at + math.pi) % (2 * math.pi) - math.pi
                            n_olho = st["contagem"].get("terceiro_olho", 0)
                            giro = min(0.15, 0.055 + 0.03 * n_olho) if n_olho else 0.045
                            ang_nv = ang_at + max(-giro, min(giro, diff_h))
                            vmag = math.hypot(tp["vx"], tp["vy"])
                            tp["vx"], tp["vy"] = math.cos(ang_nv) * vmag, math.sin(ang_nv) * vmag
                            tp["ang_base"] = ang_nv

                    if st["contagem"].get("isca", 0) > 0 and not tp.get("esp"):
                        ang_b = tp.get("ang_base", math.atan2(tp["vy"], tp["vx"]))
                        onda = math.cos(tp["idade"] * 0.24) * 3.4
                        perp_x, perp_y = -math.sin(ang_b) * onda, math.cos(ang_b) * onda
                        tp["x"] += tp["vx"] + perp_x
                        tp["y"] += tp["vy"] + perp_y
                    else:
                        tp["x"] += tp["vx"]; tp["y"] += tp["vy"]

                    n_det = st["contagem"].get("detector", 0)
                    if n_det: tp["raio"] = max(tp["raio"], min(TILE * (0.75 + 0.25 * min(n_det, 4)), tp["raio"] + 0.08 * n_det))
                    gx, gy = int(tp["x"] // TILE), int(tp["y"] // TILE)
                    if (gx, gy) in paredes or (gx, gy) in portas:
                        if tp.get("quica", 0) > 0: tp["quica"] -= 1; tp["vx"] = -tp["vx"]; tp["vy"] = -tp["vy"]; tp["ang_base"] = math.atan2(tp["vy"], tp["vx"])
                        elif tp["idade"] > 3: tiros_player.remove(tp); continue
                    elif (gx, gy) in pedras:
                        if tp.get("quica", 0) > 0 and not tp.get("perfura"): tp["quica"] -= 1; tp["vx"] = -tp["vx"]; tp["vy"] = -tp["vy"]; tp["ang_base"] = math.atan2(tp["vy"], tp["vx"])
                        elif not tp.get("perfura"): tiros_player.remove(tp); continue

                    ganho_esp = 9.0 if st["tem_grimorio"] else (16.8 if (st["colar"] and st["colar"]["id"] == "bussola_comb") else 12.0)
                    tem_olho = bool(st["colar"] and st["colar"]["id"] == "olho_abismo")
                    acertou_b = False
                    for b_a in bosses_ativos:
                        if id(b_a) in tp["hits"] or b_a.get("invul"): continue
                        raio_hit_b = TILE * (2.2 if b_a["id"] == "kraken_full" else 1.45 * b_a.get("escala", 1.0))
                        by_hit = b_a["y"] * TILE
                        if math.hypot(tp["x"] - b_a["x"] * TILE, tp["y"] - by_hit) < raio_hit_b + tp.get("raio", 5):
                            tp["hits"].add(id(b_a))
                            n_prata = st["contagem"].get("bala_prata", 0); mult_b = min(2.5, 1.25 + 0.25 * n_prata) if n_prata else 1.0
                            mult_crit = 2.0 if (tem_olho and random.random() < 0.20) else 1.0
                            if mult_crit > 1.0: st["msg_temp"] = T["critico"]; st["msg_temp_t"] = 35
                            b_a["hp"] -= tp["dano"] * mult_b * mult_crit * mult_crescente(b_a["id"]); audio.tocar("acerto"); acertou_b = True
                            if not tp.get("esp"): soltar_raio(tp["x"], tp["y"], b_a, tp["dano"])
                            if not tp.get("esp"): st["carga_esp"] = min(100.0, st["carga_esp"] + ganho_esp)
                            if not tp.get("perfura") and tp in tiros_player: tiros_player.remove(tp)
                            break
                    if acertou_b: continue

                    for ini in inimigos[:]:
                        if ini.get("aliado") or (ini["id"] == "jester" and ini["estado"] == "caixao") or id(ini) in tp["hits"]: continue
                        if math.hypot(tp["x"] - (ini["x"] + 0.5) * TILE, tp["y"] - (ini["y"] + 0.5) * TILE) < TILE * (1.25 if ini["inflado"] > 0 else 0.92) + tp.get("raio", 5):
                            tp["hits"].add(id(ini))
                            mult_crit = 2.0 if (tem_olho and random.random() < 0.20) else 1.0
                            if mult_crit > 1.0: st["msg_temp"] = T["critico"]; st["msg_temp_t"] = 35
                            ini["hp"] -= tp["dano"] * mult_crit * mult_crescente(ini["id"]);
                            audio.tocar("acerto")
                            if tp.get("soco"): empurrar(ini, tp["vx"], tp["vy"])
                            if not tp.get("esp"): soltar_raio(tp["x"], tp["y"], ini, tp["dano"])
                            if ini["id"] == "baiacu" and ini["hp"] > 0 and ini["inflado"] <= 0:
                                disparar_espinhos_baiacu(ini, TILE, tiros_inimigos, audio)
                            if not tp.get("esp"): st["carga_esp"] = min(100.0, st["carga_esp"] + ganho_esp)
                            if st["contagem"].get("veneno", 0) > 0: ini["veneno"] = 60 + 60 * st["contagem"]["veneno"]
                            if not tp.get("perfura") and tp in tiros_player: tiros_player.remove(tp)
                            break

                for b_a in bosses_ativos:
                    if "pers_nome" in b_a:
                        atualizar_boss_culpa(b_a, (px + TILE) / TILE, (py + TILE) / TILE, w_s, h_s, TILE, st, tiros_inimigos, inimigos, audio, tomar_dano, idioma)
                    else:
                        atualizar_boss_v7(b_a, (px + TILE) / TILE, (py + TILE) / TILE, lado, w_s, h_s, TILE, st, tiros_inimigos, cocos_alvos, inimigos, audio, tomar_dano, idioma, andar)

                p_cx, p_cy = (px + TILE) / TILE, (py + TILE) / TILE
                mult_buff = 1.35 if any(j["id"] == "jester" and j["estado"] == "dancando" and not j.get("aliado") for j in inimigos) else 1.0
                atualizar_inimigos_v7(
                    inimigos, p_cx, p_cy, w_s, h_s, paredes, pedras, buracos, portas, TILE,
                    st, tiros_inimigos, cocos_alvos, gosmas, audio, tomar_dano, mult_buff,
                    on_kill=lambda iid_m: registrar_bestiario_ini(save_atual, slot_atual, iid_m)
                )

                for ti in tiros_inimigos[:]:
                    ti["x"] += ti["vx"]; ti["y"] += ti["vy"]; ti["dist"] += math.hypot(ti["vx"], ti["vy"])
                    if ti.get("max_dist") and ti["dist"] >= ti["max_dist"]:
                        tiros_inimigos.remove(ti); continue
                    if ti["tipo"] == "osso_pai" and ti["dist"] >= TILE * 3.5:
                        ang_o = math.atan2(ti["vy"], ti["vx"])
                        for da in [-0.45, 0.45]:
                            tiros_inimigos.append({"x": ti["x"], "y": ti["y"], "vx": math.cos(ang_o + da) * 4.5, "vy": math.sin(ang_o + da) * 4.5, "tipo": "osso_filho", "dist": 0, "oid": ti["oid"], "onome": ti["onome"]})
                        tiros_inimigos.remove(ti); continue
                    gx, gy = int(ti["x"] // TILE), int(ti["y"] // TILE)
                    if (gx, gy) in paredes or (gx, gy) in pedras or (gx, gy) in portas:
                        tiros_inimigos.remove(ti); continue
                    if math.hypot(ti["x"] - (px + TILE), ti["y"] - (py + TILE)) < TILE * 0.72:
                        if ti["tipo"] == "banana": lento_frames = 0 if st["imune_slow"] else 120
                        elif ti["tipo"] == "tinta":
                            st["tinta_t"] = 210; tomar_dano(1, ti["oid"], ti["onome"])
                        elif ti["tipo"] in ("ancora", "ancora_boss"):
                            st["ancora_puxao"] = {"owner": ti["owner"], "tipo": ti["tipo"]}; st["ancora_mov_acum"] = 0.0; st["ancora_ang_ult"] = None; st["joy_ult"] = (inp_x, inp_y)
                        else: tomar_dano(1, ti["oid"], ti["onome"])
                        tiros_inimigos.remove(ti)

            tela.set_clip(pygame.Rect(vx_box, vy_box, view_w, view_h))
            for idx_b, b_at in enumerate(bosses_ativos):
                if b_at.get("estado") == "aviso_charge":
                    pygame.draw.line(tela, (235, 55, 55), (int(ox + b_at["x"] * TILE), int(oy + b_at["y"] * TILE)), (int(ox + b_at["alvo_x"] * TILE), int(oy + b_at["alvo_y"] * TILE)), 4)
                elif b_at["id"] == "dragao" and b_at.get("estado") == "alinhar" and ticks % 10 < 6:
                    y_av = int(oy + b_at["y"] * TILE)
                    pygame.draw.line(tela, (235, 55, 55), (ox + TILE, y_av), (ox + (w_s - 1) * TILE, y_av), 4)
                elif b_at.get("estado") == "salto":
                    ax_s, ay_s = int(ox + b_at["alvo_x"] * TILE), int(oy + b_at["alvo_y"] * TILE)
                    pygame.draw.line(tela, (235, 50, 50), (ax_s - 14, ay_s - 14), (ax_s + 14, ay_s + 14), 4)
                    pygame.draw.line(tela, (235, 50, 50), (ax_s + 14, ay_s - 14), (ax_s - 14, ay_s + 14), 4)
                if b_at["id"] in ("kraken_t", "kraken_full"):
                    b_kr = banco_artes["boss"].get("kraken_full" if b_at["id"] == "kraken_full" else "kraken_t")
                    lista_kr = b_kr["est"] if b_kr else []
                    bob_k = int(math.sin(ticks * 0.08) * 6)
                    if b_at["id"] == "kraken_full":
                        pos_head = (int(ox + (w_s * 0.5) * TILE), int(oy - 0.5 * TILE + bob_k))
                        sp_h = (b_kr["ani"][(ticks // 14) % len(b_kr["ani"])] if (b_kr and b_kr["ani"] and b_at["rajadas_rest"] > 0) else (lista_kr[0] if lista_kr else None))
                        if sp_h: tela.blit(sp_h, sp_h.get_rect(center=pos_head))
                        else: pygame.draw.circle(tela, b_at["cor"], pos_head, int(TILE * 1.8))
                        sp_t1 = lista_kr[1] if len(lista_kr) > 1 else None
                        for tx_off in [w_s * 0.25, w_s * 0.75]:
                            pt1 = (int(ox + tx_off * TILE), int(oy - 0.2 * TILE - bob_k))
                            if sp_t1: tela.blit(sp_t1, sp_t1.get_rect(center=pt1))
                    else:
                        sp_rise = lista_kr[0] if len(lista_kr) > 0 else None
                        sp_curl = lista_kr[1] if len(lista_kr) > 1 else sp_rise
                        for kx_f in [w_s * 0.35, w_s * 0.65]:
                            pos_k = (int(ox + kx_f * TILE), int(oy - 0.3 * TILE + bob_k))
                            if sp_rise: tela.blit(sp_rise, sp_rise.get_rect(center=pos_k))
                        for side_idx, kx_l in enumerate([0.3, w_s - 0.3]):
                            pos_l = (int(ox + kx_l * TILE), int(oy + (h_s * 0.5) * TILE - bob_k))
                            if sp_curl:
                                sp_c_use = pygame.transform.flip(sp_curl, True, False) if side_idx == 1 else sp_curl
                                tela.blit(sp_c_use, sp_c_use.get_rect(center=pos_l))
                elif "pers_nome" in b_at:
                    bx_p, by_p = int(ox + b_at["x"] * TILE), int(oy + b_at["y"] * TILE)
                    sp_c = banco_artes["culpa"].get(b_at["pers_nome"])
                    if sp_c:
                        if b_at["lado"] == "esq": sp_c = pygame.transform.flip(sp_c, True, False)
                        tela.blit(sp_c, sp_c.get_rect(center=(bx_p, by_p)))
                elif b_at.get("estado") != "salto":
                    bx_p, by_p = int(ox + b_at["x"] * TILE), int(oy + b_at["y"] * TILE)
                    b_art = banco_artes["boss"].get(b_at["id"])
                    if b_art and b_art["ani"]:
                        quadros_b = b_art["ani"]
                        sp_b_at = quadros_b[(ticks // 12) % len(quadros_b)]
                        if b_at["id"] == "dragao" and b_at["estado"] != "idle" and "dragao_atk" in banco_artes["boss"]:
                            sp_b_at = banco_artes["boss"]["dragao_atk"]
                        if b_at.get("escala", 1.0) > 1.0:
                            sp_b_at = pygame.transform.scale(sp_b_at, (int(sp_b_at.get_width() * 1.45), int(sp_b_at.get_height() * 1.45)))
                        if (px + TILE) < b_at["x"] * TILE and not (b_at["id"] == "dragao" and b_at["estado"] in ("alinhar", "correr")): sp_b_at = pygame.transform.flip(sp_b_at, True, False)
                        tela.blit(sp_b_at, sp_b_at.get_rect(center=(bx_p, by_p)))
                    else:
                        pygame.draw.circle(tela, b_at["cor"], (bx_p, by_p), int(TILE * 1.45 * b_at.get("escala", 1.0)))
                desenhar_barra_boss(tela, vx_box, vy_box, view_w, b_at, idioma, f_peq, idx_b)

            tem_olho_vis = bool(st["colar"] and st["colar"]["id"] == "olho_abismo")
            for ini in inimigos:
                if ini.get("invisivel") == 1 and not tem_olho_vis and ticks % 16 > 3: continue
                ix, iy = int(ox + ini["x"] * TILE), int(oy + ini["y"] * TILE)
                i_art = banco_artes["ini"].get(ini["id"])
                est_l = i_art["est"] if i_art else []
                walk_l = i_art["walk"] if i_art else []
                atk_l = i_art["atk"] if i_art else []
                if ini["id"] == "jester" and ini["estado"] == "caixao" and len(est_l) >= 3: sp_i = est_l[2]
                elif ini["id"] == "jorge" and ini["estado"] == "fugindo" and "jorge_moeda" in banco_artes["ini"]:
                    jm = banco_artes["ini"]["jorge_moeda"]; sp_i = jm[(ticks // 10) % len(jm)]
                elif ini.get("atk_anim", 0) > 0 and atk_l: sp_i = atk_l[(ticks // 8) % len(atk_l)]
                elif ini.get("andando") and walk_l: sp_i = walk_l[(ticks // 12) % len(walk_l)]
                elif est_l: sp_i = est_l[0]
                else: sp_i = sprites_ini.get(ini["id"], sprites_ini["whioky"])
                if ini["id"] == "snake_boss" and i_art:
                    dx_c, dy_c = (px + TILE) - (ini["x"] + 0.5) * TILE, (py + TILE) - (ini["y"] + 0.5) * TILE
                    if ini.get("andando") and walk_l:  # a cabeça aponta para o jogador
                        sp_i = pygame.transform.rotate(walk_l[(ticks // 8) % len(walk_l)], math.degrees(math.atan2(dx_c, dy_c)))
                    elif len(est_l) > 1:  # parada: de costas se o jogador estiver acima
                        sp_i = est_l[1 if dy_c < 0 else 0]
                elif (px + TILE) < (ini["x"] + 0.5) * TILE and not ini.get("aliado"): sp_i = pygame.transform.flip(sp_i, True, False)
                if ini.get("aliado"):
                    sp_al = sp_i.copy(); sp_al.fill((175, 115, 255, 255), special_flags=pygame.BLEND_RGBA_MULT); sp_i = sp_al
                tela.blit(sp_i, sp_i.get_rect(center=(ix + TILE // 2, iy + TILE // 2)))

            for tp in tiros_player:
                cor_tp = (95, 235, 135) if tp.get("esp") else ((80, 235, 70) if st["contagem"].get("veneno", 0) > 0 else (250, 225, 95))
                pygame.draw.circle(tela, cor_tp, (int(ox + tp["x"]), int(oy + tp["y"])), int(tp.get("raio", 5)))

            for r_el in raios[:]:
                desenhar_raio(tela, [(ox + x_r, oy + y_r) for x_r, y_r in r_el["pontos"]], banco_artes["objs"].get("raio"), int(TILE * 1.0), ticks)
                if not pausado and not game_over and not eid_aberto:
                    r_el["t"] -= 1
                    if r_el["t"] <= 0: raios.remove(r_el)
            for ex_p in explosoes[:]:
                centro = (int(ox + ex_p["x"]), int(oy + ex_p["y"]))
                pygame.draw.circle(tela, (255, 145, 45), centro, int(ex_p["r"] * (1.0 - ex_p["t"] / 14.0)), 4)
                ex_p["t"] -= 1
                if ex_p["t"] <= 0: explosoes.remove(ex_p)
            if st["sabres_t"] > 0:
                for sx, sy in posicoes_sabres(st["contagem"]["coroa_sabres"], ticks, px + TILE, py + TILE, TILE):
                    dx_s, dy_s = sx - (px + TILE), sy - (py + TILE)
                    sp_sab = banco_artes["objs"].get("sabre")
                    if sp_sab:  # gira a espada para a ponta ficar para fora
                        img_s = pygame.transform.rotate(sp_sab, math.degrees(math.atan2(-dx_s, -dy_s)))
                        tela.blit(img_s, img_s.get_rect(center=(ox + sx, oy + sy)))
                        continue
                    pygame.draw.line(tela, (215, 225, 240), (ox + sx - dx_s * 0.22, oy + sy - dy_s * 0.22), (ox + sx + dx_s * 0.18, oy + sy + dy_s * 0.18), 5)

            def desenhar_corrente_entre(x1, y1, x2, y2):
                dist_c = max(1.0, math.hypot(x2 - x1, y2 - y1))
                passos = max(2, int(dist_c // 14))
                sp_ch = banco_artes["objs"].get("chain")
                for k_c in range(1, passos):
                    cx_p = int(x1 + (x2 - x1) * (k_c / passos))
                    cy_p = int(y1 + (y2 - y1) * (k_c / passos))
                    if sp_ch: tela.blit(sp_ch, sp_ch.get_rect(center=(cx_p, cy_p)))
                    else: pygame.draw.circle(tela, (150, 160, 175), (cx_p, cy_p), 4)

            for ti in tiros_inimigos:
                tx_s, ty_s = int(ox + ti["x"]), int(oy + ti["y"])
                if ti["tipo"] in ("ancora", "ancora_boss") and ti.get("owner"):
                    ow = ti["owner"]
                    ox_w = int(ox + (ow["x"] + (0.5 if ti["tipo"] == "ancora" else 0.0)) * TILE)
                    oy_w = int(oy + (ow["y"] + (0.5 if ti["tipo"] == "ancora" else 0.0)) * TILE)
                    desenhar_corrente_entre(ox_w, oy_w, tx_s, ty_s)
                    sp_an = banco_artes["objs"].get("ancora")
                    if sp_an: tela.blit(sp_an, sp_an.get_rect(center=(tx_s, ty_s)))
                    else: pygame.draw.circle(tela, (160, 175, 195), (tx_s, ty_s), 9)
                elif ti["tipo"] == "tinta" and "tinta" in banco_artes["objs"]:
                    sp_tn = banco_artes["objs"]["tinta"]; tela.blit(sp_tn, sp_tn.get_rect(center=(tx_s, ty_s)))
                elif ti["tipo"] == "fogo" and "fogo" in banco_artes["objs"]:
                    sp_fg = banco_artes["objs"]["fogo"]; tela.blit(sp_fg, sp_fg.get_rect(center=(tx_s, ty_s)))
                else:
                    cor_ti = (85, 195, 255) if ti["tipo"] in ("fogo_azul", "espectro") else ((245, 220, 50) if ti["tipo"] == "banana" else (255, 110, 40))
                    pygame.draw.circle(tela, cor_ti, (tx_s, ty_s), 6)

            if st["ancora_puxao"] and st["ancora_puxao"].get("owner"):
                ow = st["ancora_puxao"]["owner"]
                ox_w = int(ox + (ow["x"] + (0.5 if st["ancora_puxao"]["tipo"] == "ancora" else 0.0)) * TILE)
                oy_w = int(oy + (ow["y"] + (0.5 if st["ancora_puxao"]["tipo"] == "ancora" else 0.0)) * TILE)
                px_s, py_s = int(ox + px + TILE), int(oy + py + TILE)
                desenhar_corrente_entre(ox_w, oy_w, px_s, py_s)
                sp_an = banco_artes["objs"].get("ancora")
                if sp_an: tela.blit(sp_an, sp_an.get_rect(center=(px_s, py_s)))
                pct_esc = min(1.0, st["ancora_mov_acum"] / 4.5)
                pygame.draw.rect(tela, (25, 22, 30), (px_s - 26, py_s - TILE - 12, 52, 8), border_radius=4)
                pygame.draw.rect(tela, (95, 235, 145), (px_s - 24, py_s - TILE - 10, int(48 * pct_esc), 4), border_radius=2)

            if st["seg_esp"] and (ticks - esp_press_t) >= 6:
                ang_m = st["esp_mira_ang"]
                px_m, py_m = int(ox + px + TILE), int(oy + py + TILE)
                mx_e = int(px_m + math.cos(ang_m) * TILE * 2.1)
                my_e = int(py_m + math.sin(ang_m) * TILE * 2.1)
                pygame.draw.line(tela, (95, 235, 135), (px_m, py_m), (mx_e, my_e), 4)
                pygame.draw.circle(tela, (245, 235, 95), (mx_e, my_e), 7)

            if invencivel_frames == 0 or (invencivel_frames % 6 < 3):
                p_art = banco_artes["pers"].get(save_atual["personagem"])
                if p_art:
                    if lado == "costas": sp_at = p_art["costas"]
                    elif andando and st["petrificado"] == 0:
                        wk = p_art["walk_dir"] if lado == "dir" else p_art["walk_esq"]; sp_at = wk[(ticks // 9) % len(wk)]
                    else: sp_at = p_art["dir"] if lado == "dir" else p_art["esq"]
                else: sp_at = sp_costas if lado == "costas" else (sp_dir if lado == "dir" else sp_esq)
                esc_draw = min(1.5, st["escala"] * (1.38 if (st.get("amp_ativo", 0) > 0 and st.get("amp_evento") == 3) else 1.0))
                if esc_draw != 1.0: sp_at = pygame.transform.scale(sp_at, (int(TILE * 2 * esc_draw), int(TILE * 2 * esc_draw)))
                if st["petrificado"] > 0:
                    sp_pb = sp_at.copy()
                    ws_p, hs_p = sp_pb.get_size()
                    for yp_i in range(hs_p):
                        for xp_i in range(ws_p):
                            rp_c, gp_c, bp_c, ap_c = sp_pb.get_at((xp_i, yp_i))
                            if ap_c > 0:
                                lum = int(rp_c * 0.299 + gp_c * 0.587 + bp_c * 0.114)
                                sp_pb.set_at((xp_i, yp_i), (lum, lum, lum, ap_c))
                    sp_at = sp_pb
                bob = 0 if st["petrificado"] > 0 else int(math.sin(ticks * (0.35 if andando else 0.12)) * (4 if andando else 2))
                tela.blit(sp_at, (ox + px, oy + py + bob))

            if st.get("slash_t", 0) > 0:
                sp_cv = banco_artes["objs"].get("corte_vanne")
                cx_sl = int(ox + px + TILE + math.cos(st["slash_ang"]) * TILE * 1.15)
                cy_sl = int(oy + py + TILE + math.sin(st["slash_ang"]) * TILE * 1.15)
                if sp_cv:
                    rot_cv = pygame.transform.rotate(sp_cv, -math.degrees(st["slash_ang"]) - 90)
                    tela.blit(rot_cv, rot_cv.get_rect(center=(cx_sl, cy_sl)))
                else:
                    raio_sl = int(TILE * (2.35 if st["contagem"].get("detector", 0) > 0 else 1.85))
                    rect_sl = pygame.Rect(int(ox + px + TILE - raio_sl), int(oy + py + TILE - raio_sl), raio_sl * 2, raio_sl * 2)
                    pygame.draw.arc(tela, (180, 235, 255), rect_sl, -st["slash_ang"] - 1.05, -st["slash_ang"] + 1.05, 6)

            if st["tinta_t"] > 0:
                ov_tinta = pygame.Surface((view_w, view_h), pygame.SRCALPHA)
                ov_tinta.fill((5, 5, 10, 175))
                tela.blit(ov_tinta, (vx_box, vy_box))
            tela.set_clip(clip_ant)

            for base_c, knob_c, lbl_j in [(j_esq_c, joy_esq_pos or j_esq_c, "ANDAR"), (j_dir_c, joy_dir_pos or j_dir_c, "ATIRAR")]:
                pygame.draw.circle(tela, (35, 42, 56), base_c, j_raio); pygame.draw.circle(tela, (110, 130, 160), base_c, j_raio, 2)
                pygame.draw.circle(tela, (90, 185, 235) if lbl_j == "ANDAR" else (235, 95, 85), (int(knob_c[0]), int(knob_c[1])), 32)
                lj = f_peq.render(lbl_j, True, (170, 180, 195)); tela.blit(lj, lj.get_rect(center=(base_c[0], base_c[1] + j_raio + 16)))

            if msg_st:
                linhas_m = quebrar_texto(msg_st, f_sub, view_w - 60)[:3]
                alt_m = 24 + 34 * len(linhas_m)
                cx_box = (W - view_w) // 2
                caixa_m = pygame.Rect(cx_box + 14, H - alt_m - 18, view_w - 28, alt_m)
                pygame.draw.rect(tela, (12, 14, 22), caixa_m, border_radius=12)
                pygame.draw.rect(tela, (235, 185, 50), caixa_m, 3, border_radius=12)
                for k_m, linha_m in enumerate(linhas_m):
                    ms_s = f_sub.render(linha_m, True, cor_mst)
                    tela.blit(ms_s, ms_s.get_rect(center=(caixa_m.centerx, caixa_m.top + 29 + 34 * k_m)))

            btn_fechar_eid = desenhar_eid_v4(tela, W, H, st["itens_objs"], idioma, T, f_txt, f_peq, banco_artes) if (eid_aberto and not pausado and not game_over) else None
            if quer_descer:
                quer_descer = False
                if not pausado and not game_over:
                    audio.tocar("porta")
                    andar += 1; save_atual["andar"] = andar; iniciar_andar(andar); estado = "TRANSICAO"
            for ev in eventos:
                if ev.type == pygame.MOUSEBUTTONDOWN:
                    if btn_fechar_eid and btn_fechar_eid.collidepoint(ev.pos): eid_aberto = False
                    elif btn_pausa.collidepoint(ev.pos) and not game_over: pausado = True; confirmando_reset = False; eid_aberto = False
                    elif btn_eid.collidepoint(ev.pos) and not game_over and not pausado: eid_aberto = not eid_aberto

            if game_over:
                ov = pygame.Surface((W, H), pygame.SRCALPHA); ov.fill((12, 8, 6, 225)); tela.blit(ov, (0, 0))
                perg = pygame.Rect(38, 120, LM - 76, 520)
                pygame.draw.rect(painel, (215, 188, 135), perg, border_radius=16); pygame.draw.rect(painel, (110, 72, 34), perg, 5, border_radius=16)
                go_t = f_sub.render(T["gameover"], True, (65, 25, 18)); painel.blit(go_t, go_t.get_rect(center=(LM // 2, perg.top + 38)))
                mp_lbl = f_peq.render(T["morto_por"], True, (90, 45, 25)); painel.blit(mp_lbl, mp_lbl.get_rect(center=(LM // 2, perg.top + 95)))
                i_ass = banco_artes["ini"].get(causa_morte_id) or banco_artes["boss"].get(causa_morte_id)
                est_ass = i_ass["est"] if i_ass else []
                sp_ass_raw = est_ass[0] if est_ass else sprites_ini.get(causa_morte_id, sprites_ini["chaos"])
                sp_assassino = pygame.transform.scale(sp_ass_raw, (72, 72))
                painel.blit(sp_assassino, sp_assassino.get_rect(center=(LM // 2, perg.top + 163)))
                nm_lbl = f_sub.render(causa_morte_nome, True, (150, 28, 28)); painel.blit(nm_lbl, nm_lbl.get_rect(center=(LM // 2, perg.top + 232)))
                st_lbl = f_txt.render(f"Andar/Floor: {andar}   |   Ouro/Gold: {st['ouro']}", True, (55, 35, 20)); painel.blit(st_lbl, st_lbl.get_rect(center=(LM // 2, perg.top + 275)))
                b_go = pygame.Rect(LM // 2 - 135, perg.bottom - 80, 270, 58); desenhar_botao(painel, b_go, T["sair_hub"], f_sub, (120, 45, 35), (65, 25, 18))

                for ev in no_painel(eventos):
                    if ev.type == pygame.MOUSEBUTTONDOWN and b_go.collidepoint(ev.pos):
                        save_atual["andar"] = 1; save_atual["runs"] = save_atual.get("runs", 1) + 1
                        salvar_estado_run_completo(False); game_over = False; estado = "HUB"
            elif pausado:
                overlay = pygame.Surface((W, H), pygame.SRCALPHA); overlay.fill((10, 12, 18, 210)); tela.blit(overlay, (0, 0))
                box_p = pygame.Rect(40, 200, LM - 80, 390)
                pygame.draw.rect(painel, (28, 32, 44), box_p, border_radius=14); pygame.draw.rect(painel, (235, 185, 50), box_p, 2, border_radius=14)
                tp_lbl = f_sub.render(T["pausa"], True, (245, 200, 65)); painel.blit(tp_lbl, tp_lbl.get_rect(center=(LM // 2, 235)))
                b_ret = pygame.Rect(65, 270, LM - 130, 58); b_res = pygame.Rect(65, 342, LM - 130, 58); b_hub = pygame.Rect(65, 414, LM - 130, 58)
                desenhar_botao(painel, b_ret, T["retomar"], f_sub, (40, 115, 70), (90, 210, 130))
                desenhar_botao(painel, b_res, T["reiniciar"], f_sub, (125, 45, 45), (220, 95, 95))
                desenhar_botao(painel, b_hub, T["sair_hub"], f_sub)
                for ev in no_painel(eventos):
                    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                        if b_ret.collidepoint(ev.pos): pausado = False
                        elif b_res.collidepoint(ev.pos):
                            save_atual["andar"] = 1; save_atual["runs"] = save_atual.get("runs", 1) + 1
                            salvar_estado_run_completo(False); pausado = False; estado = "HUB"
                        elif b_hub.collidepoint(ev.pos):
                            salvar_estado_run_completo(True); pausado = False; estado = "HUB"

        mostrar()
        if ticks_prontos == 0:
            etapa("pronto"); ticks_prontos = 1
        clock.tick(60)

main()
