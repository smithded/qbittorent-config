"""Test de vitesse automatique pour détecter l'upload réel.

Utilise la lib speedtest-cli pour mesurer automatiquement.
Si la lib n'est pas installée ou échoue, demande manuellement.
"""

import math
import sys

from .display import ok, warn, err, info, title, Colors


def _auto_speedtest():
    """Lance un speedtest automatique. Retourne l'upload en Mbps ou None."""
    try:
        import speedtest
    except ImportError:
        return None

    try:
        info("Test de vitesse en cours (ça peut prendre 20-30 secondes)...")
        st = speedtest.Speedtest(secure=True)
        st.get_best_server()
        st.upload()
        # st.results.upload est en bits/s
        upload_mbps = st.results.upload / 1_000_000
        return round(upload_mbps, 2)
    except Exception as e:
        warn(f"Speedtest échoué : {e}")
        return None


def _manual_input():
    """Demande la vitesse d'upload manuellement."""
    print()
    print("  Va sur https://www.speedtest.net/ et fais un test.")
    print("  Note ta vitesse d'UPLOAD (pas download).")
    print()

    while True:
        try:
            speed_str = input(f"  {Colors.BOLD}Ta vitesse d'upload en Mbps : {Colors.RESET}")
        except EOFError:
            err("Pas de terminal interactif : utilise --upload <Mbps>.")
            sys.exit(1)
        try:
            speed_mbps = float(speed_str.replace(",", "."))
            if not math.isfinite(speed_mbps) or speed_mbps <= 0:
                err("La vitesse doit être un nombre positif.")
                continue
            if speed_mbps > 1000:
                warn(f"{speed_mbps} Mbps ? Tu es sûr ? C'est énorme.")
                confirm = input("  Confirmer ? (o/n) : ").strip().lower()
                if confirm != "o":
                    continue
            return speed_mbps
        except ValueError:
            err("Entre un nombre valide (ex: 1.5 ou 0.8)")


def mbps_to_kibs(speed_mbps):
    """Convertit Mbps en KiB/s.

    1 Mbps = 1 000 000 bits/s
    1 KiB  = 1024 bytes = 8192 bits
    Donc : Mbps × 1 000 000 / 8192 ≈ Mbps × 122.07
    """
    return speed_mbps * 122.07


def compute_upload_limit(speed_mbps, ratio=0.75):
    """Calcule la limite d'upload optimale (75% par défaut).

    75% = sweet spot : assez pour le tit-for-tat,
    assez de marge pour les ACK TCP.
    """
    limit = int(mbps_to_kibs(speed_mbps) * ratio)
    return max(limit, 10)  # Minimum 10 KiB/s


def measure_upload(force_manual=False):
    """Mesure la vitesse d'upload et retourne la limite optimale en KiB/s.

    Args:
        force_manual: Si True, skip le test auto et demande manuellement.

    Returns:
        tuple: (upload_mbps, upload_limit_kibs)
    """
    title("Détection de la vitesse d'upload")

    speed_mbps = None

    if not force_manual:
        speed_mbps = _auto_speedtest()

    if speed_mbps is None:
        if not force_manual:
            warn("Test automatique indisponible. Passage en mode manuel.")
        speed_mbps = _manual_input()
    else:
        ok(f"Upload détecté automatiquement : {speed_mbps} Mbps")

    limit = compute_upload_limit(speed_mbps)

    info(f"Vitesse d'upload : {speed_mbps} Mbps = ~{int(mbps_to_kibs(speed_mbps))} KiB/s")
    info(f"Limite optimale (75%) : {limit} KiB/s")

    return speed_mbps, limit
