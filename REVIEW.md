# REVIEW — Séance 1

## Étapes 0 et 1 : projet de départ et GET /items/{item_id}
Réalisées avec Claude Code en mode Plan (copie du projet de départ, route `GET /items/{item_id}` avec `Path(ge=1)`). Je n'ai pas gardé les prompts de ces deux étapes : la traçabilité détaillée commence à l'étape 2.

## Étape 2 : GET /items (query parameters)
**Outil :** Claude Code (mode Plan)

### Prompt
> TP 1, étape 2 : query parameters. Lis l'énoncé de l'étape 2 dans le TP de la séance 1 [...]. Propose-moi un plan pour ajouter GET /items dans app/main.py avec les paramètres demandés par l'énoncé. Ne modifie aucun fichier pour l'instant. Pour chaque paramètre, explique la contrainte choisie et pourquoi.

### Plan proposé par l'agent
Import de `Query`, route `GET /items` avec `skip` (ge=0), `limit` (ge=1, le=100), `q` et `disponible` (optionnels). Accepté tel quel.

### Écart avec l'énoncé relevé
L'agent a ajouté `ge=1` sur `limit`, alors que l'énoncé ne donne que le maximum. Je l'ai gardé : `limit=0` ne renverrait rien d'utile.

### Prédictions vs résultats
| Requête | Ma prédiction | Résultat réel |
|---|---|---|
| /items?limit=500 | 422 | 422 (le=100) |
| /items?skip=-1 | 422 | 422 (ge=0) |
| /items?disponible=yes | 422 | **200, disponible = true** |
| /items?disponible=oui | 422 | 422 (bool_parsing) |

Erreur : je pensais que seuls `true` et `false` étaient acceptés. Pydantic convertit aussi `yes/no/on/off/1/0`. Cette prédiction venait d'un assistant (hors Claude Code) et je l'avais reprise sans vérifier : c'est le test qui l'a corrigée.

### Décisions pendant la session
J'ai refusé que Claude Code relance un script de test en local : FastAPI n'est installé que dans le conteneur Docker. J'ai testé avec `curl` à la place. J'ai aussi refusé le passage en auto mode pour relire chaque diff.

### Commit
Fait à la main : « Étape 2 : GET /items avec skip, limit, q, disponible ».

## Étape 3 : POST /items (corps de requête Pydantic)
**Outil :** Claude Code (mode Plan)

### Prompt
> TP 1, étape 3 : corps de requête validé avec Pydantic. Lis l'énoncé de l'étape 3 dans seances/seance-1-api du dépôt du cours. Propose-moi un plan pour créer le schéma dans app/schemas/item.py et la route POST /items dans app/main.py, selon l'énoncé. Ne modifie aucun fichier pour l'instant. Pour chaque champ, explique la contrainte choisie, et dis ce que tu comptes renvoyer comme code HTTP. Ne fais ni git commit ni git push.

### Plan proposé par l'agent
Schémas `ItemCreate` (titre min 3 / max 120, description optionnelle max 1000, tarif_jour > 0, disponible = True, `extra="forbid"`) et `ItemRead` (avec id). Route `POST /items` en 201, stockage en mémoire (`FAKE_DB` et `_next_id`), 422 laissé à Pydantic. Accepté tel quel.

### Fichiers modifiés
`app/schemas/item.py`, `app/main.py`.

### Prédictions vs résultats
| Requête | Ma prédiction | Résultat réel |
|---|---|---|
| corps valide | 201 | 201, id = 1 |
| titre "ab" | 422 | 422 (string_too_short) |
| tarif_jour 0 | 422 | 422 (greater_than) |
| champ en trop | 422 | 422 (extra_forbidden) |
| tarif_jour "12" | 201 | 201, converti en 12.0, id = 2 |

La prédiction sur "12" était annoncée dans le plan de l'agent (même piège que disponible=yes à l'étape 2), je ne l'avais pas devinée seul.

### Mon avis / erreurs trouvées
Pas d'erreur de l'agent sur cette étape, le code est conforme au plan. Trois remarques :
- `tarif_jour` est un `float` : pour de l'argent, `Decimal` serait plus sûr (erreurs d'arrondi). Je garde `float` pour ce TP, comme dans l'énoncé.
- `_next_id` est modifié avec `global` : pas sûr si deux requêtes arrivent en même temps, et tout est perdu au redémarrage. Acceptable jusqu'à la séance 3 (base de données).
- L'agent a ajouté `extra="forbid"` et des bornes `max_length` (titre 120, description 1000) que l'énoncé ne demande pas toutes : je les garde car elles évitent des champs mal orthographiés ignorés et des corps démesurés.

### Commit
Fait à la main : « Étape 3 : POST /items avec schéma Pydantic ».

## Étapes 4 et 5 : CRUD complet et découpage en routers
**Outil :** Claude Code (mode Plan)

### Prompt
> TP 1, étapes 4 et 5. Lis l'énoncé dans seances/seance-1-api du dépôt du cours. Propose-moi un seul plan : (4) CRUD complet sur FAKE_DB avec GET /items et GET /items/{id} branchés dessus, PUT, PATCH avec exclude_unset, DELETE en 204, et 404 si l'item n'existe pas ; (5) déplacement des routes dans app/routers/items.py avec main.py allégé. Ne modifie aucun fichier pour l'instant. Ne fais ni git commit ni git push.

### Plan proposé par l'agent
- Étape 4 : schéma `ItemUpdate` (champs optionnels), helper `_get_or_404`, `GET /items` filtré (`q` sur le titre, `disponible`) puis découpé avec `skip` et `limit`, `GET /items/{id}`, `PUT` (remplacement complet via `ItemCreate`), `PATCH` (`exclude_unset=True`), `DELETE` en 204.
- Étape 5 : `APIRouter(prefix="/items", tags=["items"])` dans `app/routers/items.py`, `main.py` réduit à `FastAPI(...)`, `include_router` et `/health`.
- Accepté avec les deux choix par défaut proposés par l'agent (`q` sur le titre seul, `null` refusé sur le PATCH sauf pour `description`).

### Fichiers modifiés
`app/schemas/item.py`, `app/routers/items.py` (nouveau), `app/main.py`.

