# REVIEW — Séance 1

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
- **Vérification de /docs** : [à compléter : routes regroupées sous le tag items, /health sous monitoring].

### Décisions pendant la session
J'ai refusé (No) la commande par laquelle Claude Code voulait écrire lui-même une section dans `REVIEW.md` avec des champs vides : j'avais déjà rédigé ma version. Je suis resté en validation manuelle des modifications, sans auto mode, et j'ai relu chaque diff avant d'accepter, notamment `main.py` pour vérifier qu'il ne restait aucune route en double.

### Commits
Faits à la main : « Étape 4 : CRUD complet sur FAKE_DB (PUT, PATCH, DELETE, 404) » et « Étape 5 : routes déplacées dans routers/items.py ».