# Changelog

Toutes les évolutions notables de ce projet sont listées ici.

Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) et le projet respecte
le [versionnage sémantique](https://semver.org/lang/fr/).

## [Non publié]

## [1.1.0] - 2026-12-15

### Corrigé

- **Fichier de config abîmé** : `AdditionalTrackers` était écrit sur plusieurs lignes, ce que
  qBittorrent ne sait pas relire. La valeur tient maintenant sur une ligne, au format QSettings.
- **Réglages sans effet** : le port, les limites de vitesse, UPnP, la pré-allocation et uTP
  étaient écrits sous des clés obsolètes, ignorées depuis qBittorrent 4.4.
- **Sauvegarde perdue** : deux exécutions dans la même minute écrasaient la sauvegarde de
  l'original.
- Écriture désormais atomique ; une clé contenant `:` ou une clé en double ne casse plus la
  lecture.
- `qbittorrent-nox` est détecté ; chemins de config corrigés pour macOS, Linux (XDG, Flatpak) et
  Windows.
- Plus de plantage sur une console non UTF-8 ni sans terminal interactif.
- `--upload 0`, une valeur négative ou `nan` sont refusés ; `--config` avec un chemin introuvable
  renvoie le code 1.

### Ajouté

- `--port` et `--new-port` ; par défaut, le port actuel est conservé.
- `--dry-run` fonctionne sans fermer qBittorrent et n'écrit rien.
- Commande `qbt-optimizer` et `python -m qbt_optimizer`.
- Tests (pytest), CI GitHub Actions (3 OS × 2 versions de Python), lint ruff.

### Modifié

- Projet structuré en paquet installable (`src/`, `pyproject.toml`) ; `requirements.txt` et
  `optimize_qbittorrent.py` sont supprimés.
- `speedtest-cli` devient une dépendance facultative (extra `[speedtest]`).
- Threads I/O : 2 par thread CPU, entre 4 et 32 (au lieu de 4 par thread CPU, jusqu'à 64).
- Python 3.10 minimum.

## [1.0.0] - 2026-04-03

### Ajouté

- Première version : speedtest, trackers publics, ~30 réglages, sauvegarde du fichier.

[Non publié]: https://github.com/smithded/qbittorent-config/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/smithded/qbittorent-config/compare/86142b5...v1.1.0
[1.0.0]: https://github.com/smithded/qbittorent-config/commit/86142b5
