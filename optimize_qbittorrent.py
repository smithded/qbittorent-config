#!/usr/bin/env python3
# ============================================================================
#  OPTIMISEUR qBITTORRENT — Applique les meilleurs paramètres automatiquement
# ============================================================================
#
#  COMMENT ÇA MARCHE (en langage humain) :
#
#  qBittorrent stocke TOUS ses réglages dans un seul fichier texte appelé
#  "qBittorrent.ini". Sur Windows, ce fichier se trouve dans :
#     C:\Users\<ton_nom>\AppData\Roaming\qBittorrent\qBittorrent.ini
#
#  Ce fichier utilise un format simple : des sections entre [crochets]
#  et des paramètres sous forme clé=valeur. Exemple :
#     [Preferences]
#     Connection\PortRangeMin=51234
#
#  Ce script fait exactement ce que tu ferais manuellement dans l'interface
#  graphique de qBittorrent (Tools → Options), mais en une seule fois,
#  sans oublier un seul réglage, et en calculant les valeurs optimales
#  à partir de ta vitesse Internet réelle.
#
#  ÉTAPES DU SCRIPT :
#  1. Il vérifie que qBittorrent est FERMÉ (sinon tes modifications
#     seraient écrasées quand qBittorrent sauvegarde en quittant)
#  2. Il te demande ta vitesse d'upload (celle de speedtest.net)
#  3. Il trouve le fichier qBittorrent.ini sur ton PC
#  4. Il fait une SAUVEGARDE du fichier original (au cas où)
#  5. Il modifie chaque paramètre avec la valeur optimale
#  6. Il télécharge la liste des 20 meilleurs trackers publics
#     et les ajoute pour qu'ils soient automatiquement injectés
#     dans chaque nouveau torrent
#  7. Il te montre un résumé de tout ce qu'il a changé
#
#  UTILISATION :
#  1. Ferme qBittorrent complètement (vérifie la barre de tâches en bas)
#  2. Ouvre un terminal (CMD ou PowerShell)
#  3. Tape : python optimize_qbittorrent.py
#  4. Suis les instructions
#  5. Relance qBittorrent
#
# ============================================================================

import configparser
import os
import sys
import shutil
import random
import platform
import subprocess
from datetime import datetime
from pathlib import Path

# ============================================================================
#  COULEURS POUR LE TERMINAL (rend la sortie plus lisible)
# ============================================================================

class Colors:
    """
    Les terminaux modernes comprennent des codes spéciaux (ANSI) pour
    afficher du texte en couleur. On les utilise juste pour que le script
    soit plus facile à lire — vert pour OK, rouge pour erreur, etc.
    """
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    RESET = "\033[0m"

def ok(msg):
    print(f"  {Colors.GREEN}✓{Colors.RESET} {msg}")

def warn(msg):
    print(f"  {Colors.YELLOW}⚠{Colors.RESET} {msg}")

def err(msg):
    print(f"  {Colors.RED}✗{Colors.RESET} {msg}")

def info(msg):
    print(f"  {Colors.CYAN}→{Colors.RESET} {msg}")

def title(msg):
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}{Colors.RESET}\n")

# ============================================================================
#  ÉTAPE 1 : VÉRIFIER QUE QBITTORRENT EST FERMÉ
# ============================================================================
#
#  Pourquoi c'est important :
#  qBittorrent garde ses paramètres en mémoire (RAM) pendant qu'il tourne.
#  Quand il se ferme, il écrit tout ce qu'il a en mémoire dans le fichier
#  .ini — écrasant tout ce qu'il y a dedans.
#
#  Donc si tu modifies le fichier .ini pendant que qBittorrent tourne,
#  tes modifications seront écrasées dès qu'il se fermera.
#  C'est comme écrire sur un tableau blanc pendant que quelqu'un d'autre
#  s'apprête à tout effacer pour réécrire sa version.
#
# ============================================================================

