# Mesures EXPLAIN ANALYZE (200 004 lignes dans `items`)

Les 200 000 lignes ont été insérées avec `generate_series` (titres `Item de test 1` à `Item de test 200000`, tarif aléatoire entre 1 et 51 €), suivies d'un `ANALYZE items;`. PostgreSQL 16, collation `en_US.utf8`. Chaque valeur est une mesure unique, sauf la première requête, lancée deux fois.

## 1. Recherche exacte : titre = 'Item de test 123456'

| | Nœud | Execution Time |
|---|---|---|
| Sans index | `Seq Scan` (200 003 lignes écartées) | 48,3 ms puis 48,5 ms |
| Avec index `idx_items_titre` | `Index Scan` | 0,156 ms |

**Facteur d'accélération : 48,5 ÷ 0,156 ≈ ×310.**

Prédiction : j'avais prévu un `Parallel Seq Scan` sous un `Gather` (10 à 40 ms) sans index, et un `Index Scan` à 0,05 ms avec index. Résultat : le nœud et le facteur étaient justes, mais PostgreSQL n'a pas parallélisé, et les temps étaient un peu plus élevés que prévu.

## 2. Cas (a) : LIKE avec joker en tête

`WHERE titre LIKE '%123456'` donne un `Seq Scan`, 59,5 ms, 200 003 lignes écartées, malgré l'index sur `titre`.

Explication : un index B-tree est trié par le début de la chaîne. Quand le début est inconnu, il n'y a aucun point d'entrée dans l'arbre, donc PostgreSQL doit lire toute la table.

## 3. Cas (b) : index sur un booléen

Répartition : les 200 004 lignes ont `disponible = TRUE`, aucune n'est `FALSE`.

| Requête | Nœud | Lignes | Execution Time |
|---|---|---|---|
| `disponible = TRUE` | `Seq Scan` | 200 004 | 59,7 ms |
| `disponible = FALSE` | `Index Scan using idx_items_disponible` | 0 | 1,28 ms |

Explication : toutes les lignes vérifient `TRUE`. Passer par l'index puis aller chercher chaque ligne dans la table coûterait plus cher que de lire la table directement, donc l'index est ignoré. Pour `FALSE`, les statistiques (`ANALYZE`) indiquent qu'aucune ligne ne correspond : l'index permet de conclure presque tout de suite. Un index sur un booléen n'est utile que si la valeur recherchée est rare.

## 4. Bonus : LIKE avec joker en fin

`WHERE titre LIKE 'Item de test 1234%'` donne un `Seq Scan`, 49,1 ms, 111 lignes renvoyées, alors qu'un préfixe connu pourrait faire espérer l'index.

Explication : `pg_database.datcollate` vaut `en_US.utf8`. Avec cette collation, l'ordre des chaînes d'un index B-tree par défaut n'est pas celui des octets, et il ne peut pas servir à un `LIKE` préfixe. Je n'ai pas testé `text_pattern_ops` (ni une collation `C`), qui seraient les pistes pour que l'index serve ici.

## Remarque

L'index sur `disponible` n'a servi que pour la valeur absente. Sur ce jeu de données, c'est un index qui coûte de l'espace et de l'écriture pour un gain presque nul.