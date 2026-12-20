# REVIEW — Séance 1

## Étapes 0 et 1 : projet de départ et GET /items/{item_id}
Faites avec Claude Code en mode Plan : copie du projet de départ et route `GET /items/{item_id}` avec `Path(ge=1)`. Je n'ai pas gardé les prompts de ces deux étapes.

## Étape 2 : GET /items (query parameters)
**Outil :** Claude Code, mode Plan.

**Prompt (résumé) :** plan pour ajouter `GET /items` avec les paramètres de l'énoncé, sans modifier de fichier, en expliquant la contrainte de chaque paramètre.

**Plan de l'agent :** `skip` (ge=0), `limit` (ge=1, le=100), `q` et `disponible` optionnels. Accepté tel quel.

**Écart avec l'énoncé :** l'agent a ajouté `ge=1` sur `limit`, que l'énoncé ne demande pas. Je l'ai gardé, `limit=0` ne renverrait rien d'utile.

**Prédictions :** j'avais prévu 422 pour `limit=500`, `skip=-1`, `disponible=yes` et `disponible=oui`. Trois étaient justes. `disponible=yes` renvoie 200 (true), car Pydantic accepte aussi yes, no, on, off, 1 et 0. Cette prédiction venait d'un assistant (hors Claude Code), je l'avais reprise sans vérifier et c'est le test qui l'a corrigée.

**Décision :** j'ai refusé que Claude Code relance un script de test en local, car FastAPI n'est installé que dans le conteneur Docker. J'ai testé avec `curl`.

**Commit :** « Étape 2 : GET /items avec skip, limit, q, disponible ».

## Étape 3 : POST /items (corps de requête Pydantic)
**Outil :** Claude Code, mode Plan.

**Prompt (résumé) :** plan pour le schéma dans `app/schemas/item.py` et la route `POST /items`, avec la contrainte de chaque champ et le code HTTP prévu.

**Plan de l'agent :** `ItemCreate` (titre de 3 à 120 caractères, description de 1000 au plus, tarif_jour > 0, disponible à True, `extra="forbid"`), `ItemRead` avec l'id, et `POST /items` en 201 avec un stockage en mémoire (`FAKE_DB`). Accepté tel quel.

**Fichiers modifiés :** `app/schemas/item.py` et `app/main.py`.

**Résultats :** corps valide 201 (id 1), titre "ab" 422, tarif 0 422, champ en trop 422, tarif "12" accepté et converti en 12.0. Toutes mes prédictions étaient justes. Celle sur "12" était déjà dans le plan de l'agent, je ne l'avais pas devinée seul.

**Mon avis :** pas d'erreur de l'agent sur cette étape. Trois remarques :
- `tarif_jour` est un `float`. Pour de l'argent, `Decimal` serait plus sûr. Je garde `float` pour ce TP, comme dans l'énoncé.
- `_next_id` est modifié avec `global`. Ce n'est pas sûr si deux requêtes arrivent en même temps, et tout est perdu au redémarrage. Acceptable jusqu'à la base de données.
- `extra="forbid"` et les bornes `max_length` ne sont pas toutes demandées par l'énoncé. Je les garde, elles évitent les champs mal orthographiés et les corps démesurés.

**Commit :** « Étape 3 : POST /items avec schéma Pydantic ».

## Étapes 4 et 5 : CRUD complet et découpage en routers
**Outil :** Claude Code, mode Plan.

**Prompt (résumé) :** un seul plan pour le CRUD complet sur `FAKE_DB` (PUT, PATCH avec `exclude_unset`, DELETE en 204, 404 si l'item n'existe pas), puis le déplacement des routes dans `app/routers/items.py` avec un `main.py` allégé.

**Plan de l'agent :** schéma `ItemUpdate`, helper `_get_or_404`, `GET /items` filtré et paginé, `PUT` (remplacement complet via `ItemCreate`), `PATCH`, `DELETE`. Puis `APIRouter(prefix="/items")` et un `main.py` réduit à `include_router` et `/health`. Accepté avec les deux choix par défaut de l'agent : `q` cherche dans le titre seulement, et `null` est refusé sur le PATCH sauf pour `description`.

**Fichiers modifiés :** `app/schemas/item.py`, `app/routers/items.py` (nouveau), `app/main.py`.

**Résultats (curl) :**
| Requête | Résultat |
|---|---|
| GET /items/99 | 404 |
| POST valide | 201, id 1 |
| PATCH {"titre":"Nouveau"} | 200, le reste est inchangé |
| PATCH {"titre":null} | 422 |
| PUT {"titre":"Remplace","tarif_jour":7} | 200, description à null et disponible à true |
| DELETE /items/1 | 204, puis 404 la seconde fois |

J'avais prévu les bons codes, mais le tableau d'attendus m'avait été proposé avant le test par un assistant (hors Claude Code). Je l'ai suivi au lieu de le déduire seul pour le comportement du PUT.

**Mon avis :**
- L'agent a repéré qu'un `PATCH {"titre": null}` passerait la validation puis casserait `ItemRead`. Il a proposé un validateur qui refuse `null` sauf pour `description`. Le test confirme le 422.
- Le PUT remet à leur valeur par défaut les champs omis, alors que le PATCH ne change que ce qui est envoyé. Je l'ai vu en vrai avec le test.
- Le PATCH modifie directement le dictionnaire `FAKE_DB`. Ça marchera autrement avec une vraie base.

**Décisions :** j'ai refusé la commande par laquelle Claude Code voulait écrire lui-même une section dans `REVIEW.md`, j'avais déjà rédigé la mienne. J'ai relu chaque diff avant d'accepter, notamment `main.py` pour vérifier qu'il ne restait aucune route en double.

