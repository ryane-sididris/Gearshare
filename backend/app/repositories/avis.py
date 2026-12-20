from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.avis import Avis
from app.models.reservation import Reservation


class AvisRepository:
    """Accès aux données des avis. Aucun commit : la transaction est gérée par get_db."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_reservation(self, reservation_id: int) -> Avis | None:
        stmt = select(Avis).where(Avis.reservation_id == reservation_id)
        return self.db.scalar(stmt)

    def resume_par_item(self, item_id: int) -> tuple[int, Decimal | None]:
        """Nombre d'avis d'une annonce et moyenne à une décimale (None sans avis)."""
        stmt = (
            select(func.count(Avis.id), func.round(func.avg(Avis.note), 1))
            .join(Reservation, Avis.reservation_id == Reservation.id)
            .where(Reservation.item_id == item_id)
        )
        nombre, moyenne = self.db.execute(stmt).one()
        return nombre, moyenne

    def add(self, avis: Avis) -> Avis:
        # Point de sauvegarde : si la base refuse l'INSERT, la session reste utilisable.
        with self.db.begin_nested():
            self.db.add(avis)
        # La relation déjà chargée est périmée : elle sera relue (a_un_avis à jour).
        reservation = self.db.get(Reservation, avis.reservation_id)
        self.db.expire(reservation, ["avis"])
        return avis
