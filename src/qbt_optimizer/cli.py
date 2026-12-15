"""Point d'entrée CLI — argparse + orchestration de tous les modules."""

import argparse
import configparser
import math
import os
import sys

from . import __version__
from .config import apply, backup, find_config, get, read, write
from .display import banner, err, info, ok, show_summary, title
from .settings import build_settings, is_valid_port
from .speedtest import compute_upload_limit, measure_upload
from .system import check_qbittorrent_not_running, generate_port, get_async_io_threads
from .trackers import fetch_trackers, format_for_qbittorrent


def _positive_float(value):
    try:
        number = float(value.replace(",", "."))
    except ValueError:
        raise argparse.ArgumentTypeError(f"nombre invalide : {value!r}") from None
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("doit être un nombre strictement positif")
    return number


def _port(value):
    if not is_valid_port(value):
        raise argparse.ArgumentTypeError("le port doit être un entier entre 1024 et 65535")
    return int(value)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Optimise automatiquement la configuration de qBittorrent.",
    )
    parser.add_argument(
        "--upload",
        type=_positive_float,
        default=None,
        metavar="MBPS",
        help="Vitesse d'upload en Mbps (saute le speedtest automatique)",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Chemin du fichier qBittorrent.ini (saute la détection auto)",
    )
    parser.add_argument(
        "--port",
        type=_port,
        default=None,
        help="Port d'écoute à utiliser (par défaut : on garde le port actuel)",
    )
    parser.add_argument(
        "--new-port",
        action="store_true",
        help="Tire un nouveau port aléatoire au lieu de garder le port actuel",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Affiche les changements sans écrire le fichier",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"qbt-optimizer {__version__}",
    )
    return parser.parse_args(argv)


def _resolve_config_path(arg_path):
    if not arg_path:
        return find_config()
    title("Fichier de configuration (fourni en argument)")
    if not os.path.isfile(arg_path):
        err(f"Fichier non trouvé : {arg_path}")
        sys.exit(1)
    ok(f"Fichier : {arg_path}")
    return arg_path


def _choose_port(args, config):
    """Garde le port existant : le changer casse les redirections faites dans le routeur."""
    if args.port:
        return args.port
    current = get(config, "BitTorrent", "Session\\Port") or get(
        config, "Preferences", "Connection\\PortRangeMin"
    )
    if not args.new_port and is_valid_port(current) and int(current) != 6881:
        info(f"Port actuel conservé : {current} (--new-port pour en tirer un autre)")
        return int(current)
    port = generate_port()
    info(f"Nouveau port : {port}")
    return port


def run(args):
    banner()

    if args.dry_run:
        info("Mode simulation : aucun fichier ne sera modifié.")
    else:
        # 1. qBittorrent réécrit sa config en quittant : il doit être fermé.
        check_qbittorrent_not_running()

    # 2. Fichier de config (lu tôt pour détecter un fichier invalide avant le speedtest)
    config_path = _resolve_config_path(args.config)
    try:
        config = read(config_path)
    except (OSError, UnicodeDecodeError, configparser.Error) as e:
        err(f"Impossible de lire {config_path} : {e}")
        return 1

    # 3. Vitesse d'upload
    if args.upload:
        title("Vitesse d'upload (fournie en argument)")
        speed_mbps = args.upload
        upload_limit = compute_upload_limit(speed_mbps)
        info(f"Upload : {speed_mbps} Mbps → limite : {upload_limit} KiB/s")
    else:
        speed_mbps, upload_limit = measure_upload()

    # 4. Trackers
    trackers = fetch_trackers()
    tracker_str = format_for_qbittorrent(trackers)

    # 5. Construire et appliquer les settings
    title("Application des paramètres")
    port = _choose_port(args, config)
    settings = build_settings(upload_limit, port, tracker_str, get_async_io_threads())
    changes = apply(config, settings)

    if args.dry_run:
        show_summary(changes, port, dry_run=True)
        print()
        info("Simulation terminée. Relance sans --dry-run pour appliquer.")
        return 0

    # 6. Sauvegarde puis écriture (re-vérifie que qBittorrent n'a pas été relancé)
    check_qbittorrent_not_running()
    backup(config_path)
    write(config, config_path)

    show_summary(changes, port)
    print()
    ok("Terminé ! Lance qBittorrent et profite.")
    print()
    return 0


def main(argv=None):
    args = parse_args(argv)
    try:
        sys.exit(run(args))
    except KeyboardInterrupt:
        print()
        err("Interrompu.")
        sys.exit(130)
