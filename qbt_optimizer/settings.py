"""Définition des paramètres optimaux qBittorrent.

Module pur — pas d'I/O, pas de side effects.
Prend des valeurs en entrée, retourne des dictionnaires de settings.
"""


def build_connection_settings(upload_limit_kibs, port):
    """Paramètres de connexion réseau."""
    return {
        "Connection\\PortRangeMin": str(port),
        "Connection\\UPnP": "true",
        "Connection\\NatPMP": "true",
        "Connection\\GlobalDLLimit": "0",
        "Connection\\GlobalUPLimit": str(upload_limit_kibs),
        "Connection\\GlobalMaxConnections": "250",
        "Connection\\MaxConnPerTorrent": "80",
    }


def build_download_settings():
    """Paramètres de téléchargement."""
    return {
        "Downloads\\PreAllocation": "true",
    }


def build_general_settings():
    """Paramètres généraux."""
    return {
        "General\\PreventFromSuspendWhenDownloading": "true",
        "General\\PreventFromSuspendWhenSeeding": "true",
    }


def build_bittorrent_settings(tracker_list_str, async_io_threads):
    """Paramètres du protocole BitTorrent (section [BitTorrent])."""
    return {
        "Session\\Encryption": "0",
        "Session\\DHTEnabled": "true",
        "Session\\PeXEnabled": "true",
        "Session\\LSDEnabled": "true",
        "Session\\MaxActiveDownloads": "3",
        "Session\\MaxActiveUploads": "5",
        "Session\\MaxActiveTorrents": "8",
        "Session\\MaxConnections": "250",
        "Session\\MaxConnectionsPerTorrent": "80",
        "Session\\MaxUploadsPerTorrent": "4",
        "Session\\MaxUploads": "-1",
        "Session\\AddTrackersEnabled": "true",
        "Session\\AdditionalTrackers": tracker_list_str,
        "Session\\AnnounceToAllTrackers": "true",
        "Session\\AnnounceToAllTiers": "true",
        "Session\\AsyncIOThreadsCount": str(async_io_threads),
        "Session\\IgnoreSlowTorrentsForQueueing": "true",
        "Session\\SlowTorrentsDownloadRate": "6",
        "Session\\SlowTorrentsUploadRate": "6",
        "Session\\SlowTorrentsInactivityTimer": "600",
        "Session\\ChokingAlgorithm": "FixedSlots",
        "Session\\SeedChokingAlgorithm": "FastestUpload",
        "Session\\uTPEnabled": "true",
        "Session\\uTPMixedMode": "TCP",
        "Session\\MultiConnectionsPerIp": "false",
        "Session\\ValidateHTTPSTrackerCertificate": "true",
        "Session\\SendBufferWatermark": "500",
        "Session\\SendBufferWatermarkFactor": "250",
    }
