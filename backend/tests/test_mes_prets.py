"""« Mes prêts » : GET /reservations/mes-prets (US-01 et US-02).

`item_velo` et `item_tente` appartiennent à Alice, `reservation_active` est une réservation de Bob,
Carol est une autre utilisatrice.
"""

from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.models import User

CLES_D_UNE_LIGNE = {
    "id",
    "item_id",
    "item_titre",
    "date_debut",
    "date_fin",
    "statut",
    "a_un_avis",
}


def reserver(
    client: TestClient, item_id: int, debut: str = "2026-09-01", fin: str = "2026-09-05"
) -> dict[str, Any]:
    response = client.post(
        "/reservations", json={"item_id": item_id, "date_debut": debut, "date_fin": fin}
    )
    assert response.status_code == 201
    return response.json()


def mes_prets(client: TestClient) -> dict[str, list[dict[str, Any]]]:
    response = client.get("/reservations/mes-prets")
    assert response.status_code == 200
    return response.json()


def ids(lignes: list[dict[str, Any]]) -> list[int]:
    return [ligne["id"] for ligne in lignes]


def cloturer(client: TestClient, reservation_id: int) -> None:
    assert client.post(f"/reservations/{reservation_id}/cloture").status_code == 200


def annuler(client: TestClient, reservation_id: int) -> None:
    url = f"/reservations/{reservation_id}"
    assert client.patch(url, json={"statut": "annulee"}).status_code == 200


def noter(client: TestClient, reservation_id: int, **corps: Any) -> None:
    url = f"/reservations/{reservation_id}/avis"
    assert client.post(url, json=corps).status_code == 201


@pytest.fixture
def trois_statuts(
    client_alice: TestClient, client_bob: TestClient, item_velo: dict[str, Any]
) -> dict[int, str]:
    """Trois réservations de Bob sur le matériel d'Alice : {id: statut attendu}."""
    active = reserver(client_bob, item_velo["id"], "2026-09-01", "2026-09-05")
    terminee = reserver(client_bob, item_velo["id"], "2026-10-01", "2026-10-05")
    annulee = reserver(client_bob, item_velo["id"], "2026-11-01", "2026-11-05")
    cloturer(client_alice, terminee["id"])
    annuler(client_bob, annulee["id"])
    return {active["id"]: "active", terminee["id"]: "terminee", annulee["id"]: "annulee"}


@pytest.fixture
def dans_le_desordre(client_bob: TestClient, item_velo: dict[str, Any]) -> list[int]:
    """Réservations créées dans le désordre des dates. Renvoie les ids dans l'ordre attendu."""
    mars = reserver(client_bob, item_velo["id"], "2026-03-01", "2026-03-05")
    mai = reserver(client_bob, item_velo["id"], "2026-05-01", "2026-05-05")
    janvier = reserver(client_bob, item_velo["id"], "2026-01-01", "2026-01-05")
    return [mai["id"], mars["id"], janvier["id"]]


@pytest.fixture
def meme_jour(
    client_bob: TestClient, item_velo: dict[str, Any], item_tente: dict[str, Any]
) -> list[int]:
    """Deux réservations qui commencent le même jour : la plus récente est attendue d'abord."""
    # Le vélo (annonce créée en premier) est réservé en premier : l'ordre des annonces et celui
    # des réservations sont tous deux l'inverse de l'ordre attendu, seul le tri peut le donner.
    premiere = reserver(client_bob, item_velo["id"])
    seconde = reserver(client_bob, item_tente["id"])
    return [seconde["id"], premiere["id"]]


# --- US-01 : mes emprunts ----------------------------------------------------


def test_ac_01_1_deux_reservations_de_bob_dans_ses_emprunts(
    client_bob: TestClient, item_velo: dict[str, Any], item_tente: dict[str, Any]
) -> None:
    velo = reserver(client_bob, item_velo["id"])
    tente = reserver(client_bob, item_tente["id"])

    listes = mes_prets(client_bob)

    assert sorted(ids(listes["emprunts"])) == sorted([velo["id"], tente["id"]])
    assert listes["prets"] == []


