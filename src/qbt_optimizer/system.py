"""Détection OS, vérification processus, port, CPU."""

import os
import platform
import random
import subprocess
import sys
from pathlib import Path

from .display import err, ok, title, warn

# Noms de processus possibles (GUI et version serveur sans interface)
PROCESS_NAMES = ("qbittorrent", "qbittorrent-nox")


def _confirm_closed_manually():
    warn("Impossible de vérifier les processus.")
    try:
        input("  Assure-toi que qBittorrent est fermé, puis appuie sur Entrée...")
    except EOFError:
        err("Pas de terminal interactif : impossible de confirmer. Abandon.")
        sys.exit(1)


def is_qbittorrent_running():
    """True / False, ou None si la vérification est impossible."""
    try:
        if platform.system() == "Windows":
            result = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0:
                return None
            images = {
                line.split(",", 1)[0].strip('"').lower()
                for line in result.stdout.splitlines()
                if line
            }
            return any(f"{name}.exe" in images for name in PROCESS_NAMES)

        for name in PROCESS_NAMES:
            result = subprocess.run(
                ["pgrep", "-x", name],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                return True
            if result.returncode != 1:  # 1 = aucun processus, autre = erreur
                return None
        return False
    except (OSError, subprocess.SubprocessError):
        return None


def check_qbittorrent_not_running():
    """Arrête le script si qBittorrent tourne (il écraserait la config en quittant)."""
    title("Vérification que qBittorrent est fermé")

    running = is_qbittorrent_running()
    if running:
        err("qBittorrent est en cours d'exécution !")
        err("Ferme-le complètement (y compris l'icône de la zone de notification), puis relance.")
        sys.exit(1)
    if running is None:
        _confirm_closed_manually()

    ok("qBittorrent n'est pas en cours d'exécution.")


def generate_port():
    """Port aléatoire dans la plage dynamique/privée (49152-65535)."""
    return random.randint(49152, 65535)


def get_async_io_threads():
    """Threads I/O async : 2 par thread CPU, entre 4 et 32 (qBittorrent : 10 par défaut)."""
    cpu_count = os.cpu_count() or 4
    return max(4, min(cpu_count * 2, 32))


def get_config_paths():
    """Retourne la liste des chemins possibles du fichier de config selon l'OS."""
    paths = []
    system = platform.system()
    home = Path.home()

    if system == "Windows":
        appdata = os.environ.get("APPDATA", "")
        if appdata:
            paths.append(os.path.join(appdata, "qBittorrent", "qBittorrent.ini"))
    elif system == "Darwin":
        paths.append(str(home / ".config" / "qBittorrent" / "qBittorrent.ini"))
        paths.append(str(home / "Library" / "Preferences" / "qBittorrent" / "qBittorrent.ini"))
    else:
        xdg = os.environ.get("XDG_CONFIG_HOME") or str(home / ".config")
        paths.append(os.path.join(xdg, "qBittorrent", "qBittorrent.conf"))
        # Flatpak
        paths.append(
            str(
                home
                / ".var"
                / "app"
                / "org.qbittorrent.qBittorrent"
                / "config"
                / "qBittorrent"
                / "qBittorrent.conf"
            )
        )

    return paths
