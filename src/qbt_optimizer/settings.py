"""Définition des paramètres optimaux qBittorrent.

Module pur — pas d'I/O, pas de side effects.
Prend des valeurs en entrée, retourne des dictionnaires de settings.

Les clés ciblent qBittorrent 4.4+ (format QSettings) :
  - [BitTorrent]  Session\\...      → réglages libtorrent
  - [Network]     PortForwardingEnabled
  - [Preferences] General\\...      → réglages de l'interface
"""

PORT_MIN = 1024
PORT_MAX = 65535


def is_valid_port(value):
    """True si value est un port TCP/UDP utilisable (hors ports réservés)."""
    try:
        port = int(value)
    except (TypeError, ValueError):
        return False
    return PORT_MIN <= port <= PORT_MAX


def build_settings(upload_limit_kibs, port, tracker_list_str, async_io_threads):
    """Retourne {section: {clé: valeur}} à écrire dans qBittorrent.ini."""
    return {
        "BitTorrent": {
            # Connexion
            "Session\\Port": str(port),
            "Session\\GlobalUPSpeedLimit": str(upload_limit_kibs),  # KiB/s
            "Session\\GlobalDLSpeedLimit": "0",
            "Session\\MaxConnections": "250",
            "Session\\MaxConnectionsPerTorrent": "80",
            "Session\\MaxUploads": "-1",
            "Session\\MaxUploadsPerTorrent": "4",
            # Protocole
            "Session\\Encryption": "0",  # 0 = préférer, 1 = forcer, 2 = désactiver
            "Session\\DHTEnabled": "true",
            "Session\\PeXEnabled": "true",
            "Session\\LSDEnabled": "true",
            "Session\\BTProtocol": "Both",  # TCP + uTP
            "Session\\uTPMixedMode": "TCP",
            "Session\\MultiConnectionsPerIp": "false",
            "Session\\ValidateHTTPSTrackerCertificate": "true",
            "Session\\ChokingAlgorithm": "FixedSlots",
            "Session\\SeedChokingAlgorithm": "FastestUpload",
            # File d'attente
            "Session\\MaxActiveDownloads": "3",
            "Session\\MaxActiveUploads": "5",
            "Session\\MaxActiveTorrents": "8",
            "Session\\IgnoreSlowTorrentsForQueueing": "true",
            "Session\\SlowTorrentsDownloadRate": "6",
            "Session\\SlowTorrentsUploadRate": "6",
            "Session\\SlowTorrentsInactivityTimer": "600",
            # Trackers
            "Session\\AddTrackersEnabled": "true",
            "Session\\AdditionalTrackers": tracker_list_str,
            "Session\\AnnounceToAllTrackers": "true",
            "Session\\AnnounceToAllTiers": "true",
            # Performance disque / réseau
            "Session\\Preallocation": "true",
            "Session\\AsyncIOThreadsCount": str(async_io_threads),
            "Session\\SendBufferWatermark": "500",
            "Session\\SendBufferWatermarkFactor": "250",
        },
        "Network": {
            "PortForwardingEnabled": "true",  # UPnP / NAT-PMP
        },
        "Preferences": {
            "General\\PreventFromSuspendWhenDownloading": "true",
            "General\\PreventFromSuspendWhenSeeding": "true",
        },
    }


# Anciennes clés (qBittorrent < 4.4). qBittorrent ne les migre qu'une fois
# (Meta\MigrationVersion) : on ne les crée jamais, mais si elles sont encore
# présentes on les aligne sur la nouvelle valeur pour éviter deux vérités.
# (section, ancienne clé) → (section, nouvelle clé, transformation de valeur)
LEGACY_ALIASES = {
    ("Preferences", "Connection\\PortRangeMin"): ("BitTorrent", "Session\\Port", None),
    ("Preferences", "Connection\\GlobalUPLimit"): (
        "BitTorrent",
        "Session\\GlobalUPSpeedLimit",
        None,
    ),
    ("Preferences", "Connection\\GlobalDLLimit"): (
        "BitTorrent",
        "Session\\GlobalDLSpeedLimit",
        None,
    ),
    ("Preferences", "Connection\\UPnP"): ("Network", "PortForwardingEnabled", None),
    ("Preferences", "Downloads\\PreAllocation"): ("BitTorrent", "Session\\Preallocation", None),
    ("BitTorrent", "Session\\uTPEnabled"): (
        "BitTorrent",
        "Session\\BTProtocol",
        lambda v: "false" if v == "TCP" else "true",
    ),
}
