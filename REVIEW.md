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

Erreur : je pensais que seuls `true` et `false` étaient acceptés. Pydantic convertit aussi `yes/no/on/off/1/0`. 

### Décisions pendant la session
J'ai refusé que Claude Code relance un script de test en local : FastAPI n'est installé que dans le conteneur Docker. J'ai testé avec `curl` à la place. J'ai aussi refusé le passage en auto mode pour relire chaque diff.

### Commit
Fait à la main : « Étape 2 : GET /items avec skip, limit, q, disponible ».