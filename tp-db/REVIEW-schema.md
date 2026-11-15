# REVIEW — schéma (séance 3)

## Étape 1 : schéma users, items, reservations
J'ai écrit `01-schema.sql` moi-même d'après le cahier des charges. Je l'ai fait relire par un assistant (Claude), qui n'a signalé aucune erreur par rapport à l'énoncé. J'ai vérifié le résultat avec `\d reservations` et en reconstruisant la base de zéro (`docker compose down -v && up -d`). Les trois tables existent sans que j'applique rien à la main.

Remarques :
- J'ai utilisé `SERIAL` pour les identifiants. PostgreSQL recommande aujourd'hui `GENERATED ALWAYS AS IDENTITY`, mais l'effet est le même ici.
- J'ai nommé les trois contraintes `CHECK` (`items_tarif_jour_positif`, `reservations_statut_valide`, `reservations_dates_coherentes`). Les clés étrangères, les clés primaires et l'unicité de l'email portent des noms générés par PostgreSQL.
- `borrower_id` n'a volontairement aucun `ON DELETE`, comme le demande le TP.

## Étape 2 : contraintes testées

### Les 5 insertions qui échouent
| # | Instruction | Contrainte violée | Type |
|---|---|---|---|
| 1 | email `alice@esiee.fr` en double | `users_email_key` | unicité (nom généré) |
| 2 | item avec `owner_id = 999` | `items_owner_id_fkey` | clé étrangère (nom généré) |
| 3 | tarif `-5.00` | `items_tarif_jour_positif` | CHECK (nom choisi) |
| 4 | réservation du 10/10 au 05/10 | `reservations_dates_coherentes` | CHECK (nom choisi) |
| 5 | statut `en_attente_peut_etre` | `reservations_statut_valide` | CHECK (nom choisi) |

Les noms que j'ai choisis se lisent directement dans le message d'erreur. Ceux que PostgreSQL génère sont moins parlants. Ce nom pourrait servir plus tard à reconnaître l'erreur dans le code et renvoyer un 409 au lieu d'un 500.

Une insertion refusée consomme quand même un numéro de séquence : l'item refusé portait l'id 6 alors qu'il n'y en avait que 4. Les identifiants peuvent donc présenter des trous, ce qui est normal.

### Suppression de Bob (comportement initial)
Avant : Bob a 2 items et la table `reservations` contient 3 lignes. Le `DELETE` est refusé : `update or delete on table "users" violates foreign key constraint "reservations_borrower_id_fkey"`, avec `Key (id)=(2) is still referenced from table "reservations"`. Bob est l'emprunteur de la réservation 1, et cette clé n'a pas de `ON DELETE`.

Après le refus, rien n'a changé : Bob existe toujours, il a ses 2 items et les 3 réservations sont intactes. La suppression est atomique, le refus annule aussi les cascades déjà prévues sur ses items.