**Commits :** « Étape 4 : CRUD complet sur FAKE_DB (PUT, PATCH, DELETE, 404) » et « Étape 5 : routes déplacées dans routers/items.py ».

## Étape 6 : ressource reservations (générée par l'agent)
**Outil :** Claude Code, mode Plan.

**Spécification :** `SPEC-reservations.md`, écrite par moi avant la génération et commitée seule. J'ai repris le modèle de l'énoncé et ajouté une section « Décisions et hors périmètre ». J'ai retiré de ma première version trois contraintes (routes littérales avant paramétrées, `def` synchrone, aucune dépendance), car ce sont des points de contrôle de la review et les écrire dans la SPEC revenait à souffler les réponses à l'agent.

**Prompt (résumé) :** lire la SPEC et `app/routers/items.py` pour calquer le style, puis proposer un plan pour `schemas/reservation.py` et `routers/reservations.py`, sans modifier de fichier.

**Plan de l'agent :** `ReservationCreate` avec un `model_validator` pour les dates, `ReservationRead`, un routeur avec son propre stockage et 4 routes. Il signalait deux choix : pas de `skip`, et `item_id` en query avec `ge=1`. Accepté en gardant ces deux choix.

**Tableau de review :**
| Point de contrôle | OK / KO | Ce que j'ai corrigé |
|---|---|---|
| Codes de statut conformes à la spec (201, 404, 409) | OK | Rien. Vérifié avec curl |
| `response_model` sur les 4 routes | OK | Rien. Relu dans le fichier |
| Validation `date_fin > date_debut` dans le schéma Pydantic | OK | Rien. 422 vérifié avec curl |
| Le router n'accède pas au stockage de items | OK | Rien. Il n'importe que le schéma de réservation |
| Pas d'`async def` sans `await` | OK | Rien. Toutes les fonctions sont en `def` |
| Aucune dépendance ajoutée | OK | Rien. `git diff requirements.txt` est vide |
| Routes littérales avant les routes paramétrées | OK | Rien. Aucun conflit |
| `POST /reservations/999/annuler` cohérent | OK | Rien. 404 « Réservation 999 introuvable » |

**Retour :** je n'ai trouvé aucune erreur de l'agent sur cette étape. Ma SPEC disait « validation dans Pydantic, pas de `if` dans le router », ce qui a évité le piège classique du `HTTPException(400)`. J'ai relu le code ligne par ligne puis lancé 7 requêtes curl. Trois points relevés :
- Le 409 de l'annulation est un `if` avec `HTTPException` dans le router. Je le considère comme une règle d'état et pas comme une validation d'entrée, donc compatible avec la SPEC, mais c'est une zone grise.
- `extra="forbid"` sur `ReservationCreate` et `ge=1` sur `item_id` sont des choix de l'agent. Un `item_id=0` donne un 422 au lieu d'une liste vide.
- `item_id` n'est pas vérifié, donc une réservation sur un item inexistant est acceptée. C'est une limite à traiter avec la base de données.

**Commits :** « SPEC : ressource reservations » puis « Étape 6 : ressource reservations (schéma, router, inclusion) ».

**Pull request :** PR #1, « TP 1 : API FastAPI items et reservations », fusionnée avec un commit de fusion (pas de squash).

# REVIEW — Séance 2

## Tests de l'API (pytest, TestClient)
**Outil :** Claude Code, mode Plan, avancé par lots de tests.

**Prompt (résumé) :** dire d'abord si le README du TP se termine après les « Objectifs », puis proposer un plan de tests pour mon API (items et reservations) sans modifier de fichier.

Le README du TP s'arrête après les objectifs, sans étapes. Le plan vient donc du cours et du `projet-demo`, et l'agent me l'a dit en premier. J'ai validé le plan et fait avancer l'agent par lots, avec un commit à moi après chaque lot.

