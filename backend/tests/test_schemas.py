from datetime import date

import pytest
from pydantic import ValidationError

from app.models import Item, Reservation
from app.schemas.item import ItemCreate, ItemUpdate
from app.schemas.reservation import PretRead, ReservationCreate

# --- ReservationCreate ------------------------------------------------------


def test_reservation_valide_est_acceptee() -> None:
    reservation = ReservationCreate(
        item_id=1, date_debut=date(2026, 9, 1), date_fin=date(2026, 9, 5)
    )

    assert reservation.item_id == 1
    assert reservation.date_debut == date(2026, 9, 1)
    assert reservation.date_fin == date(2026, 9, 5)


def test_dates_inversees_sont_refusees_par_le_schema() -> None:
    with pytest.raises(ValidationError, match="postérieure"):
        ReservationCreate(item_id=1, date_debut=date(2026, 9, 5), date_fin=date(2026, 9, 1))


def test_dates_egales_sont_refusees_par_le_schema() -> None:
    with pytest.raises(ValidationError, match="postérieure"):
        ReservationCreate(item_id=1, date_debut=date(2026, 9, 1), date_fin=date(2026, 9, 1))


# --- PretRead ---------------------------------------------------------------


def test_pret_read_porte_le_titre_et_aucune_identite() -> None:
    reservation = Reservation(
        id=7,
        item_id=3,
        borrower_id=2,
        date_debut=date(2026, 9, 1),
        date_fin=date(2026, 9, 5),
        statut="active",
        item=Item(id=3, owner_id=1, titre="Vélo de ville"),
    )

    assert PretRead.model_validate(reservation).model_dump() == {
        "id": 7,
        "item_id": 3,
        "item_titre": "Vélo de ville",
        "date_debut": date(2026, 9, 1),
        "date_fin": date(2026, 9, 5),
        "statut": "active",
        "a_un_avis": False,
    }


# --- ItemUpdate -------------------------------------------------------------


def test_item_update_sans_champ_est_vide() -> None:
    assert ItemUpdate().model_dump(exclude_unset=True) == {}


def test_item_update_avec_titre_null_est_refuse() -> None:
    with pytest.raises(ValidationError, match="ne peut pas être null"):
        ItemUpdate(titre=None)


def test_item_update_avec_description_null_est_accepte() -> None:
    update = ItemUpdate(description=None)

    assert update.model_dump(exclude_unset=True) == {"description": None}


# --- ItemCreate -------------------------------------------------------------


def test_item_create_refuse_un_champ_inconnu() -> None:
    with pytest.raises(ValidationError, match="Extra inputs"):
        ItemCreate(titre="Vélo de ville", tarif_jour=8.5, couleur="rouge")
