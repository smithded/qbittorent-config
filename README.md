# qbt-optimizer

[![CI](https://github.com/smithded/qbittorent-config/actions/workflows/ci.yml/badge.svg)](https://github.com/smithded/qbittorent-config/actions/workflows/ci.yml)
[![Version](https://img.shields.io/github/v/tag/smithded/qbittorent-config?label=version&sort=semver)](https://github.com/smithded/qbittorent-config/tags)
[![Licence](https://img.shields.io/github/license/smithded/qbittorent-config?label=licence)](LICENSE)
[![Dernier commit](https://img.shields.io/github/last-commit/smithded/qbittorent-config?label=dernier%20commit)](https://github.com/smithded/qbittorent-config/commits/main)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![qBittorrent](https://img.shields.io/badge/qBittorrent-4.4%2B-2F67BA?logo=qbittorrent&logoColor=white)
![Plateformes](https://img.shields.io/badge/plateformes-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

Configure qBittorrent en une commande : limite d'upload calculée à partir de ta connexion,
trackers publics à jour, port conservé et réglages réseau et file d'attente cohérents.
Le fichier de configuration est sauvegardé avant chaque modification.

---

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Ce que l'outil modifie](#ce-que-loutil-modifie)
- [Sécurité et retour arrière](#sécurité-et-retour-arrière)
- [Limites connues](#limites-connues)
- [Développement](#développement)
- [Licence](#licence)

## Fonctionnalités

- **Limite d'upload mesurée** : speedtest automatique (ou valeur fournie), limite fixée à 75 %
  du débit montant pour garder de la marge aux ACK TCP et à la navigation.
- **Trackers à jour** : récupérés à chaque exécution depuis
  [XIU2/TrackersListCollection](https://github.com/XIU2/TrackersListCollection),
  [newTrackon](https://newtrackon.com) puis [ngosang/trackerslist](https://github.com/ngosang/trackerslist),
  avec une liste intégrée si tout est hors ligne.
- **Port conservé** : tes redirections de port dans le routeur restent valables.
- **Écriture sûre** : sauvegarde horodatée jamais écrasée, écriture atomique, format QSettings
  natif respecté.
- **Mode simulation** (`--dry-run`) : affiche le tableau avant/après sans rien toucher.
- **Multi-plateforme** : Windows, Linux (y compris Flatpak et `qbittorrent-nox`), macOS.

## Prérequis

| Élément | Version |
|---|---|
| Python | 3.10 ou plus récent |
| qBittorrent | 4.4 ou plus récent, lancé au moins une fois (pour créer le fichier de config) |

qBittorrent doit être **fermé** pendant l'écriture : il réécrit sa configuration en quittant.

## Installation

Avec [pipx](https://pipx.pypa.io) (recommandé, isole l'outil dans son propre environnement) :

```bash
pipx install "qbt-optimizer[speedtest] @ git+https://github.com/smithded/qbittorent-config.git"
```

Ou depuis un clone :

```bash
git clone https://github.com/smithded/qbittorent-config.git
cd qbittorent-config
pip install ".[speedtest]"
```

L'extra `[speedtest]` installe `speedtest-cli`. Sans lui, l'outil demande la vitesse d'upload
au clavier, ou la prend avec `--upload`.

## Utilisation

```bash
qbt-optimizer --dry-run        # 1. voir ce qui changerait
qbt-optimizer                  # 2. appliquer
```

Étapes : vérification que qBittorrent est fermé → lecture de la config → mesure de l'upload →
récupération des trackers → calcul des réglages → sauvegarde → écriture → résumé.

### Options

| Option | Effet |
|---|---|
| `--upload MBPS` | Vitesse d'upload en Mbps (saute le speedtest). Accepte `1,5` ou `1.5`. |
| `--config CHEMIN` | Fichier de config à utiliser (saute la détection automatique). |
| `--port N` | Impose le port d'écoute (1024-65535). |
| `--new-port` | Tire un nouveau port aléatoire (49152-65535) au lieu de garder l'actuel. |
| `--dry-run` | Simulation : aucune vérification de processus, aucune écriture. |
| `--version` | Affiche la version. |

Sans terminal interactif (tâche planifiée, script), passe `--upload` et, si besoin, `--config` :
l'outil ne pose alors aucune question et s'arrête avec un code d'erreur si une information manque.

**Codes de sortie** : `0` succès, `1` erreur, `2` argument invalide, `130` interruption (Ctrl+C).

### Emplacement du fichier de configuration

| OS | Chemin cherché |
|---|---|
| Windows | `%APPDATA%\qBittorrent\qBittorrent.ini` |
| macOS | `~/.config/qBittorrent/qBittorrent.ini`, puis `~/Library/Preferences/qBittorrent/qBittorrent.ini` |
| Linux | `$XDG_CONFIG_HOME/qBittorrent/qBittorrent.conf` (`~/.config` par défaut), puis Flatpak |

## Ce que l'outil modifie

Seules les clés ci-dessous sont écrites ; tout le reste du fichier est conservé tel quel.

| Section | Réglages |
|---|---|
| `[BitTorrent]` connexion | `Session\Port`, limite d'upload (75 %), download illimité, 250 connexions (80 par torrent) |
| `[BitTorrent]` protocole | DHT, PeX, LSD, chiffrement préféré, TCP + uTP, algorithmes de choking |
| `[BitTorrent]` file d'attente | 3 téléchargements / 5 envois / 8 torrents actifs, torrents lents ignorés |
| `[BitTorrent]` trackers | Ajout automatique des trackers publics, annonce à tous les trackers et tiers |
| `[BitTorrent]` performance | Pré-allocation disque, threads I/O (2 × CPU, entre 4 et 32), tampon d'envoi |
| `[Network]` | Redirection de port automatique (UPnP / NAT-PMP) |
| `[Preferences]` | Empêche la mise en veille pendant les téléchargements et les envois |

Les anciennes clés d'avant qBittorrent 4.4 (`Connection\PortRangeMin`, `Connection\GlobalUPLimit`…)
ne sont jamais créées ; si elles existent encore, elles sont alignées sur la nouvelle valeur.
La liste complète est dans [`src/qbt_optimizer/settings.py`](src/qbt_optimizer/settings.py).

## Sécurité et retour arrière

- Avant chaque écriture, une copie `qBittorrent.ini.backup_AAAA-MM-JJ_HHhMMmSSs` est créée à côté
  du fichier. Une sauvegarde existante n'est jamais écrasée.
- L'écriture passe par un fichier temporaire puis un remplacement atomique : un plantage ne laisse
  jamais un fichier à moitié écrit.
- Les torrents eux-mêmes ne sont jamais modifiés.

**Revenir en arrière** : ferme qBittorrent, puis remplace `qBittorrent.ini` par la sauvegarde voulue.

## Limites connues

- Les réglages sont des valeurs par défaut raisonnables pour une connexion domestique, pas une
  optimisation spécifique à ta machine. Ils remplacent tes valeurs actuelles (par exemple un
  chiffrement forcé) : vérifie le tableau `--dry-run` avant d'appliquer.
- `speedtest-cli` n'est plus activement maintenu ; s'il échoue, l'outil bascule sur la saisie
  manuelle.
- Le port d'écoute doit être ouvert (UPnP ou redirection manuelle, en TCP et en UDP) pour être
  joignable ; l'outil ne peut pas le vérifier depuis l'extérieur.

## Développement

```bash
pip install -e ".[dev]"
pytest            # tests
ruff check .      # lint
ruff format .     # formatage
```

Structure :

```
src/qbt_optimizer/
├── cli.py          # Arguments CLI et orchestration
├── config.py       # Lecture / écriture QSettings, sauvegarde, application des réglages
├── settings.py     # Réglages et anciennes clés (fonctions pures, sans I/O)
├── speedtest.py    # Mesure de l'upload
├── trackers.py     # Récupération et formatage des trackers
├── system.py       # Détection OS, processus, chemins, port
└── display.py      # Affichage terminal
tests/              # pytest
```

Les contributions suivent [CONTRIBUTING.md](CONTRIBUTING.md) ; l'historique des versions est dans
[CHANGELOG.md](CHANGELOG.md).

## Licence

[MIT](LICENSE)
