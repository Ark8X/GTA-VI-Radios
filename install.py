"""
install.py — Installe GTA VI Spotify Radio sur un nouveau PC :
  1. Installe les dépendances Python (requirements.txt)
  2. Copie et applique l'extension Spicetify si Spicetify est installé
  3. Crée les raccourcis Menu Démarrer et Démarrage automatique Windows
  4. Lance l'application

Exécuter une seule fois : python install.py
Désinstaller les raccourcis : python install.py --uninstall
"""

import os
import shutil
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
APP_NAME = "GTA VI Spotify Radio"
MAIN_SCRIPT = os.path.join(SCRIPT_DIR, "main.py")
ICON_PATH = os.path.join(SCRIPT_DIR, "assets", "app_icon.ico")
REQ_PATH = os.path.join(SCRIPT_DIR, "requirements.txt")
EXT_SRC = os.path.join(SCRIPT_DIR, "spicetify", "gta6_radio_bridge.js")
PYTHONW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")

START_MENU = os.path.join(
    os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs"
)
STARTUP_DIR = os.path.join(START_MENU, "Startup")

LNK_START_MENU = os.path.join(START_MENU, f"{APP_NAME}.lnk")
LNK_STARTUP = os.path.join(STARTUP_DIR, f"{APP_NAME}.lnk")


def install_requirements() -> None:
    if os.path.exists(REQ_PATH):
        print("→ Installation des dépendances Python…")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", REQ_PATH])


def setup_spicetify_extension() -> None:
    spicetify_exe = shutil.which("spicetify") or os.path.join(
        os.environ.get("LOCALAPPDATA", ""), "spicetify", "spicetify.exe"
    )
    if not os.path.exists(spicetify_exe):
        print("ℹ Spicetify non détecté (mode fallback actif). Consulte le README.md pour l'activer sans flash.")
        return

    ext_dir = os.path.join(os.environ.get("APPDATA", ""), "spicetify", "Extensions")
    os.makedirs(ext_dir, exist_ok=True)
    shutil.copy2(EXT_SRC, os.path.join(ext_dir, "gta6_radio_bridge.js"))

    print("→ Configuration de l'extension Spicetify…")
    subprocess.run([spicetify_exe, "config", "extensions", "gta6_radio_bridge.js"], check=False)
    subprocess.run([spicetify_exe, "apply"], check=False)


def create_shortcut(lnk_path: str, target: str, args: str, icon: str, description: str) -> None:
    try:
        import comtypes.client
        shell = comtypes.client.CreateObject("WScript.Shell")
        sc = shell.CreateShortcut(lnk_path)
        sc.TargetPath = target
        sc.Arguments = args
        sc.WorkingDirectory = SCRIPT_DIR
        sc.Description = description
        if icon and os.path.exists(icon):
            sc.IconLocation = icon
        sc.WindowStyle = 7
        sc.Save()
        return
    except Exception:
        pass

    ps = (
        f"$ws = New-Object -ComObject WScript.Shell; "
        f"$sc = $ws.CreateShortcut('{lnk_path}'); "
        f"$sc.TargetPath = '{target}'; "
        f"$sc.Arguments = '{args}'; "
        f"$sc.WorkingDirectory = '{SCRIPT_DIR}'; "
        f"$sc.WindowStyle = 7; "
        f"$sc.Description = '{description}'; "
    )
    if icon and os.path.exists(icon):
        ps += f"$sc.IconLocation = '{icon}'; "
    ps += "$sc.Save()"
    os.system(f'powershell -Command "{ps}"')


def install() -> None:
    install_requirements()
    setup_spicetify_extension()

    pythonw = PYTHONW if os.path.exists(PYTHONW) else sys.executable
    args = f'"{MAIN_SCRIPT}"'

    print("→ Création du raccourci Menu Démarrer…")
    create_shortcut(LNK_START_MENU, pythonw, args, ICON_PATH, APP_NAME)

    print("→ Création du raccourci Démarrage automatique…")
    create_shortcut(LNK_STARTUP, pythonw, args, ICON_PATH, APP_NAME)

    print("\n✅ Installation terminée !")
    print(f"   • Menu Démarrer  : {LNK_START_MENU}")
    print(f"   • Démarrage auto : {LNK_STARTUP}")
    print("\n→ Lancement de l'application…")
    os.startfile(LNK_START_MENU)


def uninstall() -> None:
    for lnk in (LNK_START_MENU, LNK_STARTUP):
        if os.path.exists(lnk):
            os.remove(lnk)
            print(f"Supprimé : {lnk}")


if __name__ == "__main__":
    if "--uninstall" in sys.argv:
        uninstall()
    else:
        install()
