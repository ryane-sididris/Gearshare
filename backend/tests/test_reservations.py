from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Avis, Reservation, User

DATES_VALIDES: dict[str, Any] = {"date_debut": "2026-09-01", "date_fin": "2026-09-05"}
# Pour les cas de validation pure : le 422 sort du schéma, avant que l'item soit cherché.
RESERVATION_VALIDE: dict[str, Any] = {"item_id": 1, **DATES_VALIDES}
ANNULATION: dict[str, str] = {"statut": "annulee"}


def champs_en_erreur(response: Any) -> list[str]:
    return [erreur["loc"][-1] for erreur in response.json()["detail"]]


def creer_reservation(client: TestClient, item_id: int, **surcharges: Any) -> dict[str, Any]:
    response = client.post(
        "/reservations", json={"item_id": item_id, **DATES_VALIDES, **surcharges}
    )
    assert response.status_code == 201
    return response.json()


# --- Création ---------------------------------------------------------------


def test_creer_reservation_valide_renvoie_201_et_statut_active(
    client_bob: TestClient, item_velo: dict[str, Any], bob: User
) -> None:
    response = client_bob.post(
        "/reservations",
        json={"item_id": item_velo["id"], "date_debut": "2026-09-01", "date_fin": "2026-09-05"},
    )

    assert response.status_code == 201
    corps = response.json()
    assert corps.pop("id") > 0  # la séquence PostgreSQL n'est pas remise à zéro par le rollback
    assert corps == {
        "item_id": item_velo["id"],
        "borrower_id": bob.id,  # l'emprunteur vient du jeton
        "date_debut": "2026-09-01",
        "date_fin": "2026-09-05",
        "statut": "active",
        "a_un_avis": False,
    }


def test_reservation_avec_avis_est_signalee(
    client_bob: TestClient, item_velo: dict[str, Any], db: Session
) -> None:
    notee = creer_reservation(client_bob, item_velo["id"])
    sans_avis = creer_reservation(
        client_bob, item_velo["id"], date_debut="2026-10-01", date_fin="2026-10-05"
    )
    db.add(Avis(reservation=db.get(Reservation, notee["id"]), note=4))
    db.flush()

    relue = client_bob.get(f"/reservations/{notee['id']}")
    liste = client_bob.get("/reservations")

    assert relue.json()["a_un_avis"] is True
    assert {r["id"]: r["a_un_avis"] for r in liste.json()} == {
        notee["id"]: True,
        sans_avis["id"]: False,
    }


