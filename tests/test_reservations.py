from typing import Any

import pytest
from fastapi.testclient import TestClient

RESERVATION_VALIDE: dict[str, Any] = {
    "item_id": 1,
    "date_debut": "2026-09-01",
    "date_fin": "2026-09-05",
}


def champs_en_erreur(response: Any) -> list[str]:
    return [erreur["loc"][-1] for erreur in response.json()["detail"]]


def creer_reservation(client: TestClient, **surcharges: Any) -> dict[str, Any]:
    response = client.post("/reservations", json={**RESERVATION_VALIDE, **surcharges})
    assert response.status_code == 201
    return response.json()


# --- Création ---------------------------------------------------------------


def test_creer_reservation_valide_renvoie_201_et_statut_active(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client.post(
        "/reservations",
        json={"item_id": item_velo["id"], "date_debut": "2026-09-01", "date_fin": "2026-09-05"},
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "item_id": item_velo["id"],
        "date_debut": "2026-09-01",
        "date_fin": "2026-09-05",
        "statut": "active",
    }


def test_creer_deux_reservations_attribue_des_ids_croissants(client: TestClient) -> None:
    premiere = creer_reservation(client)
    seconde = creer_reservation(client)

    assert (premiere["id"], seconde["id"]) == (1, 2)


def test_reservation_creee_est_relisible_par_get(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.get(f"/reservations/{reservation_active['id']}")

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
    client: TestClient, date_debut: str, date_fin: str
) -> None:
    response = client.post(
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
    client: TestClient, payload: dict[str, Any], champ_en_erreur: str
) -> None:
    response = client.post("/reservations", json=payload)

    assert response.status_code == 422
    assert champ_en_erreur in champs_en_erreur(response)


def test_reserver_un_item_inexistant_est_accepte(client: TestClient) -> None:
    # Limite connue, documentée dans SPEC-reservations.md : item_id n'est pas vérifié.
    assert client.get("/items/999").status_code == 404

    response = client.post("/reservations", json={**RESERVATION_VALIDE, "item_id": 999})

    assert response.status_code == 201
    assert response.json()["item_id"] == 999


# --- Lecture ----------------------------------------------------------------


def test_lire_reservation_absente_renvoie_404(client: TestClient) -> None:
    response = client.get("/reservations/999")

    assert response.status_code == 404


@pytest.mark.parametrize("reservation_id", ["0", "-1", "abc"])
def test_lire_reservation_avec_id_invalide_renvoie_422(
    client: TestClient, reservation_id: str
) -> None:
    response = client.get(f"/reservations/{reservation_id}")

    assert response.status_code == 422


# --- Liste ------------------------------------------------------------------


def test_lister_sans_reservation_renvoie_une_liste_vide(client: TestClient) -> None:
    response = client.get("/reservations")

    assert response.status_code == 200
    assert response.json() == []


def test_lister_avec_item_id_ne_renvoie_que_les_reservations_de_cet_item(
    client: TestClient,
) -> None:
    creer_reservation(client, item_id=1)
    sur_item_2 = creer_reservation(client, item_id=2)

    response = client.get("/reservations", params={"item_id": 2})

    assert response.status_code == 200
    assert response.json() == [sur_item_2]


def test_lister_avec_item_id_sans_reservation_renvoie_une_liste_vide(
    client: TestClient,
) -> None:
    creer_reservation(client, item_id=1)

    response = client.get("/reservations", params={"item_id": 2})

    assert response.status_code == 200
    assert response.json() == []


def test_lister_avec_limit_borne_le_resultat(client: TestClient) -> None:
    for _ in range(3):
        creer_reservation(client)

    response = client.get("/reservations", params={"limit": 2})

    assert [r["id"] for r in response.json()] == [1, 2]


@pytest.mark.parametrize(
    "params",
    [{"item_id": 0}, {"item_id": "abc"}, {"limit": 0}, {"limit": 101}, {"limit": "abc"}],
)
def test_lister_avec_parametres_invalides_renvoie_422(
    client: TestClient, params: dict[str, Any]
) -> None:
    response = client.get("/reservations", params=params)

    assert response.status_code == 422


# --- Annulation -------------------------------------------------------------


def test_annuler_une_reservation_active_renvoie_200_et_statut_annulee(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.post(f"/reservations/{reservation_active['id']}/annuler")

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"
    relue = client.get(f"/reservations/{reservation_active['id']}")
    assert relue.json()["statut"] == "annulee"


def test_annuler_une_reservation_absente_renvoie_404(client: TestClient) -> None:
    response = client.post("/reservations/999/annuler")

    assert response.status_code == 404


def test_annuler_une_reservation_deja_annulee_renvoie_409(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    # Given : une réservation qui a déjà été annulée.
    client.post(f"/reservations/{reservation_active['id']}/annuler")

    # When : on demande une seconde annulation.
    response = client.post(f"/reservations/{reservation_active['id']}/annuler")

    # Then : conflit, et la réservation reste annulée.
    assert response.status_code == 409
    relue = client.get(f"/reservations/{reservation_active['id']}")
    assert relue.json()["statut"] == "annulee"


@pytest.mark.parametrize("reservation_id", ["0", "abc"])
def test_annuler_avec_id_invalide_renvoie_422(client: TestClient, reservation_id: str) -> None:
    response = client.post(f"/reservations/{reservation_id}/annuler")

    assert response.status_code == 422
