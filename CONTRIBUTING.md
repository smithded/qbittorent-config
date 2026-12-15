# Contribuer

## Mettre en place l'environnement

```bash
git clone https://github.com/smithded/qbittorent-config.git
cd qbittorent-config
python -m venv .venv
# Windows : .venv\Scripts\activate    Linux/macOS : source .venv/bin/activate
pip install -e ".[dev]"
```

## Avant chaque commit

```bash
ruff format .
ruff check .
pytest
```

La CI lance ces mêmes commandes sur Windows, Linux et macOS.

## Règles du projet

- **Ne jamais abîmer la config de l'utilisateur.** Toute valeur écrite doit tenir sur une seule
  ligne (format QSettings), et toute modification de `config.py` doit être couverte par un test
  de lecture/écriture dans `tests/test_config.py`.
- **Clés qBittorrent** : n'ajouter une clé dans `settings.py` qu'après l'avoir vérifiée dans un
  vrai `qBittorrent.ini` ou dans le code source de qBittorrent, et indiquer dans la PR la version
  de qBittorrent concernée.
- `settings.py` reste pur : pas d'I/O, pas d'effets de bord.

## Messages de commit

Format [Conventional Commits](https://www.conventionalcommits.org/fr/) :
`type(portée): résumé à l'impératif`, puis un corps qui explique **le problème constaté**,
**la correction**, et ce qui a été **vérifié**.

Types : `feat`, `fix`, `refactor`, `test`, `docs`, `ci`, `chore`, `style`.

## Publier une version

1. Mettre à jour `__version__` dans `src/qbt_optimizer/__init__.py`.
2. Déplacer la section « Non publié » du `CHANGELOG.md` sous le nouveau numéro de version.
3. Commit `chore(release): vX.Y.Z`, puis tag annoté `vX.Y.Z`.
