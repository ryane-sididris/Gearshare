"""Moyenne et nombre d'avis d'une annonce (US-03) : GET /items/{id}.

`item_velo` et `item_tente` appartiennent à Alice, Bob emprunte et note.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def noter_un_pret(client_alice: TestClient, client_bob: TestClient) -> Any:
    """Joue un prêt complet (réservation, clôture, avis) sur l'annonce donnée."""
    mois = iter(range(1, 13))  # un créneau différent à chaque prêt

    def jouer(item_id: int, note: int, commentaire: str | None = None) -> None:
        m = next(mois)
        reservation = client_bob.post(
            "/reservations",
            json={
                "item_id": item_id,
                "date_debut": f"2026-{m:02d}-01",
                "date_fin": f"2026-{m:02d}-05",
            },
        )
        assert reservation.status_code == 201
        url = f"/reservations/{reservation.json()['id']}"
        assert client_alice.post(f"{url}/cloture").status_code == 200
        avis = client_bob.post(f"{url}/avis", json={"note": note, "commentaire": commentaire})
        assert avis.status_code == 201

    return jouer


def resume(client: TestClient, item_id: int) -> tuple[int, float | None]:
    response = client.get(f"/items/{item_id}")
    assert response.status_code == 200
    return response.json()["nb_avis"], response.json()["note_moyenne"]


@pytest.mark.parametrize(
    ("notes", "moyenne"),
    [([5, 5, 4], 4.7), ([4, 4, 4, 5], 4.3)],  # 4,25 s'arrondit à 4,3
)
def test_ac_03_1_moyenne_arrondie_a_une_decimale(
    client: TestClient,
    item_velo: dict[str, Any],
    noter_un_pret: Any,
    notes: list[int],
    moyenne: float,
) -> None:
    for note in notes:
        noter_un_pret(item_velo["id"], note)

    assert resume(client, item_velo["id"])[1] == moyenne


def test_ac_03_2_nombre_d_avis_affiche(
    client: TestClient, item_velo: dict[str, Any], noter_un_pret: Any
) -> None:
    noter_un_pret(item_velo["id"], 3)
    noter_un_pret(item_velo["id"], 3)

    assert resume(client, item_velo["id"])[0] == 2


def test_ac_03_3_annonce_sans_avis_sans_note(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    assert resume(client, item_velo["id"]) == (0, None)


def test_ac_03_4_visiteur_voit_moyenne_et_nombre(
    client: TestClient, item_velo: dict[str, Any], noter_un_pret: Any
) -> None:
    noter_un_pret(item_velo["id"], 4)

    assert "authorization" not in client.headers
    assert resume(client, item_velo["id"]) == (1, 4.0)


def test_ac_03_5_avis_des_autres_annonces_ignores(
    client: TestClient,
    item_velo: dict[str, Any],
    item_tente: dict[str, Any],
    noter_un_pret: Any,
) -> None:
    noter_un_pret(item_velo["id"], 5)
    noter_un_pret(item_tente["id"], 1)

    assert resume(client, item_velo["id"]) == (1, 5.0)
    assert resume(client, item_tente["id"]) == (1, 1.0)


def test_ac_03_6_commentaire_non_expose(
    client: TestClient,
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    noter_un_pret: Any,
) -> None:
    secret = "Commentaire à ne pas divulguer"
    noter_un_pret(item_velo["id"], 4, secret)
    reservation_id = client_bob.get("/reservations").json()[0]["id"]

    reponses = [client.get(f"/items/{item_velo['id']}"), client.get("/items")]
    for connecte in (client_alice, client_bob):
        reponses.append(connecte.get("/reservations"))
        reponses.append(connecte.get(f"/reservations/{reservation_id}"))

    for response in reponses:
        assert response.status_code == 200
        assert secret not in response.text


def test_ac_03_7_annonce_inexistante_introuvable(client: TestClient) -> None:
    response = client.get("/items/999999")

    assert response.status_code == 404
    assert "note_moyenne" not in response.json()
