"""Point d'entrée CLI — argparse + orchestration de tous les modules."""

import argparse

from . import __version__
from .display import banner, ok, show_summary, title
from .system import check_qbittorrent_not_running, generate_port, get_async_io_threads
from .speedtest import measure_upload
from .trackers import fetch_trackers, format_for_qbittorrent
from .config import find_config, backup, read, apply, write
from .settings import (
    build_connection_settings,
    build_download_settings,
    build_general_settings,
    build_bittorrent_settings,
)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Optimise automatiquement la configuration de qBittorrent.",
    )
    parser.add_argument(
        "--upload", type=float, default=None,
        help="Vitesse d'upload en Mbps (skip le speedtest automatique)",
    )
    parser.add_argument(
        "--config", type=str, default=None,
        help="Chemin du fichier qBittorrent.ini (skip la détection auto)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Affiche les changements sans écrire le fichier",
    )
    parser.add_argument(
        "--version", action="version",
        version=f"qbt-optimizer {__version__}",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    banner()

    # 1. Vérifier que qBittorrent est fermé
    check_qbittorrent_not_running()

    # 2. Mesurer la vitesse d'upload
    if args.upload:
        from .speedtest import compute_upload_limit, mbps_to_kibs
        from .display import info
        title("Vitesse d'upload (fournie en argument)")
        speed_mbps = args.upload
        upload_limit = compute_upload_limit(speed_mbps)
        info(f"Upload : {speed_mbps} Mbps → limite : {upload_limit} KiB/s")
    else:
        speed_mbps, upload_limit = measure_upload()

    # 3. Trouver le fichier de config
    if args.config:
        import os
        from .display import info
        title("Fichier de configuration (fourni en argument)")
        if not os.path.exists(args.config):
            from .display import err
            err(f"Fichier non trouvé : {args.config}")
            return
        config_path = args.config
        ok(f"Fichier : {config_path}")
    else:
        config_path = find_config()

    # 4. Backup
    if not args.dry_run:
        backup(config_path)

    # 5. Récupérer les trackers
    trackers = fetch_trackers()
    tracker_str = format_for_qbittorrent(trackers)

    # 6. Construire les settings
    port = generate_port()
    async_io = get_async_io_threads()

    preferences = {}
    preferences.update(build_connection_settings(upload_limit, port))
    preferences.update(build_download_settings())
    preferences.update(build_general_settings())

    bittorrent = build_bittorrent_settings(tracker_str, async_io)

    # 7. Appliquer
    config = read(config_path)
    changes = apply(config, preferences, bittorrent)

    if args.dry_run:
        title("MODE DRY-RUN — aucune modification écrite")
    else:
        write(config, config_path)

    # 8. Résumé
    show_summary(changes, port)

    if not args.dry_run:
        print()
        ok("Terminé ! Lance qBittorrent et profite.")
        print()
