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