# ⚡ qBittorrent Optimizer

> Configure automatiquement qBittorrent avec les paramètres optimaux en une seule commande.

---

## 🎯 Ce que fait ce script

- 🔍 **Détecte ta vitesse d'upload** automatiquement (speedtest intégré)
- 📡 **Récupère les meilleurs trackers** publics en temps réel (XIU2 + newTrackon)
- ⚙️ **Applique 30+ paramètres** optimaux (connexion, protocole, performance)
- 💾 **Sauvegarde** automatique de ta config avant modification
- 🖥️ **Multi-plateforme** — Windows, Linux, macOS

## 📋 Prérequis

- Python 3.8+
- qBittorrent installé (fermé pendant l'exécution du script)

## 🚀 Installation

```bash
git clone https://github.com/ton-user/qbittorent-config.git
cd qbittorent-config
pip install -r requirements.txt
```

## 📖 Utilisation

### Mode automatique (recommandé)

```bash
python optimize_qbittorrent.py
```

Le script va :
1. Vérifier que qBittorrent est fermé
2. Mesurer ta vitesse d'upload automatiquement
3. Télécharger les trackers les plus fiables
4. Appliquer tous les paramètres
5. Afficher un résumé

### Mode manuel

```bash
# Fournir la vitesse d'upload manuellement
python optimize_qbittorrent.py --upload 5.0

# Spécifier le chemin du fichier .ini
python optimize_qbittorrent.py --config "C:\Users\...\qBittorrent.ini"

# Voir les changements sans les appliquer
python optimize_qbittorrent.py --dry-run
```

## 📁 Structure du projet

```
qbt_optimizer/
├── cli.py          # Arguments CLI + orchestration
├── speedtest.py    # Test de vitesse automatique
├── trackers.py     # Fetch intelligent des trackers publics
├── config.py       # Lecture/écriture du fichier .ini
├── settings.py     # Paramètres optimaux (fonctions pures)
├── system.py       # Détection OS, processus, CPU
└── display.py      # Affichage terminal (couleurs, résumé)
```

## 🔧 Paramètres optimisés

| Catégorie | Paramètres |
|---|---|
| **Connexion** | Port aléatoire sécurisé, UPnP/NAT-PMP, limites upload/download |
| **BitTorrent** | DHT, PeX, LSD, encryption, choking algorithm |
| **Performance** | I/O threads (auto CPU), pré-allocation disque, file d'attente intelligente |
| **Trackers** | 20+ trackers publics ajoutés automatiquement à chaque torrent |

## 🌐 Sources des trackers

Les trackers sont récupérés en temps réel depuis (avec fallback en cascade) :

1. **[XIU2/TrackersListCollection](https://github.com/XIU2/TrackersListCollection)** — agrège et valide quotidiennement
2. **[newTrackon](https://newtrackon.com)** — monitoring live de l'uptime
3. **Liste intégrée** — fallback si hors-ligne

## ⚠️ Notes importantes

- **Ferme qBittorrent** avant de lancer le script (sinon tes modifications seront écrasées)
- Une **sauvegarde horodatée** est créée automatiquement avant chaque modification
- Le script ne touche **jamais** aux torrents en cours, seulement à la configuration

## 📄 Licence

MIT
