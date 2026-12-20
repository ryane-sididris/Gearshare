from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    PrimaryKeyConstraint,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.reservation import Reservation


class Avis(Base):
    __tablename__ = "avis"
    # Toutes les contraintes sont nommées : Base n'a pas de convention de nommage.
    __table_args__ = (
        PrimaryKeyConstraint("id", name="avis_pkey"),
        UniqueConstraint("reservation_id", name="avis_reservation_unique"),
        CheckConstraint("note BETWEEN 1 AND 5", name="avis_note_valide"),
        CheckConstraint(
            "char_length(commentaire) <= 1000", name="avis_commentaire_longueur"
        ),
    )

    id: Mapped[int] = mapped_column(Integer)
    reservation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "reservations.id", name="avis_reservation_id_fkey", ondelete="CASCADE"
        ),
        nullable=False,
    )
    note: Mapped[int] = mapped_column(Integer, nullable=False)
    commentaire: Mapped[str | None] = mapped_column(Text)

    reservation: Mapped["Reservation"] = relationship(back_populates="avis")
