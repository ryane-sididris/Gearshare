"""Avis sur un prêt terminé (US-02) : POST /reservations/{id}/avis.

`item_velo` appartient à Alice, `reservation_active` est une réservation de Bob, Carol est un tiers.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Avis
from app.repositories.avis import AvisRepository


def noter(client: TestClient, reservation_id: int, **corps: Any) -> Any:
    return client.post(f"/reservations/{reservation_id}/avis", json=corps)


def avis_en_base(db: Session) -> list[tuple[int, str | None]]:
    lignes = db.execute(select(Avis.note, Avis.commentaire)).all()
    return [(note, commentaire) for note, commentaire in lignes]


def champs_en_erreur(response: Any) -> list[str]:
    return [erreur["loc"][-1] for erreur in response.json()["detail"]]


@pytest.fixture
def pret_termine(client_alice: TestClient, reservation_active: dict[str, Any]) -> int:
    """La réservation de Bob, clôturée par Alice. Renvoie son id."""
    url = f"/reservations/{reservation_active['id']}/cloture"
    assert client_alice.post(url).status_code == 200
    return reservation_active["id"]


@pytest.mark.parametrize("note", [1, 5])
def test_ac_02_1_note_sans_commentaire_enregistree(
    client_bob: TestClient, pret_termine: int, db: Session, note: int
) -> None:
    response = noter(client_bob, pret_termine, note=note)

    assert response.status_code == 201
    corps = response.json()
    assert corps.pop("id") > 0
    assert corps == {"reservation_id": pret_termine, "note": note, "commentaire": None}
    assert avis_en_base(db) == [(note, None)]
    assert client_bob.get(f"/reservations/{pret_termine}").json()["a_un_avis"] is True


def test_ac_02_2_note_avec_commentaire_de_1000_caracteres_enregistree(
    client_bob: TestClient, pret_termine: int, db: Session
) -> None:
    commentaire = "a" * 1000

    response = noter(client_bob, pret_termine, note=4, commentaire=commentaire)

    assert response.status_code == 201
    assert response.json()["commentaire"] == commentaire
    assert avis_en_base(db) == [(4, commentaire)]


@pytest.mark.parametrize("vide", ["", "   \n\t  "], ids=["chaine_vide", "espaces"])
def test_ac_02_3_commentaire_vide_enregistre_sans_commentaire(
    client_bob: TestClient, pret_termine: int, db: Session, vide: str
) -> None:
    response = noter(client_bob, pret_termine, note=4, commentaire=vide)

    assert response.status_code == 201
    assert response.json()["commentaire"] is None
    assert avis_en_base(db) == [(4, None)]


def test_ac_02_4_anonyme_ne_peut_pas_noter(
    client: TestClient, pret_termine: int, db: Session
) -> None:
    assert noter(client, pret_termine, note=4).status_code == 401
    assert avis_en_base(db) == []


def test_ac_02_5_preteur_ne_peut_pas_noter(
    client_alice: TestClient, pret_termine: int, db: Session
) -> None:
    assert noter(client_alice, pret_termine, note=4).status_code == 403
    assert avis_en_base(db) == []


def test_ac_02_6_tiers_ne_peut_pas_noter(
    client_carol: TestClient, pret_termine: int, db: Session
) -> None:
    assert noter(client_carol, pret_termine, note=4).status_code == 403
    assert avis_en_base(db) == []


def test_ac_02_6_tiers_sur_reservation_active_recoit_403_avant_409(
    client_carol: TestClient, reservation_active: dict[str, Any], db: Session
) -> None:
    assert noter(client_carol, reservation_active["id"], note=4).status_code == 403
    assert avis_en_base(db) == []


def test_ac_02_7_reservation_active_non_notable(
    client_bob: TestClient, reservation_active: dict[str, Any], db: Session
) -> None:
    assert noter(client_bob, reservation_active["id"], note=4).status_code == 409
    assert avis_en_base(db) == []


def test_ac_02_8_reservation_annulee_non_notable(
    client_bob: TestClient, reservation_active: dict[str, Any], db: Session
) -> None:
    url = f"/reservations/{reservation_active['id']}"
    assert client_bob.patch(url, json={"statut": "annulee"}).status_code == 200

    assert noter(client_bob, reservation_active["id"], note=4).status_code == 409
    assert avis_en_base(db) == []


def test_ac_02_9_reservation_inexistante_introuvable(
    client_bob: TestClient, db: Session
) -> None:
    assert noter(client_bob, 999_999, note=4).status_code == 404
    assert avis_en_base(db) == []


def test_ac_02_10_second_avis_refuse_et_premier_inchange(
    client_bob: TestClient, pret_termine: int, db: Session
) -> None:
    assert noter(client_bob, pret_termine, note=5, commentaire="Parfait").status_code == 201

    response = noter(client_bob, pret_termine, note=1)

    assert response.status_code == 409
    assert avis_en_base(db) == [(5, "Parfait")]


@pytest.mark.parametrize("methode", ["put", "patch"])
def test_ac_02_11_avis_non_modifiable(
    client_bob: TestClient, pret_termine: int, db: Session, methode: str
) -> None:
    assert noter(client_bob, pret_termine, note=5).status_code == 201
    url = f"/reservations/{pret_termine}/avis"

    response = getattr(client_bob, methode)(url, json={"note": 1})

    assert response.status_code == 405
    assert avis_en_base(db) == [(5, None)]


def test_ac_02_12_avis_non_supprimable(
    client_bob: TestClient, pret_termine: int, db: Session
) -> None:
    assert noter(client_bob, pret_termine, note=5).status_code == 201

    response = client_bob.delete(f"/reservations/{pret_termine}/avis")

    assert response.status_code == 405
    assert avis_en_base(db) == [(5, None)]


def test_ac_02_13_note_absente_refusee(
    client_bob: TestClient, pret_termine: int, db: Session
) -> None:
    response = noter(client_bob, pret_termine, commentaire="Sans note")

    assert response.status_code == 422
    assert champs_en_erreur(response) == ["note"]
    assert "entier de 1 à 5" in response.json()["detail"][0]["msg"]
    assert avis_en_base(db) == []


@pytest.mark.parametrize("note", [0, 6, -1])
def test_ac_02_14_note_hors_bornes_refusee(
    client_bob: TestClient, pret_termine: int, db: Session, note: int
) -> None:
    response = noter(client_bob, pret_termine, note=note)

    assert response.status_code == 422
    assert champs_en_erreur(response) == ["note"]
    assert avis_en_base(db) == []


@pytest.mark.parametrize("note", [4.5, 4.0, "4", True, None])
def test_ac_02_15_note_non_entiere_refusee(
    client_bob: TestClient, pret_termine: int, db: Session, note: Any
) -> None:
    response = noter(client_bob, pret_termine, note=note)

    assert response.status_code == 422
    assert champs_en_erreur(response) == ["note"]
    assert avis_en_base(db) == []


def test_ac_02_16_commentaire_de_1001_caracteres_refuse(
    client_bob: TestClient, pret_termine: int, db: Session
) -> None:
    response = noter(client_bob, pret_termine, note=4, commentaire="a" * 1001)

    assert response.status_code == 422
    assert champs_en_erreur(response) == ["commentaire"]
    assert avis_en_base(db) == []


def test_ac_02_2_commentaire_de_1000_caracteres_entoure_despaces_nettoye(
    client_bob: TestClient, pret_termine: int, db: Session
) -> None:
    commentaire = "a" * 1000

    response = noter(client_bob, pret_termine, note=4, commentaire=f"  \n{commentaire}\t  ")

    assert response.status_code == 201
    assert response.json()["commentaire"] == commentaire
    assert avis_en_base(db) == [(4, commentaire)]


def test_avis_champ_en_trop_renvoie_422(
    client_bob: TestClient, pret_termine: int, db: Session
) -> None:
    response = noter(client_bob, pret_termine, note=4, borrower_id=1)

    assert response.status_code == 422
    assert champs_en_erreur(response) == ["borrower_id"]
    assert avis_en_base(db) == []


def test_avis_commentaire_non_textuel_refuse_en_francais(
    client_bob: TestClient, pret_termine: int, db: Session
) -> None:
    response = noter(client_bob, pret_termine, note=4, commentaire=5)

    assert response.status_code == 422
    assert champs_en_erreur(response) == ["commentaire"]
    assert "doit être un texte" in response.json()["detail"][0]["msg"]
    assert avis_en_base(db) == []


def test_ac_02_20_emprunteur_proprietaire_ne_peut_pas_noter(
    client_alice: TestClient, item_velo: dict[str, Any], db: Session
) -> None:
    reservation = client_alice.post(
        "/reservations",
        json={"item_id": item_velo["id"], "date_debut": "2026-09-01", "date_fin": "2026-09-05"},
    ).json()
    url = f"/reservations/{reservation['id']}/cloture"
    assert client_alice.post(url).status_code == 200

    assert noter(client_alice, reservation["id"], note=5).status_code == 403
    assert avis_en_base(db) == []


def test_avis_simultane_renvoie_409(
    client_bob: TestClient,
    pret_termine: int,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert noter(client_bob, pret_termine, note=5).status_code == 201
    # La seconde requête a lu la base avant la première : elle ne voit aucun avis.
    monkeypatch.setattr(AvisRepository, "get_by_reservation", lambda self, _id: None)

    response = noter(client_bob, pret_termine, note=1)

    assert response.status_code == 409
    assert avis_en_base(db) == [(5, None)]
