"""Lecture, écriture et backup du fichier qBittorrent.ini (format QSettings)."""

import configparser
import os
import shutil
import sys
from datetime import datetime

from .display import err, info, ok, title, warn
from .settings import LEGACY_ALIASES
from .system import get_config_paths

UNSET = "<non défini>"


def find_config():
    """Trouve le fichier de configuration qBittorrent.

    Returns:
        str: Chemin du fichier trouvé.
    """
    title("Localisation du fichier de configuration")

    for path in get_config_paths():
        if os.path.isfile(path):
            ok(f"Fichier trouvé : {path}")
            return path

    warn("Fichier de configuration non trouvé automatiquement.")
    print()
    print("  Ouvre qBittorrent une fois, ferme-le, puis relance ce script.")
    print("  Ou entre le chemin complet manuellement (Ctrl+C pour quitter) :")
    print()

    while True:
        try:
            custom_path = input("  Chemin du fichier : ").strip().strip('"')
        except EOFError:
            err("Aucune entrée disponible. Utilise --config pour donner le chemin.")
            sys.exit(1)
        if os.path.isfile(custom_path):
            ok(f"Fichier trouvé : {custom_path}")
            return custom_path
        err(f"Fichier non trouvé : {custom_path}")


def backup(config_path):
    """Crée une sauvegarde horodatée du fichier de config, sans jamais en écraser une.

    Returns:
        str: Chemin du fichier de sauvegarde.
    """
    title("Sauvegarde du fichier original")

    timestamp = datetime.now().strftime("%Y-%m-%d_%Hh%Mm%Ss")
    backup_path = f"{config_path}.backup_{timestamp}"
    n = 1
    while os.path.exists(backup_path):
        n += 1
        backup_path = f"{config_path}.backup_{timestamp}_{n}"

    shutil.copy2(config_path, backup_path)
    ok(f"Sauvegarde créée : {backup_path}")
    info("Pour revenir en arrière : ferme qBittorrent et remplace le fichier par cette sauvegarde.")

    return backup_path


def _new_parser():
    # Format QSettings : seul "=" sépare clé et valeur (une clé peut contenir ":"),
    # pas d'interpolation, et les doublons ne doivent pas faire planter la lecture.
    config = configparser.RawConfigParser(
        delimiters=("=",),
        strict=False,
        empty_lines_in_values=False,
    )
    config.optionxform = str  # Préserver la casse des clés
    return config


def read(config_path):
    """Lit le fichier .ini et retourne un objet RawConfigParser.

    Lève OSError si le fichier est illisible (configparser.read() l'ignorerait).
    """
    config = _new_parser()
    with open(config_path, encoding="utf-8-sig") as f:
        config.read_file(f, source=config_path)
    return config


def get(config, section, key, default=None):
    """Lecture d'une clé, None/default si absente."""
    return config.get(section, key, fallback=default)


def _summary_value(key, value):
    if value is None:
        return UNSET
    if key.endswith("AdditionalTrackers"):
        count = len([t for t in value.split("\\n") if t.strip()])
        return f"{count} trackers"
    return value


def apply(config, settings):
    """Applique les settings ({section: {clé: valeur}}) au config.

    Les anciennes clés (LEGACY_ALIASES) ne sont mises à jour que si elles
    existent déjà dans le fichier.

    Returns:
        list: Tuples (section, key, old_value, new_value) pour le résumé.
    """
    changes = []

    for section, values in settings.items():
        if not config.has_section(section):
            config.add_section(section)
        for key, value in values.items():
            if "\n" in value or "\r" in value:
                raise ValueError(f"Valeur multi-ligne interdite pour {section}\\{key}")
            old = get(config, section, key)
            config.set(section, key, value)
            changes.append((section, key, _summary_value(key, old), _summary_value(key, value)))

    for (section, key), (new_section, new_key, transform) in LEGACY_ALIASES.items():
        if not config.has_option(section, key):
            continue
        new_value = settings.get(new_section, {}).get(new_key)
        if new_value is None:
            continue
        if transform:
            new_value = transform(new_value)
        old = get(config, section, key)
        config.set(section, key, new_value)
        changes.append((section, f"{key} (ancienne clé)", old, new_value))

    return changes


def write(config, config_path):
    """Écrit le config de façon atomique (fichier temporaire puis remplacement)."""
    tmp_path = f"{config_path}.tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            config.write(f, space_around_delimiters=False)
        os.replace(tmp_path, config_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    ok(f"Configuration écrite dans : {config_path}")
