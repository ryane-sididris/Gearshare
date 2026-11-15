# Cas de chevauchement (étape 7)

Condition retenue : deux réservations du même item sont en conflit si `dem_debut < ex_fin` et `dem_fin > ex_debut`. Les réservations annulées ou terminées ne comptent pas. Deux réservations jointives (l'une finit le jour où l'autre commence) ne sont pas en conflit, la date de fin est exclue comme dans mon schéma de la séance 3.

Réservation existante, active : du 10 au 15 décembre 2026, sur l'item 1.

| Créneau demandé | Cas | Conflit ? | Code attendu | Résultat obtenu |
|---|---|---|---|---|
| 1 → 5 | entièrement avant | non | 201 | 201 |
| 20 → 25 | entièrement après | non | 201 | 201 |
| 8 → 12 | chevauche le début | oui | 409 | 409 |
| 13 → 18 | chevauche la fin | oui | 409 | 409 |
| 8 → 20 (testé avec 5 → 20) | englobe tout | oui | 409 | 409 |
| 5 → 10 | jointive avant | non | 201 | 201 |
| 15 → 20 | jointive après | non | 201 | 201 |

## Comment ça a été testé

J'ai lancé un script Python dans le conteneur backend (`docker compose exec -T backend python`). Il envoie des `POST /reservations` sur l'item 1 avec un `borrower_id` à 1. D'abord la réservation existante (10 → 15 décembre, 201), puis les sept créneaux dans l'ordre du tableau. Les trois conflits sont refusés (409, 409, 409) et les quatre autres sont acceptés (201).

Pour l'englobant, j'ai utilisé 5 → 20 au lieu de 8 → 20, c'est le même cas de figure (le créneau demandé recouvre complètement l'existant). Les quatre créneaux acceptés ne se chevauchent pas entre eux, sinon le test aurait donné 409 pour une autre raison.

Après le test, j'ai supprimé les réservations créées avec `DELETE FROM reservations;` (la base n'en contenait aucune avant). L'item 1 n'a pas été modifié.

Ce script a été lancé avant la séance 5. Depuis, `POST /reservations` demande un jeton et `borrower_id` n'est plus accepté dans le corps. Il faudrait ajouter l'en-tête `Authorization` pour le rejouer.

## Ce que ce test prouve, et ce qu'il ne prouve pas

- Il prouve que la requête de chevauchement donne les bons codes sur les sept cas, y compris l'englobant, que l'énoncé présente comme l'erreur la plus fréquente.
- Il prouve que les jointives sont acceptées : la décision « date de fin exclue » est bien celle que le code applique.
