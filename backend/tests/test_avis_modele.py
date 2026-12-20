"""Règles de la table `avis` garanties par la base, sans passer par un service."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Avis


def contrainte_violee(db: Session, avis: Avis) -> str | None:
    """Tente d'insérer l'avis et renvoie le nom de la contrainte qui le refuse."""
    # Point de sauvegarde : le refus n'annule pas la transaction du test.
    with pytest.raises(IntegrityError) as erreur, db.begin_nested():
        db.add(avis)
    return erreur.value.orig.diag.constraint_name


@pytest.mark.parametrize("note", [0, 6])
def test_note_hors_bornes_refusee_par_la_base(
    db: Session, reservation_active: dict[str, Any], note: int
) -> None:
    avis = Avis(reservation_id=reservation_active["id"], note=note)

    assert contrainte_violee(db, avis) == "avis_note_valide"


def test_second_avis_refuse_par_la_base(
    db: Session, reservation_active: dict[str, Any]
) -> None:
    db.add(Avis(reservation_id=reservation_active["id"], note=4))
    db.flush()
    second = Avis(reservation_id=reservation_active["id"], note=2)

    assert contrainte_violee(db, second) == "avis_reservation_unique"


def test_commentaire_trop_long_refuse_par_la_base(
    db: Session, reservation_active: dict[str, Any]
) -> None:
    avis = Avis(
        reservation_id=reservation_active["id"], note=4, commentaire="a" * 1001
    )

    assert contrainte_violee(db, avis) == "avis_commentaire_longueur"


def test_supprimer_une_annonce_avec_avis_supprime_les_avis(
    db: Session,
    client_alice: TestClient,
    item_velo: dict[str, Any],
    reservation_active: dict[str, Any],
) -> None:
    db.add(Avis(reservation_id=reservation_active["id"], note=4))
    db.flush()

    response = client_alice.delete(f"/items/{item_velo['id']}")

    assert response.status_code == 204
    assert db.scalar(select(func.count(Avis.id))) == 0
