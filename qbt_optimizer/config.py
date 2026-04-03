"""Lecture, écriture et backup du fichier qBittorrent.ini."""

import configparser
import os
import shutil
from datetime import datetime

from .display import ok, warn, err, info, title
from .system import get_config_paths


def find_config():
    """Trouve le fichier de configuration qBittorrent.

    Returns:
        str: Chemin absolu du fichier .ini trouvé.
    """
    title("Localisation du fichier de configuration")

    for path in get_config_paths():
        if os.path.exists(path):
            ok(f"Fichier trouvé : {path}")
            return path

    # Pas trouvé automatiquement → demander
    warn("Fichier de configuration non trouvé automatiquement.")
    print()
    print("  Ouvre qBittorrent une fois, ferme-le, puis relance ce script.")
    print("  Ou entre le chemin complet manuellement :")
    print()

    while True:
        custom_path = input("  Chemin du fichier : ").strip().strip('"')
        if os.path.exists(custom_path):
            ok(f"Fichier trouvé : {custom_path}")
            return custom_path
        err(f"Fichier non trouvé : {custom_path}")


def backup(config_path):
    """Crée une sauvegarde horodatée du fichier de config.

    Returns:
        str: Chemin du fichier de sauvegarde.
    """
    title("Sauvegarde du fichier original")

    timestamp = datetime.now().strftime("%Y-%m-%d_%Hh%M")
    backup_path = f"{config_path}.backup_{timestamp}"

    shutil.copy2(config_path, backup_path)
    ok(f"Sauvegarde créée : {backup_path}")
    info("Pour revenir en arrière, renomme cette sauvegarde pour remplacer le fichier actuel.")

    return backup_path


def read(config_path):
    """Lit le fichier .ini et retourne un objet RawConfigParser."""
    config = configparser.RawConfigParser()
    config.optionxform = str  # Préserver la casse des clés
    config.read(config_path, encoding="utf-8")
    return config


def apply(config, preferences_settings, bittorrent_settings):
    """Applique les settings aux bonnes sections du config.

    Args:
        config: RawConfigParser chargé.
        preferences_settings: dict de clé→valeur pour la section [Preferences].
        bittorrent_settings: dict de clé→valeur pour la section [BitTorrent].

    Returns:
        list: Liste de tuples (group, key, old_value, new_value) pour le résumé.
    """
    changes = []

    for section in ["Preferences", "BitTorrent"]:
        if not config.has_section(section):
            config.add_section(section)

    # Section [Preferences]
    for key, value in preferences_settings.items():
        old = config.get("Preferences", key, fallback="<non défini>")
        config.set("Preferences", key, value)
        changes.append(("Preferences", key.split("\\")[-1], old, value))

    # Section [BitTorrent]
    for key, value in bittorrent_settings.items():
        old = config.get("BitTorrent", key, fallback="<non défini>")
        config.set("BitTorrent", key, value)
        if "AdditionalTrackers" in key:
            tracker_count = len(value.strip().splitlines()) if value.strip() else 0
            changes.append(("BitTorrent", "AdditionalTrackers",
                            old[:30] + "..." if len(str(old)) > 30 else old,
                            f"{tracker_count} trackers ajoutés"))
        else:
            changes.append(("BitTorrent", key.split("\\")[-1], old, value))

    return changes


def write(config, config_path):
    """Écrit le config modifié dans le fichier."""
    with open(config_path, "w", encoding="utf-8") as f:
        config.write(f, space_around_delimiters=True)

    ok(f"Configuration écrite dans : {config_path}")