### Expérience avec `ON DELETE CASCADE` sur `borrower_id`
J'ai supprimé la clé étrangère `reservations_borrower_id_fkey`, puis je l'ai recréée sous le même nom avec `ON DELETE CASCADE`. La suppression de Bob passe alors, et vide toute la table `reservations` :
- **Réservation 1** (Bob emprunte le vélo d'Alice) : supprimée via `borrower_id`. Alice perd aussi l'historique d'un prêt fait sur son propre matériel.
- **Réservation 2** (Alice emprunte la tente de Bob) : supprimée via `item_id`, car l'item 3 de Bob disparaît via `owner_id`.
- **Réservation 3** (Chloé emprunte l'appareil de Bob) : supprimée via `item_id`, même chemin.

Alice et Chloé n'ont rien demandé et perdent leur historique : supprimer un compte efface les prêts d'autres utilisateurs.

### Ma décision pour GearShare
Supprimer un compte ne doit jamais effacer les réservations des autres utilisateurs. GearShare conserve l'historique en désactivant le compte (colonne `actif` à faux) au lieu de le supprimer, car la cascade fait perdre à Alice et Chloé leurs propres emprunts.

Je préfère la désactivation à `ON DELETE SET NULL` pour une raison simple. `SET NULL` sur `borrower_id` ne protège que les emprunts de la personne supprimée. Les items de Bob partiraient quand même en cascade par `owner_id`, et avec eux les réservations d'Alice et Chloé. La désactivation, elle, ne supprime rien du tout.

Cette colonne `actif` n'existe pas encore dans le schéma actuel (`01-schema.sql`). Elle serait à ajouter si le projet retient cette option.

Base remise à zéro ensuite (`down -v && up -d`), clé `borrower_id` sans `ON DELETE` vérifiée avec `\d reservations`.

## Étape 3 : les 8 requêtes
Les 8 requêtes sont dans `sql/requetes.sql`, avec ma prédiction puis le résultat réel pour chacune. Les huit résultats sont identiques à mes prédictions.

Deux pièges du cours, anticipés avant l'exécution :
- **Requête 2** : `ILIKE '%velo%'` renvoie 0 ligne. `ILIKE` ignore la casse mais pas les accents, donc « Vélo de ville » n'est pas trouvé. Il faudrait `'%vélo%'` ou l'extension `unaccent`.
- **Requête 4** : la Perceuse apparaît avec 0 réservation grâce au `LEFT JOIN` et à `COUNT(r.id)`. Avec `COUNT(*)`, elle aurait 1 (la ligne `NULL` du `LEFT JOIN` serait comptée).

Remarque : dans la requête 5, le `HAVING COUNT(i.id) >= 1` est redondant, car le `JOIN` interne exclut déjà Chloé, qui n'a aucun item. Il serait nécessaire avec un `LEFT JOIN`.

Incident : le fichier `requetes.sql` a été tronqué à la requête 7 lors d'un copier-coller (`syntax error at end of input`). Je l'ai détecté à l'exécution, complété, puis relancé : 8 résultats sans erreur.

## Étape 4 : transactions

### Isolation (deux sessions `psql`, A et B)
| Cas | A | B |
|---|---|---|
| A a modifié le tarif à 99.00, sans valider | voit 99.00 | voit 8.50 |
| Après `ROLLBACK` | voit 8.50 | voit 8.50 |
| A a modifié le tarif à 99.00, sans valider (2e essai) | voit 99.00 | voit 8.50 |
| Après `COMMIT` | voit 99.00 | voit 99.00 |

Ma prédiction était exacte : PostgreSQL ne montre jamais à B une modification non validée (niveau d'isolation par défaut, `READ COMMITTED`). Si B essayait de modifier la même ligne pendant que A n'a pas validé, B resterait bloqué jusqu'au `COMMIT` ou au `ROLLBACK`.

### Atomicité
Dans une seule transaction : une réservation valide du Vélo de ville par Chloé, le passage du vélo à `disponible = FALSE`, puis une réservation avec un emprunteur inexistant (999), puis une validation.

Résultat :
- la 3e instruction échoue : `violates foreign key constraint "reservations_borrower_id_fkey"`, `Key (borrower_id)=(999) is not present in table "users"`.
- la commande suivante (`SELECT`) est refusée : `current transaction is aborted, commands ignored until end of transaction block`.
- le `COMMIT` répond `ROLLBACK`.
- après : toujours 3 réservations et le vélo est toujours `disponible = t`. La réservation de novembre et le changement de disponibilité ont été annulés avec l'erreur.

Une séquence n'est pas transactionnelle : le premier `INSERT` a consommé un numéro d'`id`, donc la prochaine réservation sautera une valeur.

### Pour la séance 4
SQLAlchemy se comportera de la même façon. Après une erreur dans une transaction, il faut faire un `rollback()` explicite avant toute autre requête sur la même session, sinon on obtient ce même message. C'est à gérer dans le code.

## Étape 5 : index et EXPLAIN ANALYZE
Le détail des mesures est dans `MESURES.md` (200 004 lignes dans `items`).

Résumé :
- Recherche exacte sur le titre : `Seq Scan` à 48,5 ms sans index, `Index Scan` à 0,156 ms avec index, soit un facteur d'environ ×310.
- Joker en tête (`LIKE '%123456'`) : `Seq Scan`, l'index sur `titre` ne sert pas, car un B-tree est trié par le début de la chaîne.
- Index sur `disponible` : ignoré pour `TRUE` (toutes les lignes correspondent), utilisé pour `FALSE` (aucune ligne). Il est presque inutile sur ce jeu de données.
- Joker en fin (`LIKE 'Item de test 1234%'`) : `Seq Scan` malgré le préfixe connu, car la collation de la base est `en_US.utf8`. Je n'ai pas testé `text_pattern_ops`.

Mes prédictions étaient justes sur les nœuds et sur le facteur. Deux écarts. Sans index, j'attendais un `Parallel Seq Scan` à 10-40 ms, mais PostgreSQL n'a pas parallélisé (48 ms). Avec index, j'attendais 0,05 ms et j'ai mesuré 0,156 ms.

## Étape 6 : extension du schéma et review
Le schéma v2 est dans `sql/init/03-schema-v2.sql`, les preuves dans `sql/tests-contraintes.sql`.

### Règles et mécanismes
| Règle | Mécanisme |
|---|---|
| 1. Avis avec note de 1 à 5 | `CHECK (note BETWEEN 1 AND 5)` (`avis_note_plage`) |
| 1. « Après une réservation terminée » | **Non garanti par la base** : un `CHECK` ne peut pas lire la table `reservations`. À vérifier côté application. |
| 2. Un seul avis par réservation | `UNIQUE (reservation_id)` (`avis_reservation_unique`) |
| 3. Tags N-N | tables `tags` et `item_tags` (clé primaire composite), libellé `UNIQUE` plus `CHECK (libelle = lower(libelle))` |
| 4. Pas de chevauchement | `EXCLUDE USING gist` avec `btree_gist` (`reservations_pas_de_chevauchement`), seulement pour les réservations `active` |

### Décision sur le non-chevauchement
J'ai garanti la règle par une contrainte d'exclusion plutôt que de la laisser à l'application. La date de fin est **exclue** (`daterange '[)'`), comme dans `nb_jours = date_fin - date_debut` : un prêt du 10 au 12 libère l'item pour un prêt qui commence le 12. Les réservations annulées ou terminées ne bloquent rien.

### Grille
| Point de contrôle | OK / KO | Ce que j'ai corrigé |
|---|---|---|
| Chaque table a une clé primaire | OK | `avis` et `tags` ont une clé `SERIAL`, `item_tags` une clé composite |
| Les clés étrangères sont déclarées avec `REFERENCES` | OK | toutes nommées |
| Les `ON DELETE` sont explicites et cohérents avec le métier | OK | `CASCADE` sur `avis` (un avis n'a pas de sens sans sa réservation) et sur `item_tags`. `borrower_id` toujours sans `ON DELETE`, conformément à ma décision de désactiver les comptes |
| Un seul avis par réservation : `UNIQUE` | OK | `avis_reservation_unique` |
| Note bornée par un `CHECK` | OK | `avis_note_plage` |
| Clé primaire composite sur la table de liaison | OK | `(item_id, tag_id)` |
| Libellé de tag `UNIQUE` | OK | plus un `CHECK` minuscules |
| Contraintes nommées | OK | toutes nommées |
| Index sur les clés étrangères | OK | PostgreSQL ne crée pas d'index sur une clé étrangère. J'ai ajouté `idx_items_owner_id`, `idx_reservations_item_id`, `idx_reservations_borrower_id`, et `idx_item_tags_tag_id` car la clé composite ne couvre pas `tag_id` |
| Non-chevauchement garanti par contrainte | OK | `EXCLUDE`, testé par `tests-contraintes.sql` |
| Aucun flottant pour un montant, aucun `TIMESTAMP` sans fuseau | OK | `NUMERIC(10,2)` et `TIMESTAMPTZ` |

### Preuve
`sql/tests-contraintes.sql` : 6 insertions échouent, chacune sur la contrainte prévue, et 2 contre-tests réussissent.

| Test | Contrainte violée |
|---|---|
| note à 6 | `avis_note_plage` |
| deuxième avis sur la même réservation | `avis_reservation_unique` |
| tag en double | `tags_libelle_unique` |
| tag en majuscules | `tags_libelle_minuscules` |
| avis sur réservation inexistante | `avis_reservation_id_fkey` |
| chevauchement de deux réservations actives | `reservations_pas_de_chevauchement` |

Pour le chevauchement, PostgreSQL affiche les deux intervalles en conflit, `[2026-09-18,2026-09-22)` et `[2026-09-15,2026-09-20)`. Les deux contre-tests réussissent : une réservation annulée sur la même période ne bloque pas, et une réservation qui commence le jour où l'autre finit est acceptée (fin exclue).

### Remarques
- J'ai fait relire ce DDL par un assistant (Claude) avec la grille, après l'avoir écrit moi-même. Il n'a signalé aucune erreur. La grille est donc « OK » partout : les corrections notées dans la colonne de droite sont des décisions prises en écrivant (index, `lower()`, fin exclue), pas des erreurs trouvées après coup.
- L'index `idx_reservations_item_id` est en partie redondant avec l'index `gist` de la contrainte `EXCLUDE`, qui commence par `item_id`. Je le garde (il sert aux clés étrangères et aux jointures simples) mais je n'ai pas mesuré s'il est utile.
- La règle 1 pourrait être garantie par la base avec une clé étrangère composite (par exemple `(reservation_id, statut)` référençant une contrainte unique `(id, statut)`). Je ne l'ai pas fait : la règle reste à vérifier côté application.
- Le test 1 a consommé un numéro de séquence (`avis` a un `id` 2 alors qu'une seule ligne existe). C'est le même phénomène que pour les réservations à l'étape 2.