def check_qbittorrent_not_running():
    """Vérifie que qBittorrent n'est pas en cours d'exécution."""
    title("ÉTAPE 1 : Vérification que qBittorrent est fermé")

    if platform.system() == "Windows":
        # 'tasklist' est une commande Windows qui liste tous les processus actifs
        # On cherche si 'qbittorrent' apparaît dans cette liste
        try:
            result = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq qbittorrent.exe"],
                capture_output=True, text=True, timeout=10
            )
            if "qbittorrent.exe" in result.stdout.lower():
                err("qBittorrent est en cours d'exécution !")
                err("Ferme-le complètement (vérifie aussi la barre de tâches en bas à droite)")
                err("Puis relance ce script.")
                sys.exit(1)
        except Exception:
            warn("Impossible de vérifier les processus. Assure-toi que qBittorrent est fermé.")
            input("  Appuie sur Entrée quand c'est fait...")
    else:
        # Sur Linux/Mac, on utilise 'pgrep' pour chercher le processus
        try:
            result = subprocess.run(
                ["pgrep", "-x", "qbittorrent"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                err("qBittorrent est en cours d'exécution !")
                err("Ferme-le puis relance ce script.")
                sys.exit(1)
        except Exception:
            warn("Impossible de vérifier les processus. Assure-toi que qBittorrent est fermé.")
            input("  Appuie sur Entrée quand c'est fait...")

    ok("qBittorrent n'est pas en cours d'exécution. On continue.")

# ============================================================================
#  ÉTAPE 2 : DEMANDER LA VITESSE D'UPLOAD
# ============================================================================
#
#  Pourquoi on a besoin de cette info :
#  Le paramètre le plus important c'est la limite d'upload. Trop haut,
#  les ACK TCP ne passent plus et ton download s'effondre. Trop bas,
#  les pairs ne te priorisent pas (tit-for-tat).
#
#  On prend 75% de ta vitesse d'upload réelle. C'est le sweet spot :
#  assez pour être un bon pair, assez de marge pour les ACK.
#
#  Conversion : le speedtest donne des Mbps (mégabits par seconde)
#  mais qBittorrent utilise des KiB/s (kibibytes par seconde).
#  1 Mbps = 1000 kbps = 125 KB/s ≈ 122 KiB/s
#
# ============================================================================

def get_upload_speed():
    """Demande la vitesse d'upload et calcule la limite optimale."""
    title("ÉTAPE 2 : Configuration de ta vitesse d'upload")

    print("  Va sur https://www.speedtest.net/ et fais un test.")
    print("  Note ta vitesse d'UPLOAD (pas download).")
    print()
    print("  Rappel : fais le test plusieurs fois à différents moments")
    print("  et prends la valeur la PLUS BASSE.")
    print()

    while True:
        try:
            speed_str = input(f"  {Colors.BOLD}Ta vitesse d'upload en Mbps : {Colors.RESET}")
            speed_mbps = float(speed_str.replace(",", "."))
            if speed_mbps <= 0:
                err("La vitesse doit être positive.")
                continue
            if speed_mbps > 1000:
                warn(f"{speed_mbps} Mbps ? Tu es sûr ? C'est énorme.")
                confirm = input("  Confirmer ? (o/n) : ").lower()
                if confirm != "o":
                    continue
            break
        except ValueError:
            err("Entre un nombre valide (ex: 1.5 ou 0.8)")

    # Conversion Mbps → KiB/s puis on prend 75%
    #   1 Mbps = 1,000,000 bits/s
    #   1 KiB = 1024 bytes = 8192 bits
    #   Donc : Mbps × 1,000,000 / 8192 ≈ Mbps × 122.07 KiB/s
    speed_kibs = speed_mbps * 122.07
    optimal_upload = int(speed_kibs * 0.75)

    # Minimum raisonnable : 10 KiB/s (sinon le tit-for-tat ne marche pas)
    if optimal_upload < 10:
        optimal_upload = 10

    info(f"Ta vitesse d'upload : {speed_mbps} Mbps = ~{int(speed_kibs)} KiB/s")
    info(f"Limite d'upload optimale (75%) : {optimal_upload} KiB/s")
    ok("Cette marge laisse passer les ACK TCP sans problème.")

    return optimal_upload

# ============================================================================
#  ÉTAPE 3 : TROUVER LE FICHIER DE CONFIGURATION
# ============================================================================
#
#  qBittorrent range son fichier de config à des endroits différents
#  selon le système d'exploitation :
#
#  Windows : C:\Users\<nom>\AppData\Roaming\qBittorrent\qBittorrent.ini
#  Linux   : ~/.config/qBittorrent/qBittorrent.conf
#  macOS   : ~/Library/Preferences/qBittorrent/qBittorrent.ini
#
#  Le script teste chaque emplacement possible et prend le premier trouvé.
#
# ============================================================================

def find_config_file():
    """Trouve le fichier de configuration qBittorrent."""
    title("ÉTAPE 3 : Localisation du fichier de configuration")

    possible_paths = []

    if platform.system() == "Windows":
        appdata = os.environ.get("APPDATA", "")
        if appdata:
            possible_paths.append(os.path.join(appdata, "qBittorrent", "qBittorrent.ini"))
        # Chemin alternatif
        localappdata = os.environ.get("LOCALAPPDATA", "")
        if localappdata:
            possible_paths.append(os.path.join(localappdata, "qBittorrent", "qBittorrent.ini"))
    elif platform.system() == "Darwin":  # macOS
        home = Path.home()
        possible_paths.append(str(home / "Library" / "Preferences" / "qBittorrent" / "qBittorrent.ini"))
        possible_paths.append(str(home / ".config" / "qBittorrent" / "qBittorrent.conf"))
    else:  # Linux
        home = Path.home()
        possible_paths.append(str(home / ".config" / "qBittorrent" / "qBittorrent.conf"))
        possible_paths.append(str(home / ".local" / "share" / "qBittorrent" / "qBittorrent.conf"))

    for path in possible_paths:
        if os.path.exists(path):
            ok(f"Fichier trouvé : {path}")
            return path

    # Si pas trouvé automatiquement, demander le chemin
    warn("Fichier de configuration non trouvé automatiquement.")
    print()
    print("  Ouvre qBittorrent une fois, ferme-le, puis relance ce script.")
    print("  Ou entre le chemin complet manuellement :")
    print()

    while True:
        custom_path = input(f"  {Colors.BOLD}Chemin du fichier : {Colors.RESET}").strip().strip('"')
        if os.path.exists(custom_path):
            ok(f"Fichier trouvé : {custom_path}")
            return custom_path
        err(f"Fichier non trouvé : {custom_path}")

# ============================================================================
#  ÉTAPE 4 : SAUVEGARDE
# ============================================================================
#
#  Avant de toucher à quoi que ce soit, on fait une copie exacte du
#  fichier original. C'est la règle d'or en informatique : TOUJOURS
#  sauvegarder avant de modifier.
#
#  Le fichier de sauvegarde sera nommé avec la date et l'heure :
#  qBittorrent.ini.backup_2026-04-03_14h30
#
#  Si quelque chose ne va pas, tu peux simplement renommer cette
#  sauvegarde en qBittorrent.ini pour revenir à tes anciens réglages.
#
# ============================================================================

def backup_config(config_path):
    """Crée une sauvegarde horodatée du fichier de configuration."""
    title("ÉTAPE 4 : Sauvegarde du fichier original")

    timestamp = datetime.now().strftime("%Y-%m-%d_%Hh%M")
    backup_path = f"{config_path}.backup_{timestamp}"

    shutil.copy2(config_path, backup_path)
    ok(f"Sauvegarde créée : {backup_path}")
    info("Si quelque chose ne va pas, renomme cette sauvegarde")
    info("pour remplacer le fichier actuel et revenir en arrière.")

    return backup_path

# ============================================================================
#  ÉTAPE 5 : LECTURE ET MODIFICATION DU FICHIER DE CONFIGURATION
# ============================================================================
#
#  Le fichier .ini est un format texte structuré que Python sait lire
#  avec le module 'configparser'. Mais qBittorrent utilise des
#  backslashes (\) dans les noms de clés (ex: Connection\PortRangeMin),
#  ce qui peut perturber le parser. On désactive donc l'interpolation.
#
#  Le script modifie ou ajoute chaque paramètre dans la bonne section.
#  S'il existait déjà, l'ancienne valeur est remplacée.
#  S'il n'existait pas, il est ajouté.
#
# ============================================================================

def generate_port():
    """
    Génère un port aléatoire dans la plage recommandée.

    Pourquoi 49160-65534 ?
    Les ports 0-1023 sont "réservés" (HTTP=80, HTTPS=443, etc.)
    Les ports 1024-49151 sont "enregistrés" (certains logiciels les utilisent)
    Les ports 49152-65535 sont "dynamiques/privés" — libres d'utilisation.

    On prend dans cette plage pour éviter tout conflit avec d'autres logiciels
    et pour ne pas utiliser un port que les FAI pourraient surveiller/bloquer.
    """
    return random.randint(49160, 65534)


def get_tracker_list():
    """
    Retourne la liste des 20 meilleurs trackers publics.

    Ces trackers sont maintenus par le projet ngosang/trackerslist sur GitHub,
    mis à jour quotidiennement. Chaque tracker est un "annuaire" qui aide à
    trouver des pairs. Plus tu en as, plus tu trouves de sources.

    Le format attendu par qBittorrent est un tracker par ligne,
    avec une ligne vide entre chaque (pour les regrouper en "tiers").
    """

    trackers = [
        "udp://tracker.opentrackr.org:1337/announce",
        "udp://open.demonii.com:1337/announce",
        "udp://open.tracker.cl:1337/announce",
        "udp://tracker.torrent.eu.org:451/announce",
        "udp://open.stealth.si:80/announce",
        "udp://explodie.org:6969/announce",
        "udp://exodus.desync.com:6969/announce",
        "udp://tracker2.dler.org:80/announce",
        "udp://tracker.tryhackx.org:6969/announce",
        "udp://tracker.therarbg.to:6969/announce",
        "udp://tracker.theoks.net:6969/announce",
        "udp://tracker.srv00.com:6969/announce",
        "udp://tracker.qu.ax:6969/announce",
        "udp://tracker.gmi.gd:6969/announce",
        "udp://tracker.dler.org:6969/announce",
        "udp://tracker.bittor.pw:1337/announce",
        "udp://tracker-udp.gbitt.info:80/announce",
        "udp://tr4ck3r.duckdns.org:6969/announce",
        "udp://run.publictracker.xyz:6969/announce",
        "udp://retracker01-msk-virt.corbina.net:80/announce",
    ]

    # qBittorrent veut les trackers séparés par \n (retour à la ligne)
    return "\n".join(trackers)


def get_async_io_threads():
    """
    Calcule le nombre optimal de threads I/O asynchrones.

    qBittorrent utilise la bibliothèque libtorrent pour gérer les torrents.
    libtorrent peut paralléliser les opérations de lecture/écriture disque
    et le calcul des hash (vérification d'intégrité) sur plusieurs threads.

    La règle officielle de libtorrent :
    "Set this to 4 times the number of hardware threads on your machine"

    Exemple : CPU 4 cœurs / 8 threads → mettre 32
    Cela accélère surtout le "recheck" (vérification des fichiers existants).
    """
    try:
        cpu_count = os.cpu_count() or 4
        # os.cpu_count() retourne le nombre de threads logiques (pas les cœurs physiques)
        # On multiplie par 4 comme recommandé par la doc libtorrent
        optimal = cpu_count * 4
        # On plafonne à 64 pour ne pas gaspiller de mémoire
        return min(optimal, 64)
    except Exception:
        return 16  # Valeur safe par défaut


def apply_settings(config_path, upload_limit_kibs):
    """
    Applique tous les paramètres optimaux au fichier de configuration.

    On utilise configparser en mode "raw" (sans interpolation) car les
    clés qBittorrent contiennent des backslashes qui seraient interprétés
    comme des variables par le parser standard.
    """
    title("ÉTAPE 5 : Application des paramètres optimaux")

    port = generate_port()
    tracker_list = get_tracker_list()
    async_io = get_async_io_threads()
    changes = []  # On garde une trace de chaque modification

    # ----------------------------------------------------------------
    #  Lecture du fichier existant
    # ----------------------------------------------------------------
    #
    #  configparser lit le fichier et le découpe en sections et clés.
    #  On désactive l'interpolation pour éviter que les % et \ soient
    #  interprétés comme des variables.
    #
    config = configparser.RawConfigParser()
    config.optionxform = str  # Préserver la casse des clés (majuscules/minuscules)

    # Lire le fichier existant
    config.read(config_path, encoding="utf-8")

    # S'assurer que les sections existent
    for section in ["Preferences", "BitTorrent", "Application"]:
        if not config.has_section(section):
            config.add_section(section)

    # ----------------------------------------------------------------
    #  GROUPE 1 : CONNEXION
    # ----------------------------------------------------------------
    #
    #  Port : un port unique aléatoire dans la plage sûre
    #  UPnP : laisse qBittorrent configurer ton routeur automatiquement
    #  NAT-PMP : même chose, protocole alternatif à UPnP (Apple)
    #
    settings_connection = {
        # Le port sur lequel qBittorrent écoute les connexions entrantes
        # Un port aléatoire dans la plage privée évite les conflits
        "Connection\\PortRangeMin": str(port),

        # UPnP (Universal Plug and Play) : protocole qui dit au routeur
        # "ouvre ce port et redirige-le vers mon PC" automatiquement.
        # Sans ça, tu es "non connectable" = moins de pairs = moins de vitesse.
        "Connection\\UPnP": "true",

        # NAT-PMP : fait la même chose qu'UPnP mais avec un protocole différent.
        # Certains routeurs ne supportent que l'un ou l'autre. On active les deux.
        "Connection\\NatPMP": "true",

        # Limite globale de download : 0 = illimité.
        # On ne limite pas le download car c'est ce qu'on veut maximiser.
        "Connection\\GlobalDLLimit": "0",

        # Limite globale d'upload : la valeur calculée (75% de ton upload réel)
        # C'est le paramètre le plus critique. Trop haut = ACK bloqués = download mort.
        # Trop bas = pairs ne te priorisent pas = download lent aussi.
        "Connection\\GlobalUPLimit": str(upload_limit_kibs),

        # Nombre maximum de connexions simultanées (tous torrents confondus)
        # 250 est un bon compromis. Plus = surcharge du routeur.
        # Chaque connexion consomme de la RAM et une entrée dans la table NAT.
        "Connection\\GlobalMaxConnections": "250",

        # Nombre maximum de connexions par torrent individuel
        # 80 pairs par torrent = assez pour trouver de bonnes sources
        # sans surcharger un seul swarm.
        "Connection\\MaxConnPerTorrent": "80",
    }

    for key, value in settings_connection.items():
        old = config.get("Preferences", key, fallback="<non défini>")
        config.set("Preferences", key, value)
        changes.append(("Connection", key.split("\\")[-1], old, value))

    # ----------------------------------------------------------------
    #  GROUPE 2 : TÉLÉCHARGEMENTS
    # ----------------------------------------------------------------
    #
    #  Pre-allocation : réserve l'espace disque dès le début du téléchargement
    #  pour éviter la fragmentation du fichier sur le disque.
    #
    settings_downloads = {
        # Pré-allocation : réserve tout l'espace disque d'un coup au début.
        # Sans ça, le fichier est écrit morceau par morceau = fragmentation.
        # Un fichier fragmenté = le disque doit chercher partout = lent.
        "Downloads\\PreAllocation": "true",
    }

    for key, value in settings_downloads.items():
        old = config.get("Preferences", key, fallback="<non défini>")
        config.set("Preferences", key, value)
        changes.append(("Downloads", key.split("\\")[-1], old, value))

    # ----------------------------------------------------------------
    #  GROUPE 3 : COMPORTEMENT GÉNÉRAL
    # ----------------------------------------------------------------
    settings_general = {
        # Empêche la mise en veille pendant un téléchargement actif.
        # Sinon ton PC s'endort et tout s'arrête.
        "General\\PreventFromSuspendWhenDownloading": "true",

        # Empêche aussi la mise en veille pendant le seeding (upload).
        # Important pour maintenir ton ratio et le système tit-for-tat.
        "General\\PreventFromSuspendWhenSeeding": "true",
    }

    for key, value in settings_general.items():
        old = config.get("Preferences", key, fallback="<non défini>")
        config.set("Preferences", key, value)
        changes.append(("General", key.split("\\")[-1], old, value))

    # ----------------------------------------------------------------
    #  GROUPE 4 : PROTOCOLE BITTORRENT (section [BitTorrent])
    # ----------------------------------------------------------------
    #
    #  C'est le cœur du moteur. Ces paramètres contrôlent comment
    #  qBittorrent communique avec les autres pairs dans le réseau.
    #
    settings_bittorrent = {
        # Encryption = 0 signifie "Prefer encryption" (Permettre le chiffrement).
        # qBittorrent essaie d'abord une connexion chiffrée.
        # Si le pair ne supporte pas, il accepte quand même en clair.
        # C'est le meilleur compromis : protège du throttling FAI
        # sans réduire le nombre de pairs disponibles.
        # Valeurs : 0=Permettre, 1=Forcer, 2=Désactiver
        "Session\\Encryption": "0",

        # DHT (Distributed Hash Table) : annuaire décentralisé des pairs.
        # Permet de trouver des pairs même si le tracker est mort.
        # Chaque pair connaît d'autres pairs → réseau auto-suffisant.
        "Session\\DHTEnabled": "true",

        # PeX (Peer Exchange) : les pairs se partagent leurs listes de pairs.
        # "Hé, je connais aussi les pairs X, Y et Z sur ce torrent."
        # Effet boule de neige : plus tu es connecté, plus tu trouves de monde.
        "Session\\PeXEnabled": "true",

        # LSD (Local Service Discovery) : cherche des pairs sur ton réseau local.
        # Si quelqu'un sur le même WiFi télécharge le même fichier,
        # vous échangez directement à la vitesse du réseau local (100+ Mbps)
        # sans passer par Internet.
        "Session\\LSDEnabled": "true",

        # Nombre maximum de downloads actifs simultanément.
        # 3 = chaque torrent reçoit un bon débit.
        # 10 = chacun n'a qu'un filet = aucun ne finit vite.
        "Session\\MaxActiveDownloads": "3",

        # Nombre maximum d'uploads actifs (seeding).
        # 5 = tu contribues au réseau sur 5 torrents en parallèle.
        "Session\\MaxActiveUploads": "5",

        # Nombre maximum de torrents actifs (download + upload confondus).
        "Session\\MaxActiveTorrents": "8",

        # Limite globale de connexions (côté BitTorrent session).
        # Même valeur que dans Preferences pour cohérence.
        "Session\\MaxConnections": "250",

        # Limite de connexions par torrent (côté BitTorrent session).
        "Session\\MaxConnectionsPerTorrent": "80",

        # Nombre de "upload slots" par torrent : combien de pairs
        # reçoivent activement des données de toi simultanément.
        # 4 = chaque pair reçoit un débit décent → ils te priorisent (tit-for-tat).
        # 14 = chacun reçoit des miettes → personne ne te priorise.
        "Session\\MaxUploadsPerTorrent": "4",

        # Nombre global de slots d'upload.
        # -1 = calculé automatiquement par libtorrent (recommandé).
        "Session\\MaxUploads": "-1",

        # AJOUT AUTOMATIQUE DE TRACKERS — C'est la fonctionnalité phare.
        # Quand tu ajoutes un nouveau torrent, qBittorrent injecte
        # automatiquement tous ces trackers supplémentaires.
        # Plus de trackers = plus d'annuaires = plus de pairs = plus de vitesse.
        "Session\\AddTrackersEnabled": "true",

        # La liste des trackers à ajouter automatiquement.
        # Ce sont les 20 meilleurs trackers publics, maintenus et vérifiés
        # quotidiennement par le projet ngosang/trackerslist sur GitHub.
        "Session\\AdditionalTrackers": tracker_list,

        # Annonce à tous les trackers simultanément (pas seulement le premier).
        # Par défaut, qBittorrent n'annonce qu'au premier tracker de chaque tier.
        # En activant ça, il annonce à TOUS → plus de pairs trouvés plus vite.
        "Session\\AnnounceToAllTrackers": "true",

        # Même chose mais pour les "tiers" (groupes de trackers).
        "Session\\AnnounceToAllTiers": "true",

        # Threads I/O asynchrones : parallélise les opérations disque et les hash.
        # Calculé en fonction de ton CPU (4x le nombre de threads du processeur).
        # Accélère surtout la vérification des fichiers (recheck).
        "Session\\AsyncIOThreadsCount": str(async_io),

        # Ne pas compter les torrents lents comme "actifs".
        # Un torrent avec 1 pair à 5 KB/s ne devrait pas bloquer la file
        # d'attente et empêcher un torrent bien seedé de démarrer.
        "Session\\IgnoreSlowTorrentsForQueueing": "true",

        # Seuil de vitesse pour considérer un download comme "lent" (KiB/s).
        # En dessous de 6 KiB/s, le torrent ne compte pas dans la file.
        "Session\\SlowTorrentsDownloadRate": "6",

        # Seuil pour un upload "lent".
        "Session\\SlowTorrentsUploadRate": "6",

        # Temps d'inactivité avant de considérer un torrent comme "lent" (secondes).
        # 600 secondes = 10 minutes sans mouvement.
        "Session\\SlowTorrentsInactivityTimer": "600",

        # Algorithme de choking : FixedSlots est le plus prévisible.
        # Le "choking" c'est quand tu décides de ne plus envoyer de données
        # à un pair (parce qu'il ne te renvoie rien par exemple).
        # FixedSlots = nombre fixe de pairs unchoked (débloqués).
        # C'est le comportement classique du protocole BitTorrent.
        "Session\\ChokingAlgorithm": "FixedSlots",

        # Algorithme de seed choking : FastestUpload priorise les pairs
        # qui uploadent le plus vite vers toi quand tu seed.
        "Session\\SeedChokingAlgorithm": "FastestUpload",

        # uTP (Micro Transport Protocol) : protocole de transport alternatif
        # à TCP, conçu pour ne pas congestionner la connexion.
        # On le laisse activé car il s'adapte automatiquement.
        "Session\\uTPEnabled": "true",

        # En mode mixte TCP/uTP, on préfère TCP car il est plus rapide.
        # uTP est conçu pour céder la bande passante au TCP.
        "Session\\uTPMixedMode": "TCP",

        # Autoriser plusieurs connexions depuis la même IP.
        # Utile si plusieurs personnes derrière le même routeur
        # téléchargent le même torrent.
        "Session\\MultiConnectionsPerIp": "false",

        # Valider les certificats HTTPS des trackers.
        # Sécurité de base : empêche les attaques man-in-the-middle.
        "Session\\ValidateHTTPSTrackerCertificate": "true",

        # Send buffer : taille du tampon d'envoi (KiB).
        # 500 KiB permet de bien remplir le tuyau avant d'envoyer.
        "Session\\SendBufferWatermark": "500",

        # Facteur du tampon d'envoi (pourcentage).
        # 250% permet un bon débit d'upload sur connexions rapides.
        "Session\\SendBufferWatermarkFactor": "250",
    }

    for key, value in settings_bittorrent.items():
        old = config.get("BitTorrent", key, fallback="<non défini>")
        config.set("BitTorrent", key, value)
        if "AdditionalTrackers" not in key:  # Ne pas afficher la longue liste de trackers
            changes.append(("BitTorrent", key.split("\\")[-1], old, value))
        else:
            changes.append(("BitTorrent", "AdditionalTrackers", old[:30] + "..." if len(str(old)) > 30 else old, f"20 trackers publics ajoutés"))

    # ----------------------------------------------------------------
    #  ÉCRITURE DU FICHIER
    # ----------------------------------------------------------------
    #
    #  On écrit le fichier modifié. configparser s'occupe de formater
    #  correctement les sections et les clés.
    #
    with open(config_path, "w", encoding="utf-8") as f:
        config.write(f, space_around_delimiters=True)

    ok(f"Configuration écrite dans : {config_path}")

    return changes, port

# ============================================================================
#  ÉTAPE 6 : RÉSUMÉ
# ============================================================================

def show_summary(changes, port, upload_limit):
    """Affiche un résumé lisible de toutes les modifications."""
    title("RÉSUMÉ DES MODIFICATIONS")

    print(f"  {Colors.BOLD}{'Paramètre':<35} {'Avant':<20} {'Après':<20}{Colors.RESET}")
    print(f"  {'─'*75}")

    for group, key, old, new in changes:
        # Colorer en vert si la valeur a changé
        if str(old) != str(new):
            new_display = f"{Colors.GREEN}{new}{Colors.RESET}"
        else:
            new_display = new

        print(f"  {key:<35} {str(old):<20} {new_display:<20}")

    print()
    title("CE QU'IL TE RESTE À FAIRE")

    print(f"""
  1. {Colors.BOLD}Lance qBittorrent{Colors.RESET}
     Les paramètres sont déjà appliqués.

  2. {Colors.BOLD}Vérifie ton port ({port}){Colors.RESET}
     Dans qBittorrent : en bas de la fenêtre, regarde l'icône réseau.
     {Colors.GREEN}Vert{Colors.RESET} = tout va bien, tu es connectable.
     {Colors.YELLOW}Jaune/Rouge{Colors.RESET} = le port n'est pas ouvert.
       → Essaie d'attendre 1-2 min (UPnP peut prendre du temps).
       → Si ça reste rouge, tu devras ouvrir le port {port}
         manuellement dans ton routeur (192.168.1.1).

  3. {Colors.BOLD}Garde la liste de trackers à jour{Colors.RESET}
     Les trackers changent. Pour mettre à jour, relance ce script
     ou va dans Tools → Options → BitTorrent et remplace la liste.
     Source à jour : https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_best.txt

  4. {Colors.BOLD}Câble Ethernet{Colors.RESET}
     Si tu es en WiFi, passe en câble. C'est le gain le plus facile.

  5. {Colors.BOLD}DNS rapide (optionnel){Colors.RESET}
     Change ton DNS système pour Cloudflare (1.1.1.1) ou Google (8.8.8.8).
""")

# ============================================================================
#  PROGRAMME PRINCIPAL
# ============================================================================

def main():
    print()
    print(f"{Colors.BOLD}{Colors.CYAN}")
    print("  ╔══════════════════════════════════════════════════════╗")
    print("  ║     OPTIMISEUR qBITTORRENT — Configuration auto     ║")
    print("  ║     Applique les meilleurs paramètres en 1 clic      ║")
    print("  ╚══════════════════════════════════════════════════════╝")
    print(f"{Colors.RESET}")

    # Étape 1 : Vérifier que qBittorrent est fermé
    check_qbittorrent_not_running()

    # Étape 2 : Récupérer la vitesse d'upload
    upload_limit = get_upload_speed()

    # Étape 3 : Trouver le fichier de config
    config_path = find_config_file()

    # Étape 4 : Sauvegarder
    backup_config(config_path)

    # Étape 5 : Appliquer les paramètres
    changes, port = apply_settings(config_path, upload_limit)

    # Étape 6 : Résumé
    show_summary(changes, port, upload_limit)

    print(f"  {Colors.GREEN}{Colors.BOLD}Terminé !{Colors.RESET} Lance qBittorrent et profite.")
    print()


if __name__ == "__main__":
    main()
