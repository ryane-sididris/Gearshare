from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.avis import Avis
    from app.models.item import Item
    from app.models.user import User


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint(
            "statut IN ('active', 'annulee', 'terminee')",
            name="reservations_statut_valide",
        ),
        CheckConstraint("date_fin > date_debut", name="reservations_dates_coherentes"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    item_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Pas d'ondelete : comme dans le schéma de la séance 3 (NO ACTION).
    borrower_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    date_debut: Mapped[date] = mapped_column(Date, nullable=False)
    date_fin: Mapped[date] = mapped_column(Date, nullable=False)
    statut: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="active"
    )

    item: Mapped["Item"] = relationship(back_populates="reservations")
    borrower: Mapped["User"] = relationship(back_populates="reservations")
    # Un à un. ON DELETE CASCADE côté base ; la cascade évite que l'ORM mette reservation_id à NULL.
    avis: Mapped["Avis | None"] = relationship(
        back_populates="reservation",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )

    @property
    def a_un_avis(self) -> bool:
        return self.avis is not None

    @property
    def item_titre(self) -> str:
        return self.item.titre