**Lots et résultats :**
| Lot | Contenu | Tests |
|---|---|---|
| 1 | pytest dans le conteneur, fixtures, test de santé | 1 |
| 2 | items (CRUD, pagination, cas d'erreur) | 40 |
| 3 | reservations (création, liste, annulation 404 et 409) | 31 |
| 4 | schémas Pydantic, sans HTTP | 7 |

Total : 79 tests, tous verts, couverture de 100 % (128 instructions). Ce chiffre dit seulement que chaque ligne est exécutée. Ce sont les mutations plus bas qui montrent que les tests détectent vraiment une règle cassée.

**Erreurs de l'agent trouvées à la relecture :**
- `.clear` sans parenthèses dans `reset_all` (`conftest.py`) : la fixture de remise à zéro n'aurait rien vidé et les tests auraient dépendu de leur ordre. J'ai refusé l'écriture et il l'a corrigée.
- Assertions trop larges : `"date_fin" in str(response.json()["detail"])` et les `match="date_fin"` ou `match="couleur"` passent même si l'erreur est autre, car Pydantic recopie le corps reçu dans le message. J'ai demandé de vérifier le type d'erreur et un fragment du message.
- Test de réservation valide trop faible : il vérifiait seulement `date_fin > date_debut`. J'ai demandé de vérifier les trois valeurs.

Ces défauts ont été repérés avec l'aide d'un assistant (hors Claude Code), pas seul.

**Mutations :**
| # | Mutation | Suite rouge ? | Test qui a échoué |
|---|---|---|---|
| 1 | 409 désactivé (`if False`) | oui | le test du 409 |
| 2 | `exclude_unset` retiré | oui | les deux tests du PATCH |
| 3 | `<=` devenu `<` | oui | les deux tests de dates égales |
| 4 | `extra="forbid"` retiré | oui | le cas `couleur` en HTTP et le test de schéma |
| 5 | 404 du DELETE retiré | oui | DELETE d'un item absent et DELETE répété (une 500 en réel) |

Chaque mutation a été annulée avec `git restore`, et la suite est repassée à 79.

**Décisions :**
- `_next_id` global remplacé par `max(FAKE_DB, default=0) + 1`, comme le demande le cours. Si l'on supprime le dernier item, le suivant réutilise son id. Accepté.
- Dépendances ajoutées : `pytest`, `pytest-cov` et `httpx`, justifiées par le TP.
- `COPY tests` fige les tests dans l'image, le montage `./tests` les recharge à chaque sauvegarde. Même principe que `./app`.
- Limite conservée : un test fige que réserver un `item_id` inexistant est accepté (201), conformément à ma SPEC.

**Commits :** un par lot, faits à la main.

**Pull request :** PR #2, « TP 2 : tests pytest de l'API (items et reservations) », fusionnée avec un commit de fusion, avec les 7 commits conservés.

# REVIEW — Séance 3

La review du schéma est dans `tp-db/REVIEW-schema.md` (schéma, contraintes testées, cascade, transactions, mesures d'index, schéma v2). Les mesures sont dans `tp-db/MESURES.md`.

Le SQL de ce TP est écrit par moi, comme le TP le demande : `01-schema.sql`, `02-seed.sql`, les requêtes, les insertions de test, les `ALTER TABLE` de la cascade, `03-schema-v2.sql` et `tests-contraintes.sql`. Je me suis servi d'un assistant (hors Claude Code) pour relire mon DDL et mon seed et pour comprendre les messages d'erreur de PostgreSQL, pas pour écrire le SQL.

### Erreurs de manipulation
- J'ai lancé `docker compose down -v && up -d` depuis la racine du dépôt au lieu de `tp-db/`. La commande a visé le `docker-compose.yml` de l'API et a recréé le conteneur de l'API, sans perte de données puisqu'il stocke tout en mémoire. La base PostgreSQL n'a pas été touchée. Je vérifie maintenant avec `pwd` avant tout `down -v`, parce qu'il y a un `docker-compose.yml` dans les deux dossiers.
- J'ai collé du SQL dans le terminal zsh au lieu de `psql`. Rien n'a été exécuté, les erreurs venaient de zsh.
- Le fichier `requetes.sql` a été tronqué lors d'un copier-coller (`syntax error at end of input`). Je l'ai détecté à l'exécution.

**Commits :** un par étape, faits à la main.

**Pull request :** PR #3, « TP 3 : PostgreSQL (schéma, requêtes, transactions, index, schéma v2) », fusionnée avec un commit de fusion.

# REVIEW — Séance 4, TP 1

Brancher un frontend sur l'API de la séance 1. Branche `tp4-frontend`. Le code a été écrit par Claude Code à partir de plans que j'ai demandés puis validés (« propose-moi un plan, sans modifier aucun fichier », puis « lance l'exécution »). L'agent n'a fait aucun `git commit` ni `git push`, les commits sont les miens.

## Étape 0 : réorganiser le dépôt en backend/ et frontend/

**Prompt (résumé) :** plan pour déplacer l'API dans `backend/` avec `git mv`, adapter `docker-compose.yml` (service `backend`, build `./backend`, trois volumes) et vérifier que mes 79 tests passent sans modification.

**Plan de l'agent :** `git mv app tests pytest.ini requirements.txt Dockerfile backend/`, le `Dockerfile` inchangé (ses `COPY` sont relatifs au contexte de build), et un compose avec le service renommé, `build: ./backend` et les volumes `./backend/...`.

**Vérifications :** 79 tests passent avant et après le déplacement, `/health` répond 200, et `git diff --stat -M HEAD` montre 17 renommages sans ligne modifiée, plus `docker-compose.yml`.

**Ce que j'ai refusé ou corrigé :**
- Incident de branche : la session a démarré sur `main` alors que le contexte annonçait `tp4-frontend`. La mesure de référence est partie sur `main`, le code était identique et rien n'avait été déplacé. L'agent s'est arrêté avant de modifier quoi que ce soit et m'a proposé trois options. J'ai refusé les deux premières, vérifié avec `git branch -a` que `tp4-frontend` existait en local et fait le checkout moi-même.
- Pas de `.gitkeep` dans `frontend/`.
- Pas de section de review à l'étape 0, une seule pour toute la séance.

**Commit :** `f1bb8a0`, « TP4-1 étape 0 : dépôt réorganisé en backend/ et frontend/ ».

## Étapes 1 et 2 : squelette du frontend et client d'API

**Prompt (résumé) :** plan pour créer `frontend/` (requirements, Dockerfile, templating, `main.py` avec `/` qui redirige vers `/items`, `base.html`, `erreur.html`, `style.css`), ajouter le service `frontend` au compose, et écrire `api_client.py` avec une méthode `ApiError.messages()` qui gère un `detail` en chaîne ou en liste. Contraintes de l'énoncé : `httpx` seulement dans `api_client.py`, pas de `|safe`, pas de JavaScript, pas d'adresse de backend en dur.

**Plan de l'agent :** il a signalé trois choses d'avance. Le `Dockerfile` du frontend ne peut pas être une copie exacte de celui du backend (`COPY tests` et `COPY pytest.ini` casseraient le build). `api_client.py` doit être écrit avant `main.py`, qui l'importe. `routers/items.py` reste un router vide en attendant l'étape 3.

**Fichiers :** `requirements.txt`, `Dockerfile`, `templating.py`, `main.py`, `api_client.py`, le router vide, `base.html`, `erreur.html`, `style.css`, et le service `frontend` dans `docker-compose.yml`.

**Vérifications :** 79 tests du backend toujours verts, `style.css` en 200, `GET /` en 307 vers `/items`, `/items` en 404 (attendu, la route arrive à l'étape 3). Le client d'API fonctionne depuis le conteneur du frontend, et `messages()` donne les bons textes sur un vrai 404 et un vrai 422. Avec `localhost` à la place de `backend` comme adresse, le client renvoie un 503. Les `grep` des contraintes de l'énoncé ne trouvent rien.

**Ce que j'ai refusé ou corrigé :**
- J'ai validé le code 307 pour la redirection, l'énoncé ne le précise pas.
- J'ai demandé de vérifier la version de `python-multipart` avant de la fixer. L'agent a retenu `0.0.12`, parce que Starlette 0.38 importe encore l'ancien nom de module et que les versions récentes l'ont renommé.
- Erreurs de l'agent sans conséquence : un premier test avec `-W error` a échoué à cause d'un avertissement `anyio` sans rapport, et un `grep --include=*.py` non entre guillemets a échoué sous zsh. Les deux ont été relancés.

**Commit :** `23ac32d`, « TP4-1 étapes 1 et 2 : squelette du frontend et client d'API ».

## Étapes 3 et 4 : liste, détail et formulaire de création d'un item

**Prompt (résumé) :** plan pour `GET /items`, `GET /items/{item_id}`, `GET /items/new` (déclarée avant `/items/{item_id}`) et `POST /items` avec `Form()`, plus les gabarits liste, détail et formulaire. Le `POST` doit transmettre une description vide comme `None`, rediriger en 303 vers le détail, et sur un 422 du backend réafficher le formulaire avec les messages et la saisie. Toutes les routes en `def`.

**Plan de l'agent :** il a soumis deux points de vigilance que j'ai acceptés. `tarif_jour` est lu en `float`, donc un champ non numérique donnerait un 422 JSON brut de FastAPI, impossible à atteindre depuis un navigateur normal. Et `/items/0` affiche la page générique d'erreur, car le contrôle `ge=1` appartient au backend. Conséquence connue : après une erreur, un tarif saisi `0` est réaffiché `0.0`.

**Fichiers :** `routers/items.py`, `items/list.html`, `items/detail.html`, `items/form.html`.

**Vérifications (curl) :** liste en 200 avec le lien « Proposer un objet », `/items/9999` en 404, titre `<b>Test XSS</b>` affiché sous la forme `&lt;b&gt;` (rien de brut dans le HTML), création valide en 303 vers le détail, aucun doublon au rechargement, case décochée envoyée comme `false`, description vide envoyée comme `null`, tarif 0 et titre de 2 caractères en 422 avec la saisie conservée, saisie réaffichée correctement échappée, backend arrêté en 503. Les 79 tests passent toujours.

**Limite de ces vérifications :** tout a été contrôlé sur le HTML brut avec `curl`. Le rendu dans le navigateur (titre XSS, retrait de `min`, onglet Réseau, F5 après création) n'a pas été vérifié par l'agent. Je l'ai fait ensuite avec l'aide d'un assistant (voir « Mon avis »).

**Commit :** `cd6eff1`, « TP4-1 étapes 3 et 4 : liste, détail et formulaire de création d'un item ».

## Étape 5 : réserver et annuler depuis la page de détail

**Prompt (résumé) :** plan pour ajouter à `ApiClient` la liste, la création et l'annulation de réservations, compléter `detail.html` (tableau des réservations, bouton « Annuler » en formulaire POST, formulaire « Réserver »), et créer `routers/reservations.py`. Les erreurs 422 et 409 doivent s'afficher sur la page de l'item. Le message de confirmation passe par un code fixe dans l'URL, jamais par du texte venu de l'URL. Aucune règle métier dans le frontend.

**Plan de l'agent :**
- Mon backend n'a pas de `PATCH /reservations/{id}` mais `POST /reservations/{id}/annuler`. L'écart avec l'énoncé est noté et le client appelle `/annuler`.
- Le champ caché `statut` est inutile, j'ai demandé de le retirer. `item_id` reste, typé `int`, pour savoir où rediriger.
- `app/pages.py` contient le rendu de la page de détail, partagé par trois routes.
- `list_reservations` demande `limit=100`, sinon la liste serait tronquée à 20 en silence.
- Un 422 de modèle donnait `body : Value error, date_fin doit être postérieure à date_debut`. `messages()` ne préfixe plus quand l'erreur porte sur le modèle entier, et retire le préfixe `Value error, `. J'ai demandé de voir ce changement avant la suite et de revérifier que le formulaire d'item affiche toujours `titre : ...` et `tarif_jour : ...`.

**Vérifications (curl) :** réserver en 303 avec le message de confirmation, une seule ligne après rechargement, dates incohérentes ou égales en 422 avec les dates conservées, annulation en 303, double annulation en 409 « Cette réservation est déjà annulée. » sur la page de l'item, codes `?ok=` inconnus ou malveillants sans effet, backend arrêté en 503. Les 79 tests passent toujours.

**Commit :** `0e3fb62`, « TP4-1 étape 5 : réservation et annulation depuis la page de détail ».

## Étape 6 : observer les limites

Faite dans le navigateur, avec l'onglet Réseau, avec l'aide d'un assistant (hors Claude Code). Claude Code n'avait vérifié qu'avec `curl`.
- Backend arrêté : `GET /items`, `GET /items/1` et `POST /items` répondent 503 avec la page « Le service est momentanément indisponible », jamais une trace d'erreur.
- Backend relancé : la liste est vide et l'item d'avant donne un 404. Les données en mémoire sont perdues alors que le frontend n'a rien perdu, puisqu'il ne stocke rien. C'est ce que règle le TP 2.
- Limite : après un `POST` en panne, la saisie du formulaire est perdue.

## Retour sur la séance

**Écarts avec l'énoncé :**
- Annulation par `POST /reservations/{id}/annuler` au lieu de `PATCH /reservations/{id}`, et champ caché `statut` supprimé.
- Le `Dockerfile` du frontend n'a pas les `COPY tests` et `pytest.ini`. L'énoncé dit de ne changer que le port, ce qui est inexact.
- L'expérience du `localhost` a été faite avec `docker compose exec -e API_BASE_URL=http://localhost:8000`, ce qui prouve la même chose sans toucher au compose.
- Ajouts hors arborescence du TP : `pages.py` et l'ajustement de `ApiError.messages()`.

**Mon avis :**
- J'ai validé les écritures de l'étape 3 à la suite, sans relire chaque diff, puis relu le code après coup. Pour l'étape 5, j'ai relu chaque proposition avant d'accepter.
- Contrôles faits ensuite dans le navigateur, avec l'aide d'un assistant : titre `<b>Test XSS</b>` affiché en texte, `/items/9999` en 404, tarif 0 et titre de 2 caractères refusés par le backend (en retirant `min` et `minlength` dans les outils de développement), un seul item après F5, réservation, dates incohérentes, annulation, double annulation en 409 après « Précédent », codes `?ok=` inconnus sans effet.
- L'agent a bien fait plusieurs choses : il s'est arrêté sur l'incident de branche au lieu de deviner, il a vérifié `python-multipart` avant de fixer la version, il a signalé le problème du `Dockerfile` d'avance, et il a testé le format réel du 422 avant d'ajuster `messages()`.
- Limites relevées : `tarif_jour` revient en `0.0` après une erreur, `removeprefix("Value error, ")` dépend d'un libellé interne de Pydantic, la liste est limitée à 20 items sans pagination, les messages du backend sont affichés en anglais, et `/items/abc` renvoie sans doute un JSON brut du frontend (lecture du code, non testé).

**Pull request :** PR #5, « TP 4 (séance 4), TP 1 : frontend séparé branché sur l'API », fusionnée avec un commit de fusion (pas de squash).

# REVIEW — Séance 4, TP 2

Backend en couches sur PostgreSQL. Branche `tp4-backend-db`, PR #6 fusionnée avec un commit de fusion. Le détail est dans `docs/` : `review-migrations.md`, `choix-migrations.md`, `cas-tests-chevauchement.md` et `review-couches.md`.

Le code a été écrit par Claude Code à partir de plans que j'ai demandés puis validés. Un assistant (hors Claude Code) m'a aidé à décider, à relire les diffs et à rédiger une partie de ces documents. L'agent n'a fait ni `git commit` ni `git push`, les commits sont les miens.

## Ce qui a été fait
| Étapes | Contenu |
|---|---|
| 0-1 | arborescence en couches, dépendances, `.gitignore`, configuration, session, `get_db`, `.env.example` |
| 2-3 | modèles SQLAlchemy traduits de mon schéma de la séance 3, Alembic, migration initiale |
| 3bis | renommage de colonne : migration générée (qui échoue), corrigée à la main, puis annulée |
| 4 | verticale `items` (exceptions, schémas, repository, service, router), gestionnaire d'exceptions global |
| 5 | N+1 : 22 requêtes avant, 2 après `selectinload` |
| 6 | service `migrate`, vérifié depuis un clone de GitHub avec une migration cassée exprès |
| 6.4 | frontend : `owner_id` ajouté, changements de contrat notés |
| 7 | verticale `reservations`, requête de chevauchement (jointives acceptées), `PATCH` pour l'annulation |
| 7.5 | frontend : `borrower_id`, 409 sur le formulaire, statut « Terminée » |

## Erreurs et refus pendant la séance
- **Chemin ambigu :** l'agent affichait `app/core/config.py` parce que son dossier de travail était devenu `backend/`. J'ai demandé `pwd` et un chemin absolu avant d'accepter.
- **`Write` complet de `docker-compose.yml` refusé :** le service `frontend` y était abîmé (`--port 8000` à la place de `8080`, `build`, `ports` et `environment` manquants). Refait en modifications ciblées.
- **`find /` refusé :** l'agent cherchait les fichiers du TP parce que mon prompt ne donnait pas leur chemin. Mon prompt était en cause.
- **Plans corrigés avant exécution :** `float` gardé pour `tarif_jour` (refusé, `Decimal`), suppression de `PUT` (refusée), base temporaire pour comparer les schémas (refusée).
- **Erreurs de manipulation :** prompt collé dans le terminal zsh au lieu de Claude Code, `ROLLBACK;` ignoré par `psql` parce que tapé sur la ligne d'un `\d`, commandes `docker` collées dans `psql`.

## Écarts avec l'énoncé
- `Numeric(10, 2)` au lieu de `(8, 2)`, fidèle à mon schéma de la séance 3, et `Integer` au lieu de `BigInteger`.
- `postgres:16` (modèle du cours 2) alors que `PRESENTATION.md` dit 17.
- Six routes pour `items` au lieu de cinq, j'ai gardé `PUT`.
- `03-schema-v2.sql` (avis, tags, `EXCLUDE` de non-chevauchement) n'est pas traduit. La base ne protège plus contre deux réservations qui se chevauchent.
- Mes 79 tests de la séance 2 ne sont pas rebranchés : 7 passent, 72 sont en erreur.

## Mon avis
- Ce qui m'a le plus appris, c'est de voir les choses se produire : la migration de renommage qui échoue sur `NOT NULL` (ce qui m'a protégé), le N+1 sans aucune boucle dans mon code, et `migrate` en `Exited (1)` avec `backend` en `Created` quand je casse une migration.
- Ce que je ferais autrement : toujours donner les chemins complets dans mes prompts.
- Limites que je connais : `owner_id` et `borrower_id` inexistants donnent une 500, et `owner_id=1` et `borrower_id=1` sont en dur dans le frontend en attendant la séance 5.

# REVIEW — Séance 5

Sécuriser l'application : comptes, JWT, propriété, tests et connexion côté frontend. Branche `tp5-auth`. Même méthode qu'avant : Claude Code écrit à partir de plans que j'ai demandés puis validés, un assistant (hors Claude Code) m'aide à décider et à relire. Les commits sont les miens.

## Ce qui a été fait
| Étapes | Contenu |
|---|---|
| 0-1 | `PyJWT`, `JWT_SECRET` (le backend refuse de démarrer sans lui), hachage PBKDF2 avec 600 000 itérations, 20 tests |
| 2-3 | inscription, connexion, JWT (`sub`, `iat`, `exp`, algorithme explicite), 8 tests JWT en plus |
| 4-5 | `get_current_user`, routes protégées, propriété vérifiée dans le service (403) |
| 6 | base de test, fixtures, mes 79 tests adaptés, matrice d'autorisation : 167 tests |
| 7 | connexion côté frontend : cookie, pages de connexion et d'inscription, déconnexion, gestion du 401, formulaires avec jeton |
| 8 | trois failles exploitées |
| 9 | relecture finale et recherche de secrets |

## Ce que j'ai observé
- **La faille avant correction :** avec le jeton de Bob, `DELETE /items/28` (l'item d'Alice) a répondu 204. Après la vérification de propriété, 403, et l'item existe toujours.
- **Expérience de l'étape 6 :** en retirant la protection de `DELETE /items/{id}`, 5 tests sur 167 échouent. La suite protège donc cette route.
- **Étape 7, deux fenêtres :** Alice dans une fenêtre normale et Bob en navigation privée ont chacun créé un item. En base, les propriétaires sont 23 et 24, le jeton n'est donc pas partagé. Dans Chrome, le cookie `access_token` a bien `HttpOnly` et `SameSite=Lax`.
- **Étape 8.1 :** avec `JWT_SECRET=secret`, un jeton forgé avec le `sub` de Bob a été accepté, l'API m'a pris pour Bob. PyJWT prévient lui-même que la clé est trop courte (6 octets). Avec le vrai secret remis, le jeton forgé n'est plus accepté. Si mon vrai secret était commité, n'importe qui pourrait forger un jeton pour n'importe quel utilisateur.
- **Étape 8.2 :** je ne l'ai pas rejouée à la main. Mon premier essai a échoué parce que j'ai lancé la connexion juste après avoir recréé le backend, avant qu'il soit prêt. Le refus d'un jeton expiré est couvert par `test_security.py`.
- **Étape 8.3 :** le jeton d'un utilisateur supprimé donne 200 avant la suppression et 401 après. `get_current_user` relit l'utilisateur en base.
- **Recherche de secrets :** `git log --all --oneline -- .env` n'affiche rien, `.env` n'a jamais été commité. Les lignes du `git grep` sont des noms de variables, des mots de passe de test factices et des substitutions `${...}`. Seule faiblesse : `tp-db/docker-compose.yml` contient un mot de passe de développement en clair.

## Écarts avec l'énoncé et choix
- Le gestionnaire d'exceptions remonte la hiérarchie des classes. Une sous-classe de `ConflitMetier` donne bien un 409, ce qui corrige la limite que j'avais notée à la séance 4.
- Les emails sont passés en minuscules à l'inscription et à la connexion. L'énoncé ne le demande pas, mais sinon `Alice@x.fr` et `alice@x.fr` seraient deux comptes.
- `OAuth2PasswordBearer` est configuré avec `auto_error=False`, pour qu'un jeton absent donne le même 401 que les autres cas.
- Envoyer `owner_id` dans le corps donne 422 et pas 201 comme l'énoncé le suggère, parce que mes schémas refusent les champs inconnus.
- La suite de tests refuse de s'exécuter si le nom de la base de test ne finit pas par `_test`.
- La page de détail d'un item reste publique. Sans cookie, elle n'appelle pas `GET /reservations` et affiche « Connectez-vous pour réserver ».

## Limites que je connais
- Tout utilisateur connecté voit toutes les réservations, avec leur `borrower_id`.
- On peut réserver son propre item, aucune règle ne l'interdit.
- Deux inscriptions simultanées avec le même email donneraient une 500 à cause de la contrainte `UNIQUE`.
- Le temps de réponse de `/auth/login` n'est pas égalisé entre un email inconnu et un mauvais mot de passe.
- Un tiers qui clique sur « Annuler » arrive sur une page d'erreur générale et pas sur la page de l'item.
- Les messages d'erreur du backend sont affichés en anglais.
- Mes deux items d'origine appartiennent à l'utilisateur d'essai (id 1), qui ne peut pas se connecter.

## Mon avis
- Ce qui m'a le plus appris, c'est de voir la faille avant de la corriger (204 puis 403) et le jeton forgé avec un secret faible.
- Ce que je ferais autrement : attendre que le backend soit prêt avant d'enchaîner une commande qui en dépend.

**Pull request :** PR #7, fusionnée avec un commit de fusion (pas de squash).

# REVIEW — Séance 6

Développer une feature avec un agent : outiller le dépôt, puis livrer les avis sur les prêts de la fiche jusqu'à la fusion. Branche `feature/avis`, PR #10. Les documents de la feature sont dans `docs/features/avis/` (`fiche.md`, `plan.md`).

Même méthode qu'avant : Claude Code écrit, je valide chaque plan et je relis les diffs, un assistant (hors Claude Code) m'aide à décider et à relire. Les commits sont les miens.

## Étape 0 : AGENTS.md
**Prompt (résumé) :** proposer un `AGENTS.md` de 60 lignes au plus, tiré de mon code réel (stack, arborescence, commandes, conventions, interdits), et réduire `CLAUDE.md` à `@AGENTS.md`.

**Ce que j'ai changé :** j'ai fait retirer la section « Traces » qu'il avait reprise de mon ancien `CLAUDE.md`. Je n'utilise plus Claude Code pour écrire `REVIEW.md`, et le fichier doit rester court. L'interdiction de `git commit` et `git push` reste dans les interdits. Résultat : 44 lignes.

**Vérifié :** dans une conversation neuve, je lui ai demandé sans lire aucun fichier quelle commande lance les tests et ce qui lui est interdit. Il a tout donné et a précisé que ça venait d'`AGENTS.md` chargé par `CLAUDE.md`.

**Pourquoi court :** il est chargé dans chaque conversation, donc chaque ligne coûte du contexte tout le temps. Une procédure qui sert rarement va dans un skill.

## Étapes 1 et 2 : skill et agents
- **Skill `fiche-feature`** : j'ai ajouté trois règles au point de départ du TP. Chaque user story a au moins un critère de refus, les critères ne citent ni route ni code HTTP, et la fiche reste en « brouillon » car c'est moi qui la valide. L'agent a proposé d'autres règles que j'ai gardées : un seul comportement par critère, rien d'inventé, ni plan ni code.
- **Agents `planificateur` et `relecteur`** : en lecture seule (`Read, Grep, Glob`). Le relecteur a aussi `Bash`, limité par un filtre aux tests, à `git diff` contre `main` et à `git status`. J'ai accepté ces deux commandes git en plus des tests, sinon il ne voit pas le diff.
- **Remarque de l'agent que j'ai gardée :** lancer les tests démarre aussi le service `migrate`, donc une migration de la branche est appliquée à la base de dev pendant la revue. Je l'ai accepté, puisqu'elle l'est de toute façon pendant l'implémentation.

## Étape 3 : la fiche
J'ai laissé le skill me poser ses questions par séries et j'ai répondu. Il a écrit trois user stories (clôturer un prêt, laisser un avis, voir la note d'une annonce). Après mes décisions, la fiche compte 39 critères.

- **Prérequis trouvés :** il a relevé qu'aucun code ne passe une réservation à « terminée ». Honnêtement, je l'avais un peu aidé en répondant « je ne crois pas que ce soit possible ». Il a trouvé seul trois autres prérequis : le site ne sait pas qui est connecté, il doit savoir si une réservation a déjà un avis, et la métrique n'est pas mesurable avec les données actuelles.
- **Erreur de l'agent corrigée :** il parlait de réservations « en attente » ou « acceptées ». Mon application n'a que trois statuts (active, annulée, terminée).
- **Mes décisions :** moyenne sur la seule annonce (plus simple, l'avis porte autant sur le matériel que sur le prêteur, la moyenne par prêteur passe en V2), calculée à chaque consultation, clôture par une action dédiée, cascade gardée si l'annonce est supprimée (risque noté), avis refusé si l'emprunteur est aussi le propriétaire.

## Étape 4 : le plan
Le premier plan ne passait pas la checklist du TP sur deux points, et j'en ai profité pour régler trois autres choses :
- Il commençait par une étape de mesure de la métrique, qui n'est pas du code de la feature. Elle est passée en « Hors plan ».
- L'ordre n'allait pas de la base vers le frontend : le bouton du site arrivait avant la table des avis.
- Deux avis envoyés en même temps donnaient une 500. Le service traduit maintenant l'erreur d'unicité en 409, avec un test.
- Un commentaire fait d'espaces est traité comme vide.
- La traçabilité donnait un nom de test à des critères vérifiés à la main. Ils indiquent maintenant « recette manuelle ».

## Étape 5 : l'implémentation
Huit étapes, une par commit, sauf les étapes 4 et 5 qui partagent un commit parce qu'elles touchent les mêmes fichiers.

**Ce qui s'est mal passé :**
- Au début de l'étape 1, l'agent modifiait les fichiers avec un script Python au lieu de son outil d'édition, donc je ne voyais pas les diffs. Je lui ai demandé d'utiliser l'outil d'édition pour la suite.
- Sa commande de tests est restée bloquée 8 minutes. Ce n'était pas le code : Docker Desktop était figé, même `docker ps` ne répondait plus. Je l'ai forcé à quitter et relancé.
- J'ai commité l'étape 1 avant que les tests aient tourné. Ils sont passés ensuite sans correction, mais l'ordre n'était pas le bon.
- Le chemin des tests qu'on avait donné (`backend/tests/...`) était faux dans le conteneur, qui monte les tests dans `tests/`.

**Ce que l'agent a bien fait :** il a généré la migration avec `--no-deps` pour ne pas l'appliquer avant ma relecture, et il a corrigé seul des tests qui annulaient la transaction entière (point de sauvegarde). La migration crée la table `avis` avec `UNIQUE` sur la réservation, `CHECK` sur la note et le commentaire, cinq contraintes nommées et un `downgrade`. Elle ne touche aucune table existante.

## Étape 6 : la revue
Le relecteur a travaillé dans une conversation neuve, pour ne pas hériter des angles morts de l'implémentation. Il n'a trouvé aucun défaut bloquant. Dans un premier passage, son filtre a refusé `pytest` et il a raisonné sans lancer les tests. Le second passage a bien exécuté les 221 tests.

- **Corrigé :** l'ordre 403 avant 409 n'était pas testé (un tiers sur une réservation terminée ou active), le nettoyage du commentaire non plus, ni le champ en trop. Un message d'erreur était en anglais.
- **Écarté :** la concurrence entre clôture et annulation (rare, à traiter avec un verrou), les fichiers hors plan (ce sont les livrables du TP 6), une fonction dupliquée et la documentation de la note dans `/docs` (cosmétique).

**Mutations :**
| Mutation | Tests au rouge |
|---|---|
| contrôle de l'emprunteur retiré | 2 (le tiers qui note) |
| contrainte `UNIQUE` retirée | 1 (les deux avis simultanés) |
| contrôle du propriétaire retiré dans la clôture | 3 (emprunteur et tiers qui clôturent) |

Chaque mutation fait échouer au moins un test. Le test du second avis reste vert sans `UNIQUE`, parce que le service détecte le doublon avant la base. C'est le test des avis simultanés qui protège la contrainte.

## Étape 7 : la recette
Jouée dans le navigateur avec trois comptes (propriétaire, emprunteur, tiers) : bouton « Clôturer » pour le propriétaire seul, réservation affichée « Terminée », formulaire d'avis pour l'emprunteur seul, formulaire disparu après l'envoi, « Note : 4.0 / 5 (1 avis) » visible sans être connecté, commentaire affiché nulle part. 226 tests verts.

## Limites que je connais
- La note s'affiche « 4.0 » et pas « 4 ».
- Le bouton « Annuler » reste affiché à tous les connectés (limite de la séance 5, le backend refuse un tiers).
- Un prêteur peut effacer une mauvaise note en supprimant son annonce, ou ne pas clôturer un prêt qui s'est mal passé.
- Je travaille seul : la PR n'a pas été relue par un coéquipier, seulement par l'agent relecteur puis par moi.

## Mon avis
- Ce qui m'a le plus servi, c'est de relire le plan avant de coder. Le premier plan avait deux erreurs que j'aurais retrouvées bien plus tard dans le code.
- Le relecteur en contexte vierge a trouvé des tests manquants que l'agent qui avait écrit le code ne voyait pas.
- Ce que je ferais autrement : vérifier que les tests ont vraiment tourné avant de commiter, et regarder Docker dès qu'une commande ne répond plus.

**Pull request :** PR #10, fusionnée avec un commit de fusion (pas de squash).

## Deuxième feature : « Mes prêts »

Même chemin que pour les avis, sur la branche `feature/historique`, PR #13. Fiche et plan dans `docs/features/mes-prets/`. Le sujet prévoit de « consulter son historique de prêts », et l'application ne le permettait pas : il fallait ouvrir chaque annonce.

**Ce qui a été fait :** une page « Mes prêts » avec deux listes, mes emprunts et les prêts de mon matériel (titre de l'annonce, dates, statut, et pour un prêt terminé si un avis a été laissé). Consultation seule. Une route `GET /reservations/mes-prets` qui tire l'identité du jeton, sans migration. Cinq étapes, un commit chacune.

**Fiche :** le skill a trouvé seul les prérequis (la réservation ne donnait pas le titre de l'annonce, n'était ni filtrée ni triée comme il fallait, et la liste était plafonnée à 100). Mes décisions : une seule route pour les deux listes, le titre fourni par l'API pour éviter un appel par annonce, aucun plafond, le statut suffit sans sous-groupes.

**Plan :** j'ai fait retirer une étape qui ajoutait des tests au frontend (pytest, faux backend, changements du compose et du README). C'était un chantier à part, et les critères du site sont vérifiés par la recette, comme pour les avis. L'agent avait bien prévu de déclarer `/reservations/mes-prets` avant `/{reservation_id}`, sinon on obtient un 422.

**Pendant l'implémentation :** l'agent a affiché « Aucun avis » sur des réservations actives, ce qui prêtait à confusion. Je lui ai fait afficher la mention seulement pour un prêt terminé, comme le dit la fiche. Il a aussi affirmé au départ que des corrections n'étaient pas commitées sur une autre branche, ce qui était faux : ma branche était propre, il s'appuyait sur un ancien contexte.

**Revue :** rien sur le backend. Le test du tri à date égale pouvait rester vert sans le tri par id. Il a été renforcé, puis vérifié en retirant ce tri : 4 tests passent au rouge. Le relecteur a aussi signalé que son filtre de commandes avait laissé passer une commande préfixée par `cd`. C'est une faille de mon filtre, notée et pas corrigée.

**Recette :** jouée avec trois comptes, tout conforme. 256 tests verts.

**Erreur de manipulation :** en nettoyant le clone de vérification, j'ai supprimé le volume de ma base de dev (même piège qu'à la séance 3, un `down -v` dans le mauvais dossier). Ce n'étaient que des données d'essai, recréées par un script, mais je vérifie maintenant avec `pwd` avant tout `down -v`.

**Clone neuf :** en vérifiant `main` depuis un clone propre, 191 tests étaient en erreur, parce que la base `gearshare_test` n'existait pas (je l'avais créée à la main à la séance 5). Corrigé par un script d'initialisation de PostgreSQL (PR #12). Depuis, un clone neuf passe tous les tests sans commande manuelle.

**Pull request :** PR #13, fusionnée avec un commit de fusion (pas de squash).