def test_creer_deux_reservations_attribue_des_ids_croissants(
    client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    premiere = creer_reservation(client_bob, item_velo["id"])
    # Autres dates : deux réservations sur le même créneau seraient en conflit (409).
    seconde = creer_reservation(
        client_bob, item_velo["id"], date_debut="2026-10-01", date_fin="2026-10-05"
    )

    assert seconde["id"] > premiere["id"]


def test_reservation_creee_est_relisible_par_get(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client_bob.get(f"/reservations/{reservation_active['id']}")

    assert response.status_code == 200
    assert response.json() == reservation_active


@pytest.mark.parametrize(
    ("date_debut", "date_fin"),
    [
        ("2026-09-05", "2026-09-01"),  # inversées
        ("2026-09-01", "2026-09-01"),  # égales
    ],
)
def test_creer_reservation_avec_dates_incoherentes_renvoie_422(
    client_bob: TestClient, date_debut: str, date_fin: str
) -> None:
    response = client_bob.post(
        "/reservations",
        json={"item_id": 1, "date_debut": date_debut, "date_fin": date_fin},
    )

    assert response.status_code == 422
    premiere_erreur = response.json()["detail"][0]
    assert premiere_erreur["type"] == "value_error"
    assert "postérieure" in premiere_erreur["msg"]


@pytest.mark.parametrize(
    ("payload", "champ_en_erreur"),
    [
        ({**RESERVATION_VALIDE, "item_id": 0}, "item_id"),
        ({**RESERVATION_VALIDE, "item_id": -1}, "item_id"),
        ({"date_debut": "2026-09-01", "date_fin": "2026-09-05"}, "item_id"),  # manquant
        ({"item_id": 1, "date_debut": "2026-09-01"}, "date_fin"),  # manquant
        ({"item_id": 1, "date_fin": "2026-09-05"}, "date_debut"),  # manquant
        ({**RESERVATION_VALIDE, "date_debut": "pas-une-date"}, "date_debut"),
        ({**RESERVATION_VALIDE, "couleur": "rouge"}, "couleur"),  # inconnu
    ],
)
def test_creer_reservation_invalide_renvoie_422(
    client_bob: TestClient, payload: dict[str, Any], champ_en_erreur: str
) -> None:
    response = client_bob.post("/reservations", json=payload)

    assert response.status_code == 422
    assert champ_en_erreur in champs_en_erreur(response)


def test_reserver_un_item_inexistant_renvoie_404(client_bob: TestClient) -> None:
    # Depuis l'étape 7 de la séance 4, le service vérifie que l'item existe.
    assert client_bob.get("/items/999").status_code == 404

    response = client_bob.post("/reservations", json={**RESERVATION_VALIDE, "item_id": 999})

    assert response.status_code == 404
    assert "introuvable" in response.json()["detail"]


# --- Lecture ----------------------------------------------------------------


def test_lire_reservation_absente_renvoie_404(client_bob: TestClient) -> None:
    response = client_bob.get("/reservations/999")

    assert response.status_code == 404


@pytest.mark.parametrize("reservation_id", ["0", "-1", "abc"])
def test_lire_reservation_avec_id_invalide_renvoie_422(
    client_bob: TestClient, reservation_id: str
) -> None:
    response = client_bob.get(f"/reservations/{reservation_id}")

    assert response.status_code == 422


# --- Liste ------------------------------------------------------------------


def test_lister_sans_reservation_renvoie_une_liste_vide(client_bob: TestClient) -> None:
    response = client_bob.get("/reservations")

    assert response.status_code == 200
    assert response.json() == []


def test_lister_avec_item_id_ne_renvoie_que_les_reservations_de_cet_item(
    client_bob: TestClient, item_velo: dict[str, Any], item_tente: dict[str, Any]
) -> None:
    creer_reservation(client_bob, item_velo["id"])
    sur_la_tente = creer_reservation(client_bob, item_tente["id"])

    response = client_bob.get("/reservations", params={"item_id": item_tente["id"]})

    assert response.status_code == 200
    assert response.json() == [sur_la_tente]


def test_lister_avec_item_id_sans_reservation_renvoie_une_liste_vide(
    client_bob: TestClient, item_velo: dict[str, Any], item_tente: dict[str, Any]
) -> None:
    creer_reservation(client_bob, item_velo["id"])

    response = client_bob.get("/reservations", params={"item_id": item_tente["id"]})

    assert response.status_code == 200
    assert response.json() == []


def test_lister_avec_limit_borne_le_resultat(
    client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    # Trois créneaux distincts : sur le même créneau, les suivants seraient en conflit.
    creneaux = [
        ("2026-09-01", "2026-09-05"),
        ("2026-10-01", "2026-10-05"),
        ("2026-11-01", "2026-11-05"),
    ]
    ids = [
        creer_reservation(client_bob, item_velo["id"], date_debut=debut, date_fin=fin)["id"]
        for debut, fin in creneaux
    ]

    response = client_bob.get("/reservations", params={"limit": 2})

    assert [r["id"] for r in response.json()] == ids[:2]


@pytest.mark.parametrize(
    "params",
    [{"item_id": 0}, {"item_id": "abc"}, {"limit": 0}, {"limit": 101}, {"limit": "abc"}],
)
def test_lister_avec_parametres_invalides_renvoie_422(
    client_bob: TestClient, params: dict[str, Any]
) -> None:
    response = client_bob.get("/reservations", params=params)

    assert response.status_code == 422


# --- Annulation -------------------------------------------------------------


def test_annuler_une_reservation_active_renvoie_200_et_statut_annulee(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client_bob.patch(f"/reservations/{reservation_active['id']}", json=ANNULATION)

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"
    relue = client_bob.get(f"/reservations/{reservation_active['id']}")
    assert relue.json()["statut"] == "annulee"


def test_annuler_une_reservation_absente_renvoie_404(client_bob: TestClient) -> None:
    response = client_bob.patch("/reservations/999", json=ANNULATION)

    assert response.status_code == 404


def test_annuler_une_reservation_deja_annulee_renvoie_409(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    # Given : une réservation qui a déjà été annulée.
    client_bob.patch(f"/reservations/{reservation_active['id']}", json=ANNULATION)

    # When : on demande une seconde annulation.
    response = client_bob.patch(f"/reservations/{reservation_active['id']}", json=ANNULATION)

    # Then : conflit, et la réservation reste annulée.
    assert response.status_code == 409
    relue = client_bob.get(f"/reservations/{reservation_active['id']}")
    assert relue.json()["statut"] == "annulee"


@pytest.mark.parametrize("reservation_id", ["0", "abc"])
def test_annuler_avec_id_invalide_renvoie_422(
    client_bob: TestClient, reservation_id: str
) -> None:
    response = client_bob.patch(f"/reservations/{reservation_id}", json=ANNULATION)

    assert response.status_code == 422
