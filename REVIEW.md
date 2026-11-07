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