### Résultats des tests (curl)
| Requête | Résultat réel |
|---|---|
| GET /items/99 | 404, « Item 99 introuvable » |
| POST (disponible: false, description: "Bosch") | 201, id = 1 |
| PATCH {"titre":"Nouveau"} | 200, description et disponible inchangés |
| PATCH {"titre":null} | 422, « ne peut pas être null » |
| PUT {"titre":"Remplace","tarif_jour":7} | 200, description = null et disponible = true |
| GET /items | 200, liste avec l'item 1 |
| DELETE /items/1 | 204, sans corps |
| DELETE /items/1 (2e fois) | 404 |

Prédictions avant test : j'avais prévu les codes attendus (404, 201, 200, 422, 200, 200, 204, 404) et les 8 résultats se sont vérifiés. Le tableau d'attendus m'a été proposé avant le test (par un assistant hors Claude Code), donc je l'ai suivi plutôt que de le déduire seul pour le comportement du PUT.

### Mon avis / erreurs trouvées
- **Trouvaille de l'agent** : il a repéré qu'un `PATCH {"titre": null}` passerait la validation (type `str | None`) et casserait ensuite `ItemRead`. Il a proposé un validateur qui refuse `null`, sauf pour `description`. Je l'ai accepté et le test confirme le 422.
- **Écarts avec l'énoncé acceptés** : `extra="forbid"` sur `ItemUpdate`, `null` refusé sur le PATCH, `q` cherché dans le titre seulement.
- **Piège du PUT** : un champ omis est remis à sa valeur par défaut (`description` à null, `disponible` à true). C'est normal pour un remplacement complet, alors que le PATCH ne change que ce qui est envoyé. Je l'ai vu en vrai avec le test.
- **Mutation en place** : le PATCH modifie directement le dictionnaire de `FAKE_DB`. Ça marchera autrement avec une vraie base (séance 3).
- **Vérification de /docs** : les routes d'items sont regroupées sous le tag items, /health sous monitoring, comme attendu après l'étape 5. Les routes de reservations (étape 6) forment un troisième groupe.

### Décisions pendant la session
J'ai refusé (No) la commande par laquelle Claude Code voulait écrire lui-même une section dans `REVIEW.md` avec des champs vides : j'avais déjà rédigé ma version. Je suis resté en validation manuelle des modifications, sans auto mode, et j'ai relu chaque diff avant d'accepter, notamment `main.py` pour vérifier qu'il ne restait aucune route en double.

### Commits
Faits à la main : « Étape 4 : CRUD complet sur FAKE_DB (PUT, PATCH, DELETE, 404) » et « Étape 5 : routes déplacées dans routers/items.py ».

## Étape 6 : ressource reservations (générée par l'agent)
**Outil :** Claude Code (mode Plan)

### Spécification
`SPEC-reservations.md`, écrite par moi avant la génération et commitée seule (« SPEC : ressource reservations »). J'ai repris le modèle de l'énoncé et ajouté une section « Décisions et hors périmètre ». J'ai aussi retiré de ma première version trois contraintes (routes littérales avant paramétrées, `def` synchrone, aucune dépendance), qui sont des points de contrôle de la review : les écrire dans la SPEC revenait à souffler les réponses à l'agent.

### Prompt
> Lis SPEC-reservations.md à la racine du projet, et app/routers/items.py pour calquer le style. Propose-moi un plan pour créer app/schemas/reservation.py et app/routers/reservations.py selon cette spec, et pour inclure le routeur dans app/main.py. Ne modifie aucun fichier pour l'instant. Ne fais ni git commit ni git push.

### Plan proposé par l'agent
Schéma `ReservationCreate` avec `model_validator(mode="after")` pour les dates, `ReservationRead` avec `Literal["active", "annulee"]`. Routeur avec stockage et helper `_get_or_404` propres, 4 routes. Le plan signalait lui-même deux choix : pas de `skip`, et `item_id` en query avec `ge=1`. Accepté, avec l'instruction de garder ces deux choix.

### Tableau de review
| Point de contrôle | OK / KO | Ce que j'ai corrigé |
|---|---|---|
| Les codes de statut correspondent à la spec (201, 404, 409) | OK | Rien. Vérifié avec curl : 201, 404 et 409 |
| response_model présent sur les 4 routes | OK | Rien. Relu dans le fichier |
| La validation date_fin > date_debut est dans le schéma Pydantic | OK | Rien. `model_validator`, 422 vérifié avec curl |
| Le router n'accède pas au stockage de items | OK | Rien. Il n'importe que le schéma de réservation |
| Pas d'async def sans await | OK | Rien. Toutes les fonctions sont en `def` |
| Aucune dépendance ajoutée dans requirements.txt | OK | Rien. `git diff requirements.txt` est vide |
| Les routes littérales sont déclarées avant les routes paramétrées | OK | Rien. Aucun conflit : chemins ou méthodes différents |
| Réponse cohérente pour POST /reservations/999/annuler | OK | Rien. 404 « Réservation 999 introuvable », et non le 404 générique de FastAPI |

### Retour d'expérience honnête
Je n'ai trouvé aucune erreur de l'agent sur cette étape. Ce résultat s'explique : ma SPEC précisait « validation dans Pydantic, pas de `if` dans le router », ce qui a évité le piège classique du `HTTPException(400)`. Mon contrôle a porté sur le code ligne par ligne, puis sur 7 requêtes curl, pas sur le seul résultat.

Trois points relevés :
- Le 409 de l'annulation est un `if` + `HTTPException` dans le router. Je le considère comme une règle d'état (déjà annulée) et non une validation d'entrée, donc compatible avec la SPEC, mais c'est une zone grise.
- `extra="forbid"` sur `ReservationCreate` et `ge=1` sur le paramètre `item_id` de la liste : choix de l'agent, non demandés par la SPEC. Un `item_id=0` donne un 422 au lieu d'une liste vide.
- `item_id` n'est pas vérifié, donc une réservation sur un item inexistant est acceptée. C'est la conséquence de l'interdiction d'accéder à `FAKE_DB` de items, et une limite à traiter avec la base de données (séance 3).

### Commits
SPEC : « SPEC : ressource reservations ». Code : « Étape 6 : ressource reservations (schéma, router, inclusion) ».

### Pull request
PR #1, « TP 1 : API FastAPI items et reservations », fusionnée avec un commit de fusion (pas de squash) pour garder l'historique des commits.

# REVIEW — Séance 2

