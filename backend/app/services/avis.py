from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.avis import Avis
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis import AvisCreate


class AvisService:
    def __init__(
        self,
        avis: AvisRepository,
        reservations: ReservationRepository,
        items: ItemRepository,
    ) -> None:
        self.avis = avis
        self.reservations = reservations
        self.items = items

    def resume_annonce(self, item_id: int) -> tuple[int, Decimal | None]:
        """Note d'une annonce, calculée à chaque consultation (rien n'est stocké)."""
        return self.avis.resume_par_item(item_id)

    def creer(
        self, reservation_id: int, payload: AvisCreate, *, current_user_id: int
    ) -> Avis:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:  # 404 d'abord
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        # Puis 403 : seul l'emprunteur note, et jamais son propre matériel.
        if reservation.borrower_id != current_user_id:
            raise AccesRefuse("Seul l'emprunteur peut laisser un avis sur ce prêt")
        item = self.items.get(reservation.item_id)
        if item is None or item.owner_id == current_user_id:
            raise AccesRefuse("Vous ne pouvez pas noter votre propre matériel")
        if reservation.statut != "terminee":  # puis 409
            raise ConflitMetier(
                f"Réservation {reservation_id} non notable : statut « {reservation.statut} »"
            )
        deja_note = f"Réservation {reservation_id} : un avis existe déjà"
        if self.avis.get_by_reservation(reservation_id) is not None:
            raise ConflitMetier(deja_note)
        try:
            return self.avis.add(
                Avis(reservation_id=reservation.id, **payload.model_dump())
            )
        except IntegrityError as erreur:
            # Deux avis simultanés passent tous deux le contrôle ci-dessus : la base tranche.
            if erreur.orig.diag.constraint_name != "avis_reservation_unique":
                raise
            raise ConflitMetier(deja_note) from None
