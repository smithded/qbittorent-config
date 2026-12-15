"""Gestion intelligente des trackers publics.

Sources (par ordre de priorité) :
  1. XIU2/TrackersListCollection — agrège plusieurs sources, validé quotidiennement
  2. newTrackon — monitoring live de l'uptime des trackers
  3. Liste statique en fallback si aucun fetch ne fonctionne
"""

import requests

from .display import info, ok, title, warn

# URLs des sources de trackers, par ordre de qualité
TRACKER_SOURCES = [
    {
        "name": "XIU2/TrackersListCollection (best)",
        "url": "https://cf.trackerslist.com/best.txt",
    },
    {
        "name": "newTrackon (stable, >95% uptime)",
        "url": "https://newtrackon.com/api/stable",
    },
    {
        "name": "XIU2/TrackersListCollection (all)",
        "url": "https://cf.trackerslist.com/all.txt",
    },
    {
        "name": "ngosang/trackerslist (fallback)",
        "url": "https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_best.txt",
    },
]

# Fallback en dur — utilisé uniquement si TOUTES les sources en ligne échouent
FALLBACK_TRACKERS = [
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.demonii.com:1337/announce",
    "udp://open.tracker.cl:1337/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://open.stealth.si:80/announce",
    "udp://explodie.org:6969/announce",
    "udp://exodus.desync.com:6969/announce",
    "udp://tracker.tryhackx.org:6969/announce",
    "udp://tracker.srv00.com:6969/announce",
    "udp://tracker.dler.org:6969/announce",
]


VALID_SCHEMES = ("udp://", "http://", "https://", "wss://")


def _parse_tracker_list(text):
    """Parse un texte brut en liste de trackers valides, sans doublons."""
    trackers = []
    seen = set()
    for line in text.strip().splitlines():
        line = line.strip()
        if line.startswith(VALID_SCHEMES) and line not in seen and "\\" not in line:
            seen.add(line)
            trackers.append(line)
    return trackers


def _fetch_from_url(url, timeout=10):
    """Tente de récupérer les trackers depuis une URL."""
    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
    except requests.RequestException as e:
        warn(f"Échec : {e.__class__.__name__}")
        return []
    return _parse_tracker_list(resp.text)


def fetch_trackers(min_trackers=10):
    """Récupère les meilleurs trackers publics.

    Essaie chaque source dans l'ordre. Dès qu'une source retourne
    suffisamment de trackers, on s'arrête. Si toutes échouent,
    utilise la liste statique en fallback.

    Returns:
        list[str]: Liste de trackers (URLs d'announce).
    """
    title("Récupération des trackers publics")

    for source in TRACKER_SOURCES:
        info(f"Tentative : {source['name']}...")
        trackers = _fetch_from_url(source["url"])

        if len(trackers) >= min_trackers:
            ok(f"{len(trackers)} trackers récupérés depuis {source['name']}")
            return trackers

        if trackers:
            warn(
                f"Seulement {len(trackers)} trackers depuis {source['name']}, "
                "on essaie la source suivante..."
            )

    # Aucune source en ligne n'a fonctionné
    warn("Aucune source en ligne disponible. Utilisation de la liste de secours.")
    ok(f"{len(FALLBACK_TRACKERS)} trackers (liste intégrée)")
    return list(FALLBACK_TRACKERS)


def format_for_qbittorrent(trackers):
    """Formate la liste pour le champ AdditionalTrackers de qBittorrent.

    QSettings stocke les retours à la ligne sous forme échappée : la valeur
    tient sur UNE ligne, séparateurs = les deux caractères « \\ » et « n ».
    """
    return "\\n".join(trackers)
