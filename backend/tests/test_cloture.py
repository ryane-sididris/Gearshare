"""Clôture d'un prêt (US-01) : POST /reservations/{id}/cloture.

`item_velo` appartient à Alice, `reservation_active` est une réservation de Bob, Carol est un tiers.
"""

from datetime import date, timedelta
from typing import Any

from fastapi.testclient import TestClient


def dans(jours: int) -> str:
    """Date relative à aujourd'hui, au format de l'API."""
    return (date.today() + timedelta(days=jours)).isoformat()


def reserver(client: TestClient, item_id: int, debut: int, fin: int) -> dict[str, Any]:
    response = client.post(
        "/reservations",
        json={"item_id": item_id, "date_debut": dans(debut), "date_fin": dans(fin)},
    )
    assert response.status_code == 201
    return response.json()


def cloturer(client: TestClient, reservation_id: int) -> Any:
    return client.post(f"/reservations/{reservation_id}/cloture")


def statut(client: TestClient, reservation_id: int) -> str:
    return client.get(f"/reservations/{reservation_id}").json()["statut"]


def test_ac_01_1_proprietaire_cloture_une_reservation_active(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = cloturer(client_alice, reservation_active["id"])

    assert response.status_code == 200
    assert response.json() == {**reservation_active, "statut": "terminee"}
    assert statut(client_alice, reservation_active["id"]) == "terminee"


def test_ac_01_2_cloture_avant_la_date_de_fin(
    client_alice: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    reservation = reserver(client_bob, item_velo["id"], -2, 5)

    response = cloturer(client_alice, reservation["id"])

    assert response.status_code == 200
    assert statut(client_alice, reservation["id"]) == "terminee"


def test_ac_01_3_anonyme_ne_peut_pas_cloturer(
    client: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = cloturer(client, reservation_active["id"])

    assert response.status_code == 401
    assert statut(client_bob, reservation_active["id"]) == "active"


def test_ac_01_4_emprunteur_ne_peut_pas_cloturer(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = cloturer(client_bob, reservation_active["id"])

    assert response.status_code == 403
    assert statut(client_bob, reservation_active["id"]) == "active"


def test_ac_01_5_tiers_ne_peut_pas_cloturer(
    client_bob: TestClient, client_carol: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = cloturer(client_carol, reservation_active["id"])

    assert response.status_code == 403
    assert statut(client_bob, reservation_active["id"]) == "active"


def test_ac_01_5_tiers_sur_reservation_terminee_recoit_403_avant_409(
    client_alice: TestClient, client_carol: TestClient, reservation_active: dict[str, Any]
) -> None:
    assert cloturer(client_alice, reservation_active["id"]).status_code == 200

    response = cloturer(client_carol, reservation_active["id"])

    assert response.status_code == 403
    assert statut(client_alice, reservation_active["id"]) == "terminee"


def test_ac_01_6_reservation_annulee_non_cloturable(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    url = f"/reservations/{reservation_active['id']}"
    assert client_alice.patch(url, json={"statut": "annulee"}).status_code == 200

    response = cloturer(client_alice, reservation_active["id"])

    assert response.status_code == 409
    assert statut(client_alice, reservation_active["id"]) == "annulee"


def test_ac_01_7_reservation_terminee_non_recloturable(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    assert cloturer(client_alice, reservation_active["id"]).status_code == 200

    response = cloturer(client_alice, reservation_active["id"])

    assert response.status_code == 409
    assert statut(client_alice, reservation_active["id"]) == "terminee"


def test_ac_01_8_reservation_inexistante_introuvable(client_alice: TestClient) -> None:
    assert cloturer(client_alice, 999_999).status_code == 404


def test_ac_01_11_cloture_avant_la_date_de_debut(
    client_alice: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    reservation = reserver(client_bob, item_velo["id"], 3, 7)

    response = cloturer(client_alice, reservation["id"])

    assert response.status_code == 200
    assert statut(client_alice, reservation["id"]) == "terminee"


def test_ac_01_12_jours_restants_reservables_apres_cloture(
    client_alice: TestClient,
    client_bob: TestClient,
    client_carol: TestClient,
    item_velo: dict[str, Any],
) -> None:
    reservation = reserver(client_bob, item_velo["id"], -2, 5)
    restant = {"item_id": item_velo["id"], "date_debut": dans(0), "date_fin": dans(5)}
    assert client_carol.post("/reservations", json=restant).status_code == 409
    assert cloturer(client_alice, reservation["id"]).status_code == 200

    response = client_carol.post("/reservations", json=restant)

    assert response.status_code == 201


def test_patch_vers_terminee_reste_refuse(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    url = f"/reservations/{reservation_active['id']}"

    response = client_alice.patch(url, json={"statut": "terminee"})

    assert response.status_code == 422
    assert statut(client_alice, reservation_active["id"]) == "active"
