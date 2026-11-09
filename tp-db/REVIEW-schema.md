# REVIEW — schéma (séance 3)

## Étape 1 : schéma users, items, reservations
J'ai écrit `01-schema.sql` moi-même d'après le cahier des charges. Je l'ai fait relire par un assistant (Claude), qui n'a signalé aucune erreur par rapport à l'énoncé. J'ai vérifié le résultat avec `\d reservations` et en reconstruisant la base de zéro (`docker compose down -v && up -d`) : les trois tables existent sans que j'applique rien à la main.

Remarques :
- J'ai utilisé `SERIAL` pour les identifiants ; PostgreSQL recommande aujourd'hui `GENERATED ALWAYS AS IDENTITY`. L'effet est le même ici.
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

Les noms que j'ai choisis se lisent directement dans le message d'erreur ; ceux que PostgreSQL génère sont moins parlants. En séance 4, c'est ce nom que j'intercepterai pour renvoyer un 409 au lieu d'un 500.

Une insertion refusée consomme quand même un numéro de séquence : l'item refusé portait l'id 6 alors qu'il n'y en avait que 4. Les identifiants peuvent donc présenter des trous, ce qui est normal.

### Suppression de Bob (comportement initial)
Avant : Bob a 2 items et la table `reservations` contient 3 lignes. Le `DELETE` est refusé : `update or delete on table "users" violates foreign key constraint "reservations_borrower_id_fkey"`, avec `Key (id)=(2) is still referenced from table "reservations"`. Bob est l'emprunteur de la réservation 1, et cette clé n'a pas de `ON DELETE`.

Après le refus, rien n'a changé : Bob existe toujours, il a ses 2 items et les 3 réservations sont intactes. La suppression est atomique : le refus annule aussi les cascades déjà prévues sur ses items.

### Expérience avec `ON DELETE CASCADE` sur `borrower_id`
J'ai supprimé la clé étrangère `reservations_borrower_id_fkey`, puis je l'ai recréée sous le même nom avec `ON DELETE CASCADE`. La suppression de Bob passe alors, et vide toute la table `reservations` :
- **Réservation 1** (Bob emprunte le vélo d'Alice) : supprimée via `borrower_id`. Alice perd aussi l'historique d'un prêt fait sur son propre matériel.
- **Réservation 2** (Alice emprunte la tente de Bob) : supprimée via `item_id`, car l'item 3 de Bob disparaît via `owner_id`.
- **Réservation 3** (Chloé emprunte l'appareil de Bob) : supprimée via `item_id`, même chemin.

Alice et Chloé n'ont rien demandé et perdent leur historique : supprimer un compte efface les prêts d'autres utilisateurs.

### Ma décision pour GearShare
Supprimer un compte ne doit jamais effacer les réservations des autres utilisateurs : GearShare conserve l'historique en désactivant le compte (colonne `actif` à faux) au lieu de le supprimer, car la cascade fait perdre à Alice et Chloé leurs propres emprunts.

Je préfère la désactivation à `ON DELETE SET NULL` pour une raison simple. `SET NULL` sur `borrower_id` ne protège que les emprunts de la personne supprimée. Les items de Bob partiraient quand même en cascade par `owner_id`, et avec eux les réservations d'Alice et Chloé. La désactivation, elle, ne supprime rien du tout.

Cette colonne `actif` n'existe pas encore dans le schéma actuel (`01-schema.sql`) : elle serait à ajouter si le projet retient cette option.

Base remise à zéro ensuite (`down -v && up -d`), clé `borrower_id` sans `ON DELETE` vérifiée avec `\d reservations`.