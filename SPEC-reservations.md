# Ressource : reservations

Fichiers : `app/schemas/reservation.py`, `app/routers/reservations.py`
Stockage : dictionnaire en mémoire dans le router (comme `items`)

## Schémas
- `ReservationCreate` : item_id (int, >= 1), date_debut (date), date_fin (date)
- `ReservationRead` : id, item_id, date_debut, date_fin, statut ("active" | "annulee")

## Routes (préfixe /reservations, tag "reservations")
- POST ""              → 201, ReservationRead. 422 si date_fin <= date_debut.
- GET  ""              → 200, list[ReservationRead]. Query : item_id optionnel, limit (défaut 20, max 100).
- GET  "/{reservation_id}" → 200, ReservationRead. 404 si absente.
- POST "/{reservation_id}/annuler" → 200, ReservationRead avec statut "annulee".
                                     404 si absente, 409 si déjà annulée.

## Contraintes
- Aucun accès à FAKE_DB de items.
- response_model sur toutes les routes.
- Pas de logique de validation en `if` dans le router : tout ce qui peut l'être dans Pydantic.

## Décisions et hors périmètre (mes choix)
- `item_id` n'est pas vérifié : la réservation d'un item inexistant ou indisponible est acceptée (conséquence de l'interdiction d'accéder à FAKE_DB de items). Limite connue, à traiter avec la base de données (séance 3).
- Pas de détection de chevauchement de dates sur un même item.
- Les dates passées sont acceptées.
- `date_debut == date_fin` est refusé (422), car la règle est `date_fin > date_debut`.
- Les ids sont attribués par le serveur, à partir de 1.
- Les nouvelles réservations ont le statut "active".