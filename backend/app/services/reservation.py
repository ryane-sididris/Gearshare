from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.reservation import Reservation
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.reservation import ReservationCreate


class ReservationService:
    def __init__(
        self, reservations: ReservationRepository, items: ItemRepository
    ) -> None:
        self.reservations = reservations
        self.items = items

    def get(self, reservation_id: int) -> Reservation:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        return reservation

    # Avant `list`, qui masquerait l'annotation `list[...]`.
    def mes_prets(self, *, current_user_id: int) -> dict[str, list[Reservation]]:
        """Les emprunts de l'appelant et les prêts de son matériel."""
        return {
            "emprunts": self.reservations.list_par_emprunteur(current_user_id),
            "prets": self.reservations.list_par_proprietaire(current_user_id),
        }

    def list(
        self, *, skip: int = 0, limit: int = 20, item_id: int | None = None
    ) -> list[Reservation]:
        return self.reservations.list(skip=skip, limit=limit, item_id=item_id)

    def create(self, payload: ReservationCreate, *, borrower_id: int) -> Reservation:
        item = self.items.get(payload.item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {payload.item_id} introuvable")
        if not item.disponible:
            raise ConflitMetier(f"Item {payload.item_id} indisponible")
        if self.reservations.find_chevauchements(
            payload.item_id, payload.date_debut, payload.date_fin
        ):
            raise ConflitMetier("Ce créneau est déjà réservé pour cet item")
        return self.reservations.add(
            Reservation(
                **payload.model_dump(), borrower_id=borrower_id, statut="active"
            )
        )

    def cancel(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.get(reservation_id)  # 404 d'abord
        # Annulation permise à l'emprunteur ET au propriétaire de l'item : 403 sinon.
        item = self.items.get(reservation.item_id)
        est_emprunteur = reservation.borrower_id == current_user_id
        est_proprietaire = item is not None and item.owner_id == current_user_id
        if not (est_emprunteur or est_proprietaire):
            raise AccesRefuse(
                "Seuls l'emprunteur ou le propriétaire de l'item peuvent annuler "
                "cette réservation"
            )
        if reservation.statut != "active":  # puis 409
            raise ConflitMetier(
                f"Réservation {reservation_id} non annulable : statut « {reservation.statut} »"
            )
        reservation.statut = "annulee"
        return self.reservations.add(reservation)

    def cloturer(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.get(reservation_id)  # 404 d'abord
        # Clôture réservée au propriétaire de l'item (l'emprunteur ne peut pas) : 403 sinon.
        item = self.items.get(reservation.item_id)
        if item is None or item.owner_id != current_user_id:
            raise AccesRefuse(
                "Seul le propriétaire de l'item peut clôturer cette réservation"
            )
        if reservation.statut != "active":  # puis 409
            raise ConflitMetier(
                f"Réservation {reservation_id} non clôturable : statut « {reservation.statut} »"
            )
        # Aucun contrôle sur les dates : un matériel peut être rendu en avance.
        reservation.statut = "terminee"
        return self.reservations.add(reservation)
