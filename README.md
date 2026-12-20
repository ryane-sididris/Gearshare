# GearShare

Plateforme de prêt de matériel entre étudiants. On peut proposer un objet, voir ceux des autres et les réserver sur un créneau. Projet du module « Fullstack data application » (ESIEE, E5), fait seul.

Trois services, lancés ensemble avec Docker Compose :

- **backend** : API FastAPI en couches (routers, services, repositories), SQLAlchemy 2.0 et migrations Alembic. Port 8000.
- **frontend** : application web en Python (FastAPI et Jinja2), séparée du backend. Elle ne parle qu'à l'API REST. Port 8080.
- **db** : PostgreSQL 16.

Un quatrième conteneur, `migrate`, applique les migrations au démarrage puis s'arrête. Le backend attend qu'il ait fini.

## Lancer le projet

Il faut Docker Desktop.

```
git clone https://github.com/ryane-sididris/Gearshare.git
cd Gearshare
cp .env.example .env
docker compose up --build
```

Ensuite :

- le site : http://localhost:8080
- la documentation de l'API : http://localhost:8000/docs

Le fichier `.env.example` contient des valeurs d'exemple, dont un `JWT_SECRET` factice. Pour autre chose qu'un essai local, génère le tien avec `openssl rand -hex 32` et mets-le dans `.env`. Ce fichier n'est jamais commité.

**La base est vide au départ.** Pour créer un objet ou réserver, il faut d'abord créer un compte (« S'inscrire » dans la barre du haut), puis se connecter. Le mot de passe fait au moins 12 caractères.

## Tests

```
docker compose run --rm backend pytest
```

Les tests tournent sur une base à part, `gearshare_test`, jamais sur la base de développement. La suite refuse de démarrer si le nom de la base ne finit pas par `_test`. Si cette base n'existe pas encore :

```
docker compose exec db psql -U gearshare -d gearshare -c "CREATE DATABASE gearshare_test;"
```

## Ce qui est dans le dépôt

| Dossier ou fichier | Contenu |
|---|---|
| `backend/` | API, modèles, migrations, tests |
| `frontend/` | application web |
| `tp-db/` | travail de la séance 3 : SQL, mesures d'index, review du schéma |
| `docs/` | notes de la séance 4 : migrations, couches, chevauchement des réservations |
| `REVIEW.md` | traces de ma méthode séance par séance : prompts, erreurs de l'agent, ce que j'ai corrigé |
| `SPEC-reservations.md` | spécification écrite avant de faire générer les réservations |
| `AGENTS.md` | instructions données à l'agent (`CLAUDE.md` ne fait que l'importer) |
| `.claude/` | skill `fiche-feature` et agents `planificateur` et `relecteur` |
| `docs/features/` | fiche et plan de chaque feature, avec `docs/templates/` |

## Comment j'ai travaillé

Le code a été écrit avec Claude Code à partir de plans que je validais avant chaque exécution. Je relisais les diffs, et les commits sont tous les miens. Tout est détaillé dans `REVIEW.md`, avec les erreurs trouvées.

## Limites connues

- Tout utilisateur connecté voit toutes les réservations et on peut réserver son propre objet.
- Les messages d'erreur du backend sont en anglais.
- La base garantit moins que ma version de la séance 3 : la contrainte `EXCLUDE` contre le chevauchement n'est pas dans les migrations, seul le service protège.
- Les deux objets d'origine appartiennent à un utilisateur d'essai qui ne peut pas se connecter.
- PostgreSQL 16 au lieu de 17 (choix repris du cours).