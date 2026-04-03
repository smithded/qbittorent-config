"""Détection OS, vérification processus, port, CPU."""

import os
import platform
import random
import subprocess
import sys

from .display import ok, warn, err, title


def check_qbittorrent_not_running():
    """Vérifie que qBittorrent n'est pas en cours d'exécution."""
    title("Vérification que qBittorrent est fermé")

    if platform.system() == "Windows":
        try:
            result = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq qbittorrent.exe"],
                capture_output=True, text=True, timeout=10,
            )
            if "qbittorrent.exe" in result.stdout.lower():
                err("qBittorrent est en cours d'exécution !")
                err("Ferme-le complètement (vérifie la barre de tâches en bas à droite)")
                sys.exit(1)
        except Exception:
            warn("Impossible de vérifier les processus.")
            input("  Assure-toi que qBittorrent est fermé, puis appuie sur Entrée...")
    else:
        try:
            result = subprocess.run(
                ["pgrep", "-x", "qbittorrent"],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode == 0:
                err("qBittorrent est en cours d'exécution !")
                err("Ferme-le puis relance ce script.")
                sys.exit(1)
        except Exception:
            warn("Impossible de vérifier les processus.")
            input("  Assure-toi que qBittorrent est fermé, puis appuie sur Entrée...")

    ok("qBittorrent n'est pas en cours d'exécution.")


def generate_port():
    """Port aléatoire dans la plage dynamique/privée (49152-65535)."""
    return random.randint(49160, 65534)


def get_async_io_threads():
    """Nombre optimal de threads I/O async (4x CPU threads, max 64)."""
    cpu_count = os.cpu_count() or 4
    return min(cpu_count * 4, 64)


def get_config_paths():
    """Retourne la liste des chemins possibles du fichier .ini selon l'OS."""
    from pathlib import Path

    paths = []
    system = platform.system()

    if system == "Windows":
        appdata = os.environ.get("APPDATA", "")
        if appdata:
            paths.append(os.path.join(appdata, "qBittorrent", "qBittorrent.ini"))
        localappdata = os.environ.get("LOCALAPPDATA", "")
        if localappdata:
            paths.append(os.path.join(localappdata, "qBittorrent", "qBittorrent.ini"))
    elif system == "Darwin":
        home = Path.home()
        paths.append(str(home / "Library" / "Preferences" / "qBittorrent" / "qBittorrent.ini"))
        paths.append(str(home / ".config" / "qBittorrent" / "qBittorrent.conf"))
    else:
        home = Path.home()
        paths.append(str(home / ".config" / "qBittorrent" / "qBittorrent.conf"))
        paths.append(str(home / ".local" / "share" / "qBittorrent" / "qBittorrent.conf"))

    return paths
