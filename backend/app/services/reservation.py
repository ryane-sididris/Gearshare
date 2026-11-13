from app.core.exceptions import ConflitMetier, RessourceIntrouvable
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

    def list(
        self, *, skip: int = 0, limit: int = 20, item_id: int | None = None
    ) -> list[Reservation]:
        return self.reservations.list(skip=skip, limit=limit, item_id=item_id)

    def create(self, payload: ReservationCreate) -> Reservation:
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
            Reservation(**payload.model_dump(), statut="active")
        )

    def cancel(self, reservation_id: int) -> Reservation:
        reservation = self.get(reservation_id)
        if reservation.statut != "active":
            raise ConflitMetier(
                f"Réservation {reservation_id} non annulable : statut « {reservation.statut} »"
            )
        reservation.statut = "annulee"
        return self.reservations.add(reservation)