def test_ac_01_2_emprunt_avec_titre_et_dates(
    client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    [ligne] = mes_prets(client_bob)["emprunts"]

    assert ligne["item_id"] == reservation_active["item_id"]
    assert ligne["item_titre"] == "Vélo de ville"
    assert (ligne["date_debut"], ligne["date_fin"]) == ("2026-09-01", "2026-09-05")


def test_ac_01_4_emprunts_actif_termine_annule_avec_leur_statut(
    client_bob: TestClient, trois_statuts: dict[int, str]
) -> None:
    lignes = mes_prets(client_bob)["emprunts"]

    assert {ligne["id"]: ligne["statut"] for ligne in lignes} == trois_statuts


def test_ac_01_5_emprunt_note_signale(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    cloturer(client_alice, reservation_active["id"])
    noter(client_bob, reservation_active["id"], note=4)

    [ligne] = mes_prets(client_bob)["emprunts"]

    assert ligne["a_un_avis"] is True


def test_ac_01_6_emprunt_termine_sans_avis_signale(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    cloturer(client_alice, reservation_active["id"])

    [ligne] = mes_prets(client_bob)["emprunts"]

    assert ligne["a_un_avis"] is False


def test_ac_01_7_emprunts_classes_par_date_de_debut_decroissante(
    client_bob: TestClient, dans_le_desordre: list[int]
) -> None:
    assert ids(mes_prets(client_bob)["emprunts"]) == dans_le_desordre


def test_ac_01_9_emprunts_de_carol_absents(
    client_bob: TestClient,
    client_carol: TestClient,
    item_tente: dict[str, Any],
    reservation_active: dict[str, Any],
) -> None:
    reserver(client_carol, item_tente["id"])

    assert ids(mes_prets(client_bob)["emprunts"]) == [reservation_active["id"]]


@pytest.mark.parametrize("parametre", ["borrower_id", "owner_id", "user_id"])
def test_ac_01_10_parametre_designant_carol_ignore(
    client_bob: TestClient,
    client_carol: TestClient,
    carol: User,
    item_tente: dict[str, Any],
    reservation_active: dict[str, Any],
    parametre: str,
) -> None:
    reserver(client_carol, item_tente["id"])

    response = client_bob.get("/reservations/mes-prets", params={parametre: carol.id})

    assert response.status_code == 200
    assert response.json() == mes_prets(client_bob)
    assert ids(response.json()["emprunts"]) == [reservation_active["id"]]


def test_ac_01_14_emprunt_sur_annonce_indisponible_conserve(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    url = f"/items/{reservation_active['item_id']}"
    assert client_alice.patch(url, json={"disponible": False}).status_code == 200

    assert ids(mes_prets(client_bob)["emprunts"]) == [reservation_active["id"]]


def test_ac_01_15_emprunt_sur_annonce_supprimee_absent(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    assert client_alice.delete(f"/items/{reservation_active['item_id']}").status_code == 204

    assert mes_prets(client_bob)["emprunts"] == []


def test_ac_01_16_meme_jour_reservation_la_plus_recente_en_premier(
    client_bob: TestClient, meme_jour: list[int]
) -> None:
    assert ids(mes_prets(client_bob)["emprunts"]) == meme_jour


def test_ac_01_17_reservation_a_venir_active(
    client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    debut = date.today() + timedelta(days=10)
    fin = debut + timedelta(days=3)
    reservation = reserver(client_bob, item_velo["id"], debut.isoformat(), fin.isoformat())

    [ligne] = mes_prets(client_bob)["emprunts"]

    assert (ligne["id"], ligne["statut"]) == (reservation["id"], "active")


# --- US-02 : prêts de mon matériel -------------------------------------------


def test_ac_02_1_reservations_de_deux_annonces_dans_les_prets(
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    item_tente: dict[str, Any],
) -> None:
    velo = reserver(client_bob, item_velo["id"])
    tente = reserver(client_bob, item_tente["id"])

    listes = mes_prets(client_alice)

    assert sorted(ids(listes["prets"])) == sorted([velo["id"], tente["id"]])
    assert listes["emprunts"] == []


def test_ac_02_2_pret_avec_titre_et_dates(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    [ligne] = mes_prets(client_alice)["prets"]

    assert ligne["item_id"] == reservation_active["item_id"]
    assert ligne["item_titre"] == "Vélo de ville"
    assert (ligne["date_debut"], ligne["date_fin"]) == ("2026-09-01", "2026-09-05")


def test_ac_02_4_prets_actif_termine_annule_avec_leur_statut(
    client_alice: TestClient, trois_statuts: dict[int, str]
) -> None:
    lignes = mes_prets(client_alice)["prets"]

    assert {ligne["id"]: ligne["statut"] for ligne in lignes} == trois_statuts


def test_ac_02_5_avis_signale_sans_note_ni_commentaire(
    client_alice: TestClient, client_bob: TestClient, reservation_active: dict[str, Any]
) -> None:
    cloturer(client_alice, reservation_active["id"])
    noter(client_bob, reservation_active["id"], note=4, commentaire="Très bon vélo")

    response = client_alice.get("/reservations/mes-prets")

    [ligne] = response.json()["prets"]
    assert ligne["a_un_avis"] is True
    assert set(ligne) == CLES_D_UNE_LIGNE
    assert "Très bon vélo" not in response.text


def test_ac_02_6_pret_termine_sans_avis_signale(
    client_alice: TestClient, reservation_active: dict[str, Any]
) -> None:
    cloturer(client_alice, reservation_active["id"])

    [ligne] = mes_prets(client_alice)["prets"]

    assert ligne["a_un_avis"] is False


def test_ac_02_7_prets_classes_par_date_de_debut_decroissante(
    client_alice: TestClient, dans_le_desordre: list[int]
) -> None:
    assert ids(mes_prets(client_alice)["prets"]) == dans_le_desordre


def test_ac_02_9_pret_sans_identite_de_l_emprunteur(
    client_alice: TestClient, bob: User, reservation_active: dict[str, Any]
) -> None:
    response = client_alice.get("/reservations/mes-prets")

    [ligne] = response.json()["prets"]
    assert set(ligne) == CLES_D_UNE_LIGNE
    assert bob.display_name not in response.text
    assert bob.email not in response.text


def test_ac_02_10_reservation_d_alice_absente_des_listes_de_carol(
    client_carol: TestClient, reservation_active: dict[str, Any]
) -> None:
    assert mes_prets(client_carol) == {"emprunts": [], "prets": []}


def test_ac_02_11_anonyme_ne_recoit_aucun_pret(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.get("/reservations/mes-prets")

    assert response.status_code == 401
    assert response.json() == {"detail": "Identifiants invalides"}


def test_ac_02_12_meme_jour_reservation_la_plus_recente_en_premier(
    client_alice: TestClient, meme_jour: list[int]
) -> None:
    assert ids(mes_prets(client_alice)["prets"]) == meme_jour


def test_reservation_sur_son_propre_materiel_figure_dans_les_deux_listes(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    reservation = reserver(client_alice, item_velo["id"])

    listes = mes_prets(client_alice)

    assert ids(listes["emprunts"]) == [reservation["id"]]
    assert ids(listes["prets"]) == [reservation["id"]]
