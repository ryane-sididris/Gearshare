from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.item import Item
from app.models.reservation import Reservation


class ReservationRepository:
    """Accès aux données des réservations. Aucun commit : la transaction est gérée par get_db."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, reservation_id: int) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def add(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        self.db.flush()  # envoie l'INSERT/UPDATE : l'id est attribué, rien n'est validé
        self.db.refresh(reservation)
        return reservation

    def find_chevauchements(
        self, item_id: int, debut: date, fin: date
    ) -> list[Reservation]:
        # Un créneau est l'intervalle [début, fin[ : deux créneaux se chevauchent si et
        # seulement si chacun commence avant que l'autre ne finisse. Les comparaisons sont
        # strictes, donc deux réservations jointives ne sont pas en conflit.
        stmt = select(Reservation).where(
            Reservation.item_id == item_id,
            Reservation.statut == "active",
            Reservation.date_debut < fin,
            Reservation.date_fin > debut,
        )
        return list(self.db.scalars(stmt))

    # Lectures de « Mes prêts » : tout est renvoyé, sans plafond. selectinload charge les
    # annonces en une requête, au lieu d'une par ligne quand on lit item_titre.
    def list_par_emprunteur(self, borrower_id: int) -> list[Reservation]:
        stmt = (
            select(Reservation)
            .where(Reservation.borrower_id == borrower_id)
            .options(selectinload(Reservation.item))
            .order_by(Reservation.date_debut.desc(), Reservation.id.desc())
        )
        return list(self.db.scalars(stmt))

    def list_par_proprietaire(self, owner_id: int) -> list[Reservation]:
        stmt = (
            select(Reservation)
            .join(Reservation.item)
            .where(Item.owner_id == owner_id)
            .options(selectinload(Reservation.item))
            .order_by(Reservation.date_debut.desc(), Reservation.id.desc())
        )
        return list(self.db.scalars(stmt))

    # `list` est défini en dernier : placé avant une annotation `list[...]`, il la masquerait.
    def list(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        item_id: int | None = None,
    ) -> list[Reservation]:
        stmt = select(Reservation)
        if item_id is not None:
            stmt = stmt.where(Reservation.item_id == item_id)
        stmt = stmt.order_by(Reservation.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))
