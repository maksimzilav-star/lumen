"""Логика лаунчера Lumen: установка игры и мода, вход, запуск."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
import uuid
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import minecraft_launcher_lib as mll

MC = "1.21.11"
LOADER = "0.18.1"
FABRIC_API = "0.141.3+1.21.11"
PORT = 8912
REDIRECT = f"http://localhost:{PORT}/callback"

HOME = Path(os.environ.get("APPDATA") or Path.home()) / ".lumen"
GAME = HOME / "game"
SETTINGS = HOME / "settings.json"


def load_settings():
    try:
        return json.loads(SETTINGS.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def save_settings(data):
    HOME.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(data, indent=2), "utf-8")


def bundled_mod():
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    jar = base / "lumen.jar"
    if not jar.exists():
        raise RuntimeError(f"Не найден мод: {jar}. Соберите лаунчер через GitHub Actions.")
    return jar


def download_fabric_api(mods):
    target = mods / f"fabric-api-{FABRIC_API}.jar"
    if target.exists():
        return
    url = "https://api.modrinth.com/v2/project/fabric-api/version/" + urllib.parse.quote(FABRIC_API)
    headers = {"User-Agent": "LumenLauncher/0.1"}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        file = json.load(r)["files"][0]
    with urllib.request.urlopen(urllib.request.Request(file["url"], headers=headers), timeout=120) as r:
        data = r.read()
    if hashlib.sha512(data).hexdigest() != file["hashes"]["sha512"]:
        raise RuntimeError("Fabric API скачался с ошибкой, попробуйте ещё раз.")
    target.write_bytes(data)


def install(minecraft_dir, status):
    """Ставит Minecraft, Java, Fabric и моды. Возвращает id версии Fabric."""
    callback = {"setStatus": status}
    Path(minecraft_dir).mkdir(parents=True, exist_ok=True)
    status("Скачиваю Minecraft и Java…")
    mll.install.install_minecraft_version(MC, str(minecraft_dir), callback=callback)
    java = mll.runtime.get_executable_path("java-runtime-delta", str(minecraft_dir))
    status("Устанавливаю Fabric…")
    fabric = mll.mod_loader.get_mod_loader("fabric")
    version = fabric.install(MC, str(minecraft_dir), loader_version=LOADER, callback=callback, java=java)
    status("Устанавливаю моды…")
    mods = GAME / "mods"
    mods.mkdir(parents=True, exist_ok=True)
    download_fabric_api(mods)
    shutil.copyfile(bundled_mod(), mods / "lumen.jar")
    return version


def browser_login(client_id):
    """Вход через официальную страницу Microsoft в браузере."""
    url, state, verifier = mll.microsoft_account.get_secure_login_data(client_id, REDIRECT)
    result = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if not self.path.startswith("/callback"):
                self.send_error(404)
                return
            result["url"] = f"http://localhost:{PORT}{self.path}"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("Готово, вернитесь в лаунчер.".encode())

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", PORT), Handler) as server:
        server.timeout = 1
        webbrowser.open(url)
        for _ in range(300):
            server.handle_request()
            if result:
                break
    if not result:
        raise RuntimeError("Вход не завершён за 5 минут.")
    code = mll.microsoft_account.parse_auth_code_url(result["url"], state)
    return mll.microsoft_account.complete_login(client_id, None, REDIRECT, code, verifier)


NICK = re.compile(r"[A-Za-z0-9_]{3,16}")


def valid_nick(nick):
    return bool(NICK.fullmatch(nick))


def offline_uuid(nick):
    """UUID, который Minecraft даёт нику в офлайн-режиме."""
    digest = hashlib.md5(f"OfflinePlayer:{nick}".encode()).digest()
    return str(uuid.UUID(bytes=digest, version=3))


def login(client_id, account_id=None):
    """Вход в сохранённый аккаунт или, если account_id не задан, в новый."""
    settings = load_settings()
    accounts = settings.get("accounts", [])
    saved = next((a for a in accounts if a["id"] == account_id), None)
    account = None
    if saved:
        try:
            account = mll.microsoft_account.complete_refresh(
                client_id, None, REDIRECT, saved["refresh_token"])
        except mll.exceptions.InvalidRefreshToken:
            pass
    if account is None:
        account = browser_login(client_id)
    if "name" not in account or "id" not in account:
        raise RuntimeError("На этом аккаунте нет Minecraft: Java Edition.")
    accounts = [a for a in accounts if a["id"] not in (account["id"], account_id)]
    accounts.append({"id": account["id"], "name": account["name"],
                     "refresh_token": account["refresh_token"]})
    settings.update(accounts=accounts, account=account["id"])
    save_settings(settings)
    return account


def play(settings, status, started=lambda: None):
    """Прямой запуск из лаунчера (нужен одобренный Azure Client ID)."""
    nick = settings.get("nick", "")
    if nick and not valid_nick(nick):
        raise RuntimeError("Ник: 3–16 символов, латиница, цифры и _")
    status("Проверяю аккаунт Microsoft…")
    # Вход нужен и для своего ника: так проверяется, что игра куплена.
    account = login(settings["client_id"], settings.get("account"))
    version = install(GAME, status)
    options = {
        "username": nick or account["name"],
        "uuid": offline_uuid(nick) if nick else account["id"],
        "token": "0" if nick else account["access_token"],
        "gameDirectory": str(GAME),
        "jvmArguments": [f"-Xmx{settings['ram']}G", *settings.get("jvm", "").split()],
        "launcherName": "Lumen",
        "launcherVersion": "0.2",
        "customResolution": True,
        "resolutionWidth": str(settings.get("width", 1280)),
        "resolutionHeight": str(settings.get("height", 720)),
    }
    if settings.get("server"):
        options["quickPlayMultiplayer"] = settings["server"]
    command = mll.command.get_minecraft_command(version, str(GAME), options)
    if settings.get("fullscreen"):
        command.append("--fullscreen")
    status("Игра запущена")
    with open(HOME / "game.log", "w", encoding="utf-8") as log:
        process = subprocess.Popen(command, cwd=GAME, stdout=log, stderr=subprocess.STDOUT,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    started()
    code = process.wait()
    if code != 0:
        raise RuntimeError(f"Игра закрылась с ошибкой {code}. Подробности: {HOME / 'game.log'}")
    status("Готово к запуску")


def add_official_profile(ram_gb, status):
    """Без Client ID: ставит профиль Lumen в официальный лаунчер."""
    official = Path(mll.utils.get_minecraft_directory())
    profiles_file = official / "launcher_profiles.json"
    if not profiles_file.exists():
        raise RuntimeError("Сначала установите и один раз откройте официальный Minecraft Launcher.")
    version = install(official, status)
    shutil.copyfile(profiles_file, profiles_file.with_suffix(".json.lumen-backup"))
    data = json.loads(profiles_file.read_text("utf-8"))
    now = datetime.now(timezone.utc).isoformat()
    data.setdefault("profiles", {})["lumen"] = {
        "name": "Lumen", "type": "custom", "created": now, "lastUsed": now,
        "lastVersionId": version, "gameDir": str(GAME),
        "javaArgs": f"-Xmx{ram_gb}G", "icon": "Diamond_Block",
    }
    profiles_file.write_text(json.dumps(data, indent=2), "utf-8")
    status("Готово: откройте Minecraft Launcher и выберите профиль Lumen")
