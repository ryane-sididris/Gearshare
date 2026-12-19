# AGENTS.md — GearShare

Plateforme de prêt de matériel entre étudiants (projet solo, module ESIEE E5).

## Stack
- Backend : FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, JWT (PyJWT), pytest.
- Frontend : FastAPI + Jinja2, séparé du backend ; il ne parle qu'à l'API REST.
- Base : PostgreSQL 16. Tout tourne avec Docker Compose (db, migrate, backend, frontend).

## Arborescence
- `backend/app/routers/` : HTTP seulement (routes, dépendances, codes de statut).
- `backend/app/services/` : logique métier et règles d'autorisation.
- `backend/app/repositories/` : accès à la base, aucune règle métier.
- `backend/app/models/` (tables) et `schemas/` (Pydantic, validation entrée/sortie).
- `backend/app/core/` : `config.py`, `security.py`, `exceptions.py` ; `api/deps.py` : `get_db`, `get_current_user`.
- `backend/app/main.py` : routers + gestionnaire global des exceptions métier.
- `backend/alembic/versions/` : migrations ; `backend/tests/` : tests.
- `frontend/app/` : `routers/`, `templates/`, `api_client.py`.
- `docs/` : notes et fiches ; `REVIEW.md` : traces de ma méthode.

## Commandes
- Démarrer : `docker compose up --build` (site :8080, API et docs :8000/docs).
- Tests : `docker compose run --rm backend pytest` (base `gearshare_test`, jamais la base de dev).
- Créer une migration : `docker compose run --rm backend alembic revision --autogenerate -m "message"`, puis relire le fichier généré.
- Appliquer les migrations : `docker compose run --rm migrate` (équivaut à `alembic upgrade head`).

## Conventions
- Logique métier dans les services ; routers fins ; repositories sans règle.
- Validation des entrées dans les schémas Pydantic, pas dans des `if` du router.
- Les services lèvent des exceptions métier (`core/exceptions.py` : `RessourceIntrouvable`, `ConflitMetier`, `AccesRefuse`), qui ne connaissent pas HTTP. Seul `main.py` les traduit en codes.
- Codes HTTP : 201 création, 204 suppression, 401 jeton absent ou invalide, 403 `AccesRefuse`, 404 `RessourceIntrouvable`, 409 `ConflitMetier`, 422 validation. Ordre des contrôles : 404, puis 403, puis 409.
- Règles garanties aussi par la base quand c'est possible (`UNIQUE`, `CHECK`, clé étrangère), contraintes nommées.
- Identité (emprunteur, propriétaire) toujours tirée du jeton via `CurrentUser`.
- Messages d'erreur et noms métier en français.
- Tests nommés `test_ac_<story>_<critère>_<description>` (ex. `test_ac_01_1_emprunteur_note_un_pret_termine`) : un test par critère d'acceptation, qui doit passer au rouge si on casse la règle.
- Une migration par changement de schéma, non destructrice, `downgrade` écrit.

## Interdits
- Aucun secret dans le code ni dans un fichier commité (config via `.env`, modèle : `.env.example`).
- Ne jamais afficher ni modifier `.env`.
- Ne jamais modifier une migration déjà appliquée : en écrire une nouvelle.
- Ne jamais lire l'identité (`owner_id`, `borrower_id`) dans le corps d'une requête.
- Jamais de `git commit` ni de `git push` : c'est moi qui commite.
- Rien en dehors du périmètre demandé (fichiers hors plan).
