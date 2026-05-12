# FSJEST Timetable (Odoo 17)

Addon Odoo 17 (Community) pour la **gestion d’emplois du temps académique** : patterns de semaines A/B, exceptions datées, gestion enseignants/salles/groupes, workflow de demandes de changement, portail et export PDF (MVP).

## Contenu du repository

- `Odoo-DPT/fsjest_timetable/` : addon Odoo principal (`fsjest_timetable`)
- `docker-compose.yml` : stack locale **Odoo 17 + PostgreSQL**
- `_bmad-odoo-output/` : artefacts générés (planning/architecture/tests/docs)
- `package.json` : dépendance utilitaire (`bmad-odoo`) utilisée pour générer des artefacts

## Prérequis

- Docker Desktop (Windows)
- Git

## Démarrage rapide (Docker)

1. Démarrer la stack :

```bash
docker compose up -d
```

2. Ouvrir Odoo :

- URL : `http://localhost:8069`

3. Créer une base de données (écran Odoo) puis installer l’addon :

- Aller dans **Apps**
- Retirer le filtre **Apps** si nécessaire
- Rechercher `FSJEST Timetable` (module : `fsjest_timetable`)
- Cliquer **Install**

L’addon est monté dans le conteneur via :

- `./Odoo-DPT` -> `/mnt/extra-addons`

## Structure de l’addon

Addon : `Odoo-DPT/fsjest_timetable`

Dépendances Odoo (voir `__manifest__.py`) :

- `base`, `mail`, `portal`, `website`, `calendar`, `resource`

## Conseils Git (important)

- **Ne commite pas** `node_modules/` sur GitHub.
- Si `node_modules/` est déjà présent localement, ajoute un `.gitignore` et retire-le de l’index Git.

`.gitignore` minimal recommandé :

```gitignore
node_modules/
*.pyc
__pycache__/
.odoo/
.DS_Store
```

## Publier sur GitHub (push)

Dans le dossier du projet :

```bash
git init
git add .
git commit -m "Initial commit"

git branch -M main
git remote add origin https://github.com/<ton-user>/<ton-repo>.git
git push -u origin main
```

## Nom de repository proposé

Recommandé (clair et standard) :

- `odoo17-fsjest-timetable`

Alternatives :

- `fsjest-odoo-timetable`
- `fsjest-timetable-odoo17`

## Licence

- LGPL-3 (voir `Odoo-DPT/fsjest_timetable/__manifest__.py`)
