[app]
title = O S (THE CHEST)
package.name = osthechest
package.domain = com.phant0mgames
source.dir = .
source.include_exts = py,png,jpg,jpeg,jog,wav,ogg,json,txt
source.exclude_dirs = .git,.github,receitas,.buildozer,bin,__pycache__
source.exclude_patterns = OS the chest.py,OS_thechest_COMPLETO*.py,extrair_assets.py,empacotar.py

version = 7.1.1

requirements = python3,pygame

orientation = landscape
fullscreen = 1

android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True
android.release_artifact = apk

# Versão fixa da ferramenta de Android: as mais novas quebram o pygame
p4a.branch = v2024.01.21
# Correções na montagem do pygame
p4a.local_recipes = ./receitas

[buildozer]
log_level = 2
warn_on_root = 1