## Tests de l'API (pytest, TestClient)
**Outil :** Claude Code (mode Plan, avancé par lots de tests)

### Prompt
> TP 2 : tester l'API de la séance 1. Lis seances/seance-2-tests/tp/README.md et le cours de la séance 2 [...]. Dis-moi d'abord si le README du TP se termine après les « Objectifs du TP » [...]. Puis propose-moi un plan de tests pour mon API (items et reservations), sans modifier aucun fichier.

Le README du TP publié par le prof s'arrête après les objectifs, sans étapes. Le plan vient donc du cours et du `projet-demo` : l'agent me l'a dit en premier. J'ai validé le plan et fait avancer l'agent par lots : préparation, tests des items, tests des reservations, tests des schémas, avec un commit à moi après chaque lot.

### Lots et résultats
| Lot | Contenu | Tests |
|---|---|---|
| 1 | pytest dans le conteneur, fixtures, test de santé | 1 |
| 2 | items (CRUD, pagination, cas d'erreur) | 40 |
| 3 | reservations (création, liste, annulation 404/409) | 31 |
| 4 | schémas Pydantic, sans HTTP | 7 |

Total : 79 tests, tous verts. Couverture : 100 % (128 instructions, aucune manquante) avec `pytest --cov=app --cov-report=term-missing`. C'est au-dessus de l'objectif de 70 à 80 % du cours. Ce chiffre dit seulement que chaque ligne est exécutée : ce sont les mutations ci-dessous qui montrent que les tests détectent vraiment une règle cassée.

### Erreurs de l'agent trouvées à la relecture
- **`.clear` sans parenthèses** dans `reset_all` (`conftest.py`) : la fixture de remise à zéro n'aurait rien vidé et les tests auraient dépendu de leur ordre. J'ai refusé l'écriture, il l'a corrigée.
- **Assertions trop larges** : `"date_fin" in str(response.json()["detail"])` et les `match="date_fin"` ou `match="couleur"` passent même si l'erreur est autre, car Pydantic recopie le corps reçu dans le message. J'ai demandé de vérifier le type d'erreur et un fragment du message.
- **Test valide trop faible** : il vérifiait seulement `date_fin > date_debut`. J'ai demandé de vérifier les trois valeurs.

Ces défauts ont été repérés avec l'aide d'un assistant (Claude, hors Claude Code) pendant la relecture, pas seul.

### Mutations
| # | Mutation | Suite rouge ? | Test qui a échoué |
|---|---|---|---|
| 1 | 409 désactivé (`if False`) | oui | le test du 409 (`test_annuler_une_reservation_deja_annulee_renvoie_409`) |
| 2 | `exclude_unset` retiré | oui | les deux tests du PATCH (un champ modifié, description à null) |
| 3 | `<=` devenu `<` | oui | les deux tests de dates égales (HTTP et schéma) |
| 4 | `extra="forbid"` retiré | oui | cas `couleur` en HTTP et test de schéma |
| 5 | 404 du DELETE retiré | oui | DELETE d'un item absent et DELETE répété (`KeyError`, une 500 en réel) |

Chaque mutation a été annulée par `git restore`, la suite redevenue verte à 79.

### Décisions
- **Compteurs d'id** : `_next_id` global remplacé par `max(FAKE_DB, default=0) + 1`, comme le demande le cours. Si l'on supprime le dernier item, le suivant réutilise son id : avant, les ids ne revenaient jamais. Accepté.
- **Dépendances ajoutées** : `pytest`, `pytest-cov` et `httpx`, justifiées par le TP (le démo les contient). Ça nuance le point « aucune dépendance » de la séance 1.
- **`COPY tests` et montage `./tests`** : le `COPY` fige les tests dans l'image, le montage les recharge à chaque sauvegarde. Même principe que `./app`, à distinguer en séance 7.
- **Limite connue conservée** : un test fige que réserver un `item_id` inexistant est accepté (201), conformément à ma SPEC.

### Commits
Un commit par lot, faits à la main.

### Pull request
PR #2, « TP 2 : tests pytest de l'API (items et reservations) », fusionnée avec un commit de fusion (pas de squash), avec les 7 commits conservés.

# REVIEW — Séance 3

La review du schéma est dans `tp-db/REVIEW-schema.md` : schéma, contraintes testées, expérience de la cascade, transactions, mesures d'index et schéma v2. Les mesures sont dans `tp-db/MESURES.md`. Avancement : TP terminé (étapes 0 à 6).

Le SQL de ce TP est écrit par moi, comme le TP le demande (`01-schema.sql`, `02-seed.sql`, les requêtes, les insertions de test, les `ALTER TABLE` de la cascade, `03-schema-v2.sql`, `tests-contraintes.sql`). Je me suis servi d'un assistant (Claude, hors Claude Code) pour relire mon DDL et mon seed et pour comprendre les messages d'erreur de PostgreSQL, pas pour écrire le SQL.

### Erreurs de manipulation relevées
- J'ai lancé `docker compose down -v && up -d` depuis la racine du dépôt au lieu de `tp-db/`. La commande a visé le `docker-compose.yml` de l'API : elle a supprimé et recréé le conteneur `gearshare-api-1`, sans perte de données (l'API stocke tout en mémoire, sans volume). La base PostgreSQL n'a pas été touchée. Je vérifie désormais avec `pwd` avant tout `down -v`, parce que `ls` ne suffit pas : il y a un `docker-compose.yml` dans les deux dossiers.
- J'ai collé du SQL dans le terminal zsh au lieu de `psql` : rien n'a été exécuté, les erreurs venaient de zsh (`command not found`, `parse error`).
- Le fichier `requetes.sql` a été tronqué lors d'un copier-coller (`syntax error at end of input`) ; je l'ai détecté à l'exécution.

### Commits
Un commit par étape, faits à la main.

### Pull request
PR #3, « TP 3 : PostgreSQL (schéma, requêtes, transactions, index, schéma v2) », fusionnée avec un commit de fusion.

# REVIEW — Séance 4, TP 1

Brancher un frontend sur l'API de la séance 1 (`seances/seance-4-webapp/tp/tp1-frontend.md`, cours 1 de la séance 4). Branche : `tp4-frontend`. Le code a été écrit par Claude Code à partir de plans que j'ai demandés puis validés avant chaque exécution (« propose-moi un plan, sans modifier aucun fichier », puis « lance l'exécution »). L'agent n'a fait aucun `git commit` ni `git push` : les commits sont les miens.

Avancement : TP 1 terminé (étapes 0 à 6).

## Étape 0 : réorganiser le dépôt en `backend/` et `frontend/`

### Prompts
> Lis seances/seance-4-webapp/tp/tp1-frontend.md et seances/seance-4-webapp/cours/cours1-frontend.md dans ~/Documents/fullstack-data-application-2026. Propose-moi un plan pour l'étape 0 uniquement : réorganiser le dépôt en backend/ et frontend/ avec git mv (app, tests, pytest.ini, requirements.txt, Dockerfile vont dans backend/), et adapter docker-compose.yml (service renommé en backend, build sur ./backend, volumes ./backend/app, ./backend/tests et ./backend/pytest.ini). Ne modifie aucun fichier pour l'instant. Dis-moi comment vérifier que mes 79 tests passent toujours sans modification. Ne fais ni git commit ni git push.

> Oui, lance l'exécution. Reste sur la branche actuelle (tp4-frontend), ne crée pas de nouvelle branche. Fais la mesure de référence d'abord, puis le déplacement et le compose, puis la vérification. Montre-moi la sortie de git status et de git diff --stat -M HEAD à la fin. Ne fais ni git commit ni git push.

> Aucune des deux. Ne change rien pour l'instant. Montre-moi la sortie de git branch -a et de git status. Si tp4-frontend n'existe pas, dis-le-moi, je la crée moi-même dans un autre terminal.

> La branche tp4-frontend est maintenant active (je viens de faire le checkout moi-même). Relance git branch --show-current pour le confirmer. Si c'est bon, continue : le déplacement avec git mv, l'adaptation du compose, la vérification. Montre-moi git status et git diff --stat -M HEAD à la fin. Ne fais ni git commit ni git push.

> .gitkeep : non, frontend/ se remplit dès l’étape 1.
> Section de l’étape 0 dans REVIEW.md : pas maintenant. Fais une seule section « Séance 4, TP 1 » pour les étapes 0 à 2, ça évite trois commits de review minuscules. L’incident de branche y aura sa place.

### Plan proposé par l'agent
- `mkdir backend frontend`, puis `git mv app tests pytest.ini requirements.txt Dockerfile backend/` ; `.gitignore`, `docker-compose.yml`, `CLAUDE.md`, `REVIEW.md`, `SPEC-reservations.md` et `tp-db/` restent à la racine.
- Le `Dockerfile` du backend ne change pas : ses `COPY` sont relatifs au contexte de build, qui devient `./backend`. `pytest.ini` non plus (le `WORKDIR` reste `/code`).
- `docker-compose.yml` : service `api` renommé `backend`, `build: ./backend`, trois volumes `./backend/...:/code/...`, même commande uvicorn.
- Vérification : mesure de référence avant (79 passed), puis après `docker compose up --build -d --remove-orphans`, `curl /health`, `docker compose exec backend pytest -q`, et `git status` / `git diff --stat -M HEAD` (que des renommages à 0 ligne modifiée dans `backend/tests/`).

### Fichiers modifiés
- 17 fichiers déplacés par `git mv` (`Dockerfile`, `app/` (8 fichiers), `pytest.ini`, `requirements.txt`, `tests/` (5 fichiers)) vers `backend/`, 0 ligne modifiée.
- `docker-compose.yml` : 5 lignes ajoutées, 5 supprimées.
- Création de `frontend/` (vide, sans `.gitkeep`).

### Vérifications faites
| Contrôle | Résultat |
|---|---|
| Mesure de référence avant déplacement | 79 passed |
| `docker compose config` | valide |
| `curl /health` | `{"status":"ok"}`, 200 |
| `docker compose exec backend pytest -q` après déplacement | 79 passed |
| `git diff --stat -M HEAD` | 17 renommages à 0 ligne, seul `docker-compose.yml` modifié |
| `__pycache__` ignorés | ont suivi les dossiers, racine propre |

### Ce que j'ai refusé ou corrigé
- **Incident de branche.** La session a démarré sur `main` alors que le contexte annonçait `tp4-frontend`. La mesure de référence (79 passed) a été lancée avant que l'agent le remarque, sur `main` : le code était identique, rien n'avait été déplacé. Il s'est arrêté avant tout déplacement et m'a proposé trois options (checkout par lui, continuer sur `main`, ou checkout par moi). J'ai refusé les deux premières (« Aucune des deux. Ne change rien pour l'instant. »), demandé `git branch -a` et `git status`, constaté que `tp4-frontend` existait en local (sans version distante) et fait le checkout moi-même.
- J'ai refusé le `.gitkeep` dans `frontend/`.
- J'ai refusé qu'une section de review soit écrite à l'étape 0 : une seule section pour toute la séance.

### Commit
`f1bb8a0` « TP4-1 étape 0 : dépôt réorganisé en backend/ et frontend/ », fait à la main.

## Étapes 1 et 2 : squelette du frontend et client d'API

### Prompts
> TP 1 de la séance 4, étapes 1 et 2 (tp1-frontend.md et cours1-frontend.md, sections 2.2 à 2.8). Propose-moi un plan, sans modifier aucun fichier, pour : (1) créer l'arborescence frontend/ du TP, avec requirements.txt (fastapi, uvicorn, jinja2, httpx, python-multipart, versions fixées dans le même style que backend/requirements.txt), Dockerfile (celui du backend, port 8080), app/templating.py, app/main.py avec GET / qui redirige vers /items, templates/base.html, templates/erreur.html et static/style.css (section 2.8 du cours) ; (2) ajouter le service frontend au docker-compose.yml (build ./frontend, environment API_BASE_URL=http://backend:8000, démarre après le backend, port 8080, volume ./frontend/app, uvicorn --reload, pas de env_file) ; (3) écrire app/api_client.py : classe ApiClient avec list_items, get_item, create_item, une instance unique api_client, et ApiError avec une méthode messages() qui gère un detail de type chaîne ou liste (loc, msg). Contraintes que le prof vérifiera : aucun appel httpx hors de api_client.py, aucun |safe, pas de JavaScript, aucune adresse de backend en dur. Ne fais ni git commit ni git push.

> Oui, lance l'exécution. 307 pour la redirection de / vers /items me convient (le TP ne précise pas le code). Pour python-multipart, vérifie que la version fixée est compatible avec la version de FastAPI du backend, et dis-moi laquelle tu choisis et pourquoi. Écris les fichiers un par un, dans cet ordre : api_client.py, puis le reste. Ne fais ni git commit ni git push.

### Plan proposé par l'agent
- Écarts signalés d'avance : le `Dockerfile` du frontend ne peut pas être une copie exacte (le backend fait `COPY tests` et `COPY pytest.ini`, qui casseraient le build) ; `api_client.py` doit être écrit avant `main.py` (qui l'importe) ; `routers/items.py` est un router vide en attendant l'étape 3.
- `requirements.txt` aux versions fixées comme le backend (`fastapi==0.115.0`, `uvicorn[standard]==0.30.6`, `httpx==0.27.2`) plus `jinja2` et `python-multipart`, sans SQLAlchemy ni driver PostgreSQL.
- `ApiError.messages()` : chaîne → `[detail]` ; liste (422) → une ligne `champ : message` par erreur, champ = dernier élément de `loc` ; sinon message générique. `_send` durci pour un corps JSON qui n'est pas un dict. Instance unique `ApiClient(base_url=os.environ["API_BASE_URL"])`, avec timeout.
- Service `frontend` dans le compose : `build: ./frontend`, `API_BASE_URL: http://backend:8000` dans `environment:` (pas d'`env_file`), `depends_on: backend`, port 8080, volume `./frontend/app`, `--reload`.

### Fichiers modifiés
Créés : `frontend/requirements.txt`, `frontend/Dockerfile`, `frontend/app/{__init__,api_client,templating,main}.py`, `frontend/app/routers/{__init__,items}.py` (router vide), `frontend/app/templates/{base,erreur}.html`, `frontend/app/static/style.css`. Modifié : `docker-compose.yml` (service `frontend`, 12 lignes ajoutées).

### Vérifications faites
| Contrôle | Résultat |
|---|---|
| Compatibilité `python-multipart` | `0.0.12` retenu (voir ci-dessous) ; installation des 5 dépendances sans conflit ; `Form()` testé, y compris la case absente → `False` |
| Tests du backend | 79 passed |
| `docker compose ps` | backend et frontend `Up` |
| `/static/style.css` | 200 |
| `GET /` | 307 vers `/items` |
| `GET /items` | 404, attendu (route de l'étape 3) |
| `list_items`, `get_item`, `create_item` depuis le conteneur frontend | OK |
| 404 et 422 réels du backend | `messages()` donne `['Item 9999 introuvable']` et `titre : …` / `tarif_jour : …` |
| Cas limites de `messages()` | chaîne, liste, `None`, liste vide, dict : message correct ou générique |
| Expérience `localhost` | `ApiError` 503 (faite avec `docker compose exec -e API_BASE_URL=http://localhost:8000`, sans toucher au compose) |
| Contraintes du prof (`grep`) | aucun `httpx` hors `api_client.py`, aucun `|safe`, aucun `<script`, `localhost`, `:8000`, `http://` dans `frontend/app` ; pas de SQLAlchemy ni `psycopg` ; pas d'`env_file` |

### Ce que j'ai refusé ou corrigé
- J'ai validé le code 307 pour `/` (le TP ne le précise pas).
- J'ai demandé de vérifier la version de `python-multipart` plutôt que de la prendre telle quelle. Choix de l'agent : `0.0.12`. FastAPI 0.115.0 et Starlette 0.38.6 demandent `>=0.0.7` ; Starlette 0.38 importe encore l'ancien nom de module `multipart`, que les versions récentes (0.0.33 disponible) ont renommé en `python_multipart`, et la 0.0.12 est la dernière publiée avant ce renommage.
- Erreurs de l'agent en cours de route, sans conséquence sur le résultat : un premier test avec `-W error` a échoué à cause d'un avertissement `anyio` sans rapport (le même que dans mes tests du backend) et a été relancé ; un `grep --include=*.py` non quoté a échoué sous zsh et a été relancé avec des guillemets.

### Commit
`23ac32d` « TP4-1 étapes 1 et 2 : squelette du frontend et client d'API », fait à la main.

## Étapes 3 et 4 : liste, détail et formulaire de création d'un item

### Prompts
> TP 1 de la séance 4, étapes 3 et 4 (tp1-frontend.md et cours1-frontend.md, sections 2.4, 2.6 et 2.7). Propose-moi un plan, sans modifier aucun fichier, pour : (3) frontend/app/routers/items.py avec GET /items (liste) et GET /items/{item_id} (détail), templates items/list.html (tableau, lien « Proposer un objet » vers /items/new au-dessus) et items/detail.html (titre, description, tarif, statut, lien de retour) ; (4) GET /items/new déclarée AVANT /items/{item_id}, template items/form.html (titre required minlength=3, description textarea, tarif_jour required min=0.01 step=0.01, disponible case à cocher) et POST /items avec Form() : disponible par défaut à False, description vide transmise comme None, redirection 303 vers le détail du nouvel item en cas de succès, et sur un 422 du backend réaffichage du formulaire avec les messages d'erreur au-dessus et les valeurs saisies, code 422 ; les autres ApiError remontent au gestionnaire global de main.py. Contraintes : routes en def (httpx est synchrone), aucun |safe, aucun JavaScript, aucun appel httpx hors de api_client.py, aucune adresse de backend. Dis-moi aussi comment vérifier chaque point demandé par le TP, y compris le titre <b>Test XSS</b>. Ne fais ni git commit ni git push.

> Oui, lance l'exécution, et j'accepte tes deux points de vigilance (tarif_jour en float, /items/0 qui renvoie la page générique). Écris les fichiers un par un : routers/items.py d'abord, puis les trois templates. Après l'écriture, lance toi-même les vérifications de ton plan, étape 3 puis étape 4, et montre-moi chaque sortie. Ne fais ni git commit ni git push.

### Plan proposé par l'agent
- `routers/items.py` : `GET /items`, `GET /items/new` (avant `/items/{item_id}`), `POST /items`, `GET /items/{item_id}`, toutes en `def`.
- `POST /items` : `description or None`, `disponible` à `False` par défaut ; succès → 303 vers `/items/{id}` ; `ApiError` 422 → formulaire réaffiché en 422 avec `exc.messages()` et la saisie ; autre `ApiError` → `raise`.
- Templates avec auto-échappement Jinja2, valeurs dans des attributs entre guillemets doubles, case cochée par défaut sur la page vierge et selon la saisie après erreur.
- Deux points de vigilance soumis à ma décision : `tarif_jour` lu en `float` (un champ vide ou non numérique donnerait un 422 JSON brut de FastAPI, inatteignable depuis un navigateur normal) ; `/items/0` donne la page « Une erreur est survenue » en 422, car le contrôle `ge=1` appartient au backend.
- Plan de vérification point par point (étape 3 : 4 points ; étape 4 : 8 points), plus les `grep` des contraintes et le non-régression du backend.

### Fichiers modifiés
`frontend/app/routers/items.py` (le router vide devient le router complet) ; créés : `templates/items/list.html`, `templates/items/detail.html`, `templates/items/form.html`. Dans la signature de `POST /items`, `tarif_jour` est placé avant `description` : Python interdit un paramètre sans valeur par défaut après un paramètre qui en a une.

### Vérifications faites (avec `curl`)
| Point | Résultat |
|---|---|
| Accueil et liste | 307 vers `/items` ; liste 200 avec le lien « Proposer un objet » |
| Détail `/items/1` | 200 : titre, description, tarif, statut, lien de retour |
| `/items/9999` | 404 avec « Cette page n'existe pas ou plus. » |
| XSS `<b>Test XSS</b>` | affiché `&lt;b&gt;Test XSS&lt;/b&gt;` dans la liste, le détail, le `<h1>` et le `<title>` ; 0 balise brute |
| `/items/new` avant `/items/{item_id}` | 200, formulaire (pas de 422) |
| Création valide | 303, `location: /items/<id>` |
| Rechargement du détail | 3 `GET`, aucun item de plus |
| Case à cocher | sans `disponible` → `false` ; avec `disponible=on` → `true` |
| Description vide | `null` côté backend |
| `tarif_jour=0` | 422, `tarif_jour : Input should be greater than 0`, saisie conservée |
| Titre de 2 caractères | 422, `titre : String should have at least 3 characters` |
| Deux erreurs ensemble | les deux messages, saisie conservée, aucun item créé |
| Échappement de la saisie réaffichée | `"><script>` dans l'attribut et `</textarea><b>` dans le `<textarea>` échappés |
| Backend arrêté | `GET` et `POST /items` → 503 avec la page « service indisponible » |
| `/items/0` | 422, page « Une erreur est survenue. » (point de vigilance accepté) |
| Contraintes du prof (`grep`) | httpx, `|safe`, `<script`/`javascript`/`localhost`/`:8000`/`http://`, `async def` : rien |
| Tests du backend | 79 passed |

### Ce que j'ai refusé ou corrigé
- J'ai accepté les deux points de vigilance (`float` pour `tarif_jour`, `/items/0` en page générique). Conséquence connue : après une erreur, un tarif saisi `0` est réaffiché `0.0`.
- Limite de ces vérifications : tout a été contrôlé sur le HTML brut avec `curl`. Le rendu réel dans le navigateur (gras ou non du titre XSS, validation `required`/`min`, retrait de `min` dans les outils de développement, onglet Réseau, F5 réel après création) n'a pas été vérifié par l'agent. Je l'ai fait ensuite avec l'aide d'un assistant (voir « Mon avis »).
- L'agent a arrêté puis relancé le backend pour tester le 503 : les items en mémoire ont été vidés.

### Commit
`cd6eff1` « TP4-1 étapes 3 et 4 : liste, détail et formulaire de création d'un item », fait à la main.

## Étape 5 : réserver et annuler depuis la page de détail

### Prompts
> TP 1 de la séance 4, étape 5 (tp1-frontend.md et cours1-frontend.md, section 2.7). Propose-moi un plan, sans modifier aucun fichier, pour : (1) ajouter à ApiClient trois méthodes : list_reservations(item_id) → GET /reservations?item_id=, create_reservation(item_id, date_debut, date_fin) → POST /reservations, annuler_reservation(reservation_id) → POST /reservations/{id}/annuler (mon backend n'a pas de PATCH : écart avec l'énoncé à noter) ; (2) compléter items/detail.html : liste des réservations de l'item avec dates et statut, un bouton « Annuler » (formulaire POST, pas un lien, champs cachés statut et item_id) pour chaque réservation active, et un formulaire « Réserver » avec deux champs date obligatoires ; (3) créer routers/reservations.py avec POST /items/{item_id}/reservations (303 vers la page de l'item avec un message de confirmation, sur 422 réaffichage de la page de détail avec messages et dates saisies) et POST /reservations/{reservation_id} (appelle annuler_reservation, 303 vers la page de l'item, et sur un 409 la page affiche « Cette réservation est déjà annulée. » au lieu d'une page d'erreur). Le message de confirmation doit passer par un code fixe dans l'URL (par exemple ?ok=reservation) associé à un texte fixe côté serveur, jamais par du texte arbitraire venant de l'URL. Contraintes que le prof vérifiera : aucun appel httpx hors api_client.py, aucune règle métier dans le frontend (pas de vérification des dates en Python), pas de JavaScript, aucun |safe, aucune adresse de backend en dur, routes en def. Dis-moi comment vérifier chaque point demandé par l'énoncé. Ne fais ni git commit ni git push.

> Oui, lance l'exécution. Pour le champ caché statut : tu le retires, et seul item_id reste. Pour messages() : montre-moi d'abord exactement ce que tu changes, et vérifie que le formulaire d'item de l'étape 4 affiche toujours « titre : ... » et « tarif_jour : ... ». Écris les fichiers un par un (api_client.py, pages.py, reservations.py, main.py, detail.html) et ne fais ni git commit ni git push.

### Plan proposé par l'agent
- Écart avec l'énoncé confirmé en lisant le backend : pas de `PATCH /reservations/{id}` mais `POST /reservations/{id}/annuler` (sans corps ; 200, 404, 409). Le frontend garde l'URL de ressource du TP, `POST /reservations/{reservation_id}`, et son client appelle `/annuler`.
- Champ caché `statut` proposé à la suppression (il n'aurait servi à rien, ou aurait imposé un `if` métier côté frontend) ; `item_id` reste, car en cas de 409 ou 404 le backend ne dit pas vers quel item revenir. `item_id` est typé `int` : la redirection reste `/items/<entier>`.
- Ajustement de `messages()` (constaté sur le vrai backend : un 422 de modèle donne `body : Value error, date_fin doit être postérieure à date_debut`) : ne pas préfixer quand `loc[-1] == "body"` et retirer le préfixe `Value error, `.
- `app/pages.py` : helper `render_item_detail` partagé par `GET /items/{id}` et les deux routes qui réaffichent la page (422, 409), au lieu de dupliquer ou de faire importer un router par un autre. `MESSAGES_OK = {"reservation": ..., "annulation": ...}` : l'URL ne porte qu'un code, le texte est fixe côté serveur, un code inconnu n'affiche rien.
- `list_reservations` avec `limit=100` (le backend plafonne à 100 et vaut 20 par défaut : sans cela la liste serait tronquée en silence).
- Aucune comparaison de dates dans le frontend ; le typage `date` de `Form()` ne fait que convertir la chaîne.

### Fichiers modifiés
Dans l'ordre : `frontend/app/api_client.py` (`messages()` d'abord, puis les trois méthodes et `import date`), `frontend/app/pages.py` (nouveau), `frontend/app/routers/reservations.py` (nouveau), `frontend/app/main.py` (`include_router`), `frontend/app/templates/items/detail.html` (messages, tableau des réservations, boutons « Annuler », formulaire « Réserver »). En plus : `frontend/app/routers/items.py` (le détail passe par `render_item_detail` et lit `?ok=`), annoncé dans le plan mais absent de ma liste de fichiers.

Diff exact de `messages()`, montré avant la suite comme je l'avais demandé :
```diff
-                champ = str(loc[-1]) if loc else None
-                messages.append(f"{champ} : {erreur['msg']}" if champ else str(erreur["msg"]))
+                # loc == ["body"] : erreur du modèle entier (pas d'un champ), rien à préfixer.
+                champ = str(loc[-1]) if loc and loc[-1] != "body" else None
+                msg = str(erreur["msg"]).removeprefix("Value error, ")
+                messages.append(f"{champ} : {msg}" if champ else msg)
```

### Vérifications faites (avec `curl`)
| Point | Résultat |
|---|---|
| Formulaire d'item de l'étape 4 après le changement de `messages()` | affiche toujours `titre : String should have at least 3 characters` et `tarif_jour : Input should be greater than 0` |
| Erreur de modèle | `['date_fin doit être postérieure à date_debut']` |
| Réserver | 303 vers `/items/1?ok=reservation`, message de confirmation et ligne « Active » |
| Rechargement | 3 `GET`, 1 ligne dans le tableau, 1 réservation côté backend |
| Date de fin antérieure, dates égales | 422, `date_fin doit être postérieure à date_debut`, dates conservées, rien créé |
| Annuler | 303 vers `?ok=annulation`, statut « Annulée », plus de bouton |
| Double annulation | 409, « Cette réservation est déjà annulée. » dans la page de l'item (pas la page générique), backend inchangé |
| Message par code | `ok=reservation` et `ok=annulation` affichent le texte fixe ; texte libre, `<script>` encodé, `ok=` : rien, rien reflété |
| Réservation 999 | 404 |
| `POST /items/9999/reservations` | 303 puis page 404 (le backend accepte un `item_id` inexistant : limite connue de ma SPEC) |
| `item_id=abc` (hors navigateur) | 422 natif de FastAPI |
| Backend arrêté | `POST` réserver et annuler → 503 |
| Contraintes du prof (`grep`) | httpx hors `api_client.py`, `|safe`, `<script`/`javascript`/`localhost`/`:8000`/`http://`/`onclick`, `async def`, comparaison de dates, `name="statut"` : rien |
| Non-régression | 79 tests du backend passent ; `/items`, `/items/new`, `/items/1` en 200, `/items/9999` en 404 |

### Ce que j'ai refusé ou corrigé
- **Écart avec l'énoncé noté par moi** dans le prompt : le backend n'a pas de `PATCH`, l'annulation est un `POST /reservations/{id}/annuler`.
- **Champ caché `statut` retiré** à ma demande : seul `item_id` reste. Mon prompt initial demandait `statut` et `item_id`.
- **`messages()`** : j'ai demandé de voir le diff avant la suite et de revérifier le formulaire d'item de l'étape 4.
- Limite de ces vérifications : HTML brut avec `curl`. Le bouton Précédent et F5 réels ne sont pas vérifiés par l'agent ; le rejeu du `POST` en `curl` simule le renvoi du formulaire et donne bien le 409. Je les ai faits ensuite dans le navigateur (voir « Mon avis »).
- Un redémarrage du backend (pour le test du 503) a vidé les items et réservations en mémoire.

### Commit
`0e3fb62` « TP4-1 étape 5 : réservation et annulation depuis la page de détail », fait à la main.

## Étape 6 : observer les limites

Faite dans le navigateur, avec l'onglet Réseau, après coup. Les contrôles dans Chrome ont été exécutés avec l'aide d'un assistant (Claude, hors Claude Code), alors que Claude Code n'avait vérifié qu'avec `curl`.

- **Backend arrêté** (`docker compose stop backend`) : `GET /items`, `GET /items/1` et `POST /items` répondent **503** avec la page « Le service est momentanément indisponible. Réessayez dans un instant. », jamais une stack trace.
- **Backend relancé** (`docker compose start backend`) : `GET /items` répond 200 avec « Aucun objet pour le moment. », et l'item d'avant donne un 404. Les données en mémoire ont été perdues, alors que le frontend n'a rien perdu puisqu'il ne stocke rien. C'est ce que règle le TP 2 avec PostgreSQL.
- Limite : après un `POST` en panne, la saisie du formulaire est perdue (on arrive sur la page d'erreur).

## Retour sur la séance

### Écarts avec l'énoncé du TP
- Annulation : `POST /reservations/{id}/annuler` côté backend au lieu de `PATCH /reservations/{id}` avec `{"statut": "annulee"}` ; champ caché `statut` supprimé, `item_id` conservé.
- `frontend/Dockerfile` : celui du backend sans les `COPY tests` et `pytest.ini` (inexistants dans le frontend), port 8080. L'énoncé dit de ne changer que le port, ce qui est inexact.
- Expérience du `localhost` (étape 2) : faite avec `docker compose exec -e API_BASE_URL=http://localhost:8000` au lieu de modifier le compose, ce qui prouve la même chose sans rien avoir à remettre.
- Ajouts hors arborescence du TP : `frontend/app/pages.py` (helper de rendu partagé) et un ajustement de `ApiError.messages()` (erreurs de modèle sans préfixe `body`, sans `Value error, `).

### Mon avis / erreurs trouvées
- **J'ai validé les écritures de l'étape 3 à la chaîne**, sans relire chaque diff, puis relu le code après coup (diff complet de la branche sur GitHub). Pour l'étape 5, j'ai relu chaque proposition avant d'accepter.
- **Contrôles faits dans le navigateur après coup** (avec l'aide d'un assistant, hors Claude Code) : titre `<b>Test XSS</b>` affiché en texte, balises visibles, dans la liste et le détail ; `/items/9999` en 404 ; tarif `0` et titre de 2 caractères (attributs `min` et `minlength` retirés) refusés par le backend, saisie conservée et aucun item créé ; création valide redirigée vers le détail, un seul item après F5 ; réservation, F5 (une seule ligne), dates incohérentes, annulation, double annulation en 409 après « Précédent », codes `?ok=` inconnus sans effet.
- **Ce que l'agent a bien fait** : il s'est arrêté sur l'incident de branche au lieu de deviner ; il a vérifié la compatibilité de `python-multipart` avant de fixer une version ; il a signalé d'avance que le `Dockerfile` du backend ne pouvait pas être copié tel quel ; il a testé le format réel du 422 avant d'ajuster `messages()` ; le message de confirmation passe par un code fixe (`?ok=`), pas par du texte venu de l'URL.
- **Limites relevées** : `tarif_jour` revient en `0.0` après une erreur (flottant) ; `removeprefix("Value error, ")` dépend d'un libellé interne de Pydantic ; la liste est limitée à 20 items, sans pagination ; les messages d'erreur du backend sont affichés en anglais ; `/items/abc` renvoie sans doute un JSON brut du frontend, puisque la route déclare `item_id: int` (lecture du code, non testé).


# REVIEW — Séance 4, TP 2

Backend en couches sur PostgreSQL (`seances/seance-4-webapp/tp/tp2-backend-db.md`). Branche `tp4-backend-db`, PR #6 fusionnée avec un commit de fusion. Le détail est dans `docs/` : `review-migrations.md`, `choix-migrations.md`, `cas-tests-chevauchement.md`, `review-couches.md`.

Le code a été écrit par Claude Code à partir de plans que j'ai demandés puis validés (« propose-moi un plan, sans modifier aucun fichier », puis exécution). Un assistant (Claude, hors Claude Code) m'a aidé à décider, à relire les diffs et à rédiger une partie de ces documents. Les commits sont les miens : l'agent n'a fait ni `git commit` ni `git push`.

## Ce qui a été fait
| Étapes | Contenu |
|---|---|
| 0-1 | arborescence en couches, dépendances, `.gitignore`, configuration, session, `get_db`, `.env.example` |
| 2-3 | modèles SQLAlchemy traduits de mon schéma de la séance 3, Alembic, migration initiale |
| 3bis | renommage de colonne : migration générée (qui échoue), corrigée à la main, puis annulée |
| 4 | verticale `items` (exceptions, schémas, repository, service, router), gestionnaire d'exceptions global |
| 5 | N+1 : 22 requêtes avant, 2 après `selectinload` |
| 6 | service `migrate` ; vérifié depuis un clone de GitHub, avec une migration cassée exprès |
| 6.4 | frontend : `owner_id` ajouté, changements de contrat notés |
| 7 | verticale `reservations`, requête de chevauchement (jointives acceptées), `PATCH` pour l'annulation |
| 7.5 | frontend : `borrower_id`, 409 sur le formulaire, statut « Terminée » |

## Erreurs et refus pendant la séance
- **Chemin ambigu** : l'agent affichait `app/core/config.py` parce que son dossier de travail était devenu `backend/`. J'ai demandé `pwd` et un chemin absolu avant d'accepter.
- **`Write` complet de `docker-compose.yml` refusé** : le service `frontend` y était abîmé (`--port 8000` à la place de `8080`, `build`, `ports` et `environment` manquants). Refait en modifications ciblées.
- **`find /` refusé** : l'agent cherchait les fichiers du TP parce que mon prompt ne donnait pas leur chemin. Mon prompt était en cause.
- **Plans corrigés avant exécution** : `float` gardé pour `tarif_jour` (refusé, `Decimal`), suppression de `PUT` (refusée), base temporaire pour comparer les schémas (refusée).
- **Erreurs de manipulation** : prompt collé dans le terminal `zsh` au lieu de Claude Code, `ROLLBACK;` ignoré par `psql` parce que tapé sur la ligne d'un `\d`, commandes `docker` collées dans `psql`.

## Écarts avec l'énoncé
- `Numeric(10, 2)` au lieu de `(8, 2)` (fidèle à mon schéma de la séance 3), `Integer` au lieu de `BigInteger`.
- `postgres:16` (modèle du cours 2) alors que `PRESENTATION.md` dit 17.
- Six routes pour `items` au lieu de cinq (j'ai gardé `PUT`).
- `03-schema-v2.sql` (avis, tags, `EXCLUDE` de non-chevauchement) non traduit : la base ne protège plus contre deux réservations qui se chevauchent.
- Mes 79 tests de la séance 2 non rebranchés : 7 passed, 72 errors.

## Prédiction contre réel
- 3bis : mes trois réponses étaient justes.
- N+1 : j'avais prédit 23 requêtes, la mesure donne 22 (deux items du même propriétaire, déjà chargé dans la session).

## Mon avis
- Ce qui m'a le plus appris, c'est de voir les choses se produire : la migration de renommage qui échoue sur `NOT NULL` (ce qui m'a protégé), le N+1 sans aucune boucle dans mon code, et `migrate` en `Exited (1)` avec `backend` en `Created` quand je casse une migration.
- Ce que je ferais autrement : toujours donner les chemins complets dans mes prompts.
- Limites que je connais : `owner_id` et `borrower_id` inexistants donnent une 500, `owner_id=1` et `borrower_id=1` sont en dur dans le frontend en attendant la séance 5.