from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Item, User

ITEM_VALIDE: dict[str, Any] = {"titre": "Vélo de ville", "tarif_jour": 8.5}


def champs_en_erreur(response: Any) -> list[str]:
    return [erreur["loc"][-1] for erreur in response.json()["detail"]]


# --- Création ---------------------------------------------------------------


def test_creer_item_valide_renvoie_201_avec_valeurs_par_defaut(
    client_alice: TestClient, alice: User
) -> None:
    response = client_alice.post("/items", json=ITEM_VALIDE)

    assert response.status_code == 201
    corps = response.json()
    assert corps["id"] > 0  # la séquence PostgreSQL n'est pas remise à zéro par le rollback
    assert corps["titre"] == "Vélo de ville"
    assert corps["description"] is None
    assert corps["disponible"] is True
    assert corps["tarif_jour"] == "8.50"  # Decimal : sérialisé en chaîne
    assert corps["owner"] == {"id": alice.id, "display_name": "Alice"}  # vient du jeton


def test_creer_deux_items_attribue_des_ids_croissants(client_alice: TestClient) -> None:
    premier = client_alice.post("/items", json=ITEM_VALIDE).json()
    second = client_alice.post("/items", json=ITEM_VALIDE).json()

    assert second["id"] > premier["id"]


def test_item_cree_est_relisible_par_get(client: TestClient, item_velo: dict[str, Any]) -> None:
    response = client.get(f"/items/{item_velo['id']}")

    assert response.status_code == 200
    assert response.json() == {**item_velo, "nb_avis": 0, "note_moyenne": None}


@pytest.mark.parametrize(
    ("payload", "champ_en_erreur"),
    [
        ({"titre": "ab", "tarif_jour": 8.5}, "titre"),  # trop court
        ({"titre": "x" * 121, "tarif_jour": 8.5}, "titre"),  # trop long
        ({"titre": "Vélo de ville", "description": "x" * 1001, "tarif_jour": 8.5}, "description"),
        ({"titre": "Vélo de ville", "tarif_jour": 0}, "tarif_jour"),  # nul
        ({"titre": "Vélo de ville", "tarif_jour": -3}, "tarif_jour"),  # négatif
        ({"titre": "Vélo de ville"}, "tarif_jour"),  # manquant
        ({"tarif_jour": 8.5}, "titre"),  # manquant
        ({"titre": "Vélo de ville", "tarif_jour": 8.5, "couleur": "rouge"}, "couleur"),  # inconnu
    ],
)
def test_creer_item_invalide_renvoie_422(
    client_alice: TestClient, payload: dict[str, Any], champ_en_erreur: str
) -> None:
    response = client_alice.post("/items", json=payload)

    assert response.status_code == 422
    assert champ_en_erreur in champs_en_erreur(response)


# --- Lecture ----------------------------------------------------------------


def test_lire_item_absent_renvoie_404(client: TestClient) -> None:
    response = client.get("/items/999")

    assert response.status_code == 404


@pytest.mark.parametrize("item_id", ["0", "-1", "abc"])
def test_lire_item_avec_id_invalide_renvoie_422(client: TestClient, item_id: str) -> None:
    response = client.get(f"/items/{item_id}")

    assert response.status_code == 422


def test_lister_sans_item_renvoie_une_liste_vide(client: TestClient) -> None:
    response = client.get("/items")

    assert response.status_code == 200
    assert response.json() == []


def test_lister_avec_skip_saute_les_premiers(
    client: TestClient, db: Session, alice: User
) -> None:
    # Given : cinquante items, insérés par la session de test sans passer par cinquante requêtes.
    items = [
        Item(owner_id=alice.id, titre=f"Item {i}", tarif_jour=Decimal("5.00"))
        for i in range(1, 51)
    ]
    db.add_all(items)
    db.flush()
    ids = [item.id for item in items]

    response = client.get("/items", params={"skip": 40, "limit": 20})

    assert [item["id"] for item in response.json()] == ids[40:]


def test_lister_avec_limit_borne_le_resultat(
    client: TestClient, client_alice: TestClient
) -> None:
    ids = [client_alice.post("/items", json=ITEM_VALIDE).json()["id"] for _ in range(3)]

    response = client.get("/items", params={"limit": 2})

    assert [item["id"] for item in response.json()] == ids[:2]


@pytest.mark.parametrize(
    "params",
    [{"limit": 0}, {"limit": 101}, {"skip": -1}, {"limit": "abc"}],
)
def test_lister_avec_pagination_invalide_renvoie_422(
    client: TestClient, params: dict[str, Any]
) -> None:
    response = client.get("/items", params=params)

    assert response.status_code == 422


def test_lister_avec_q_filtre_sur_le_titre_sans_tenir_compte_de_la_casse(
    client: TestClient, client_alice: TestClient
) -> None:
    client_alice.post("/items", json={"titre": "Vélo de ville", "tarif_jour": 8.5})
    client_alice.post("/items", json={"titre": "Tente deux places", "tarif_jour": 12.0})

    response = client.get("/items", params={"q": "VÉLO"})

    assert [item["titre"] for item in response.json()] == ["Vélo de ville"]


def test_lister_avec_disponible_filtre_les_items(
    client: TestClient, client_alice: TestClient
) -> None:
    client_alice.post("/items", json={"titre": "Vélo de ville", "tarif_jour": 8.5})
    client_alice.post(
        "/items", json={"titre": "Tente deux places", "tarif_jour": 12.0, "disponible": False}
    )

    response = client.get("/items", params={"disponible": "false"})

    assert [item["titre"] for item in response.json()] == ["Tente deux places"]


def test_lister_avec_disponible_non_booleen_renvoie_422(client: TestClient) -> None:
    response = client.get("/items", params={"disponible": "oui"})

    assert response.status_code == 422


# --- Remplacement (PUT) -----------------------------------------------------


def test_remplacer_item_change_tous_les_champs_et_garde_l_id(
    client: TestClient, client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    nouveau = {
        "titre": "Vélo pliant",
        "description": "Se range dans un coffre",
        "tarif_jour": 12.0,
        "disponible": False,
    }

    response = client_alice.put(f"/items/{item_velo['id']}", json=nouveau)

    assert response.status_code == 200
    assert response.json() == {
        "id": item_velo["id"],
        **nouveau,
        "tarif_jour": "12.00",  # Decimal : sérialisé en chaîne à deux décimales
        "owner": item_velo["owner"],  # le propriétaire ne change pas
    }
    assert client.get(f"/items/{item_velo['id']}").json()["titre"] == "Vélo pliant"


def test_remplacer_item_absent_renvoie_404(client_alice: TestClient) -> None:
    response = client_alice.put("/items/999", json=ITEM_VALIDE)

    assert response.status_code == 404


def test_remplacer_item_avec_corps_incomplet_renvoie_422(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_alice.put(f"/items/{item_velo['id']}", json={"titre": "Vélo pliant"})

    assert response.status_code == 422
    assert "tarif_jour" in champs_en_erreur(response)


# --- Modification (PATCH) ---------------------------------------------------


def test_modifier_un_seul_champ_laisse_les_autres_inchanges(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_alice.patch(f"/items/{item_velo['id']}", json={"titre": "Vélo pliant"})

    assert response.status_code == 200
    corps = response.json()
    assert corps["titre"] == "Vélo pliant"
    assert corps["description"] == item_velo["description"]
    assert corps["tarif_jour"] == item_velo["tarif_jour"]
    assert corps["disponible"] == item_velo["disponible"]


def test_modifier_description_a_null_efface_la_description(
    client: TestClient, client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_alice.patch(f"/items/{item_velo['id']}", json={"description": None})

    assert response.status_code == 200
    assert response.json()["description"] is None
    assert client.get(f"/items/{item_velo['id']}").json()["description"] is None


def test_modifier_item_absent_renvoie_404(client_alice: TestClient) -> None:
    response = client_alice.patch("/items/999", json={"titre": "Vélo pliant"})

    assert response.status_code == 404


@pytest.mark.parametrize(
    ("payload", "champ_en_erreur"),
    [
        ({"titre": None}, "titre"),
        ({"tarif_jour": None}, "tarif_jour"),
        ({"disponible": None}, "disponible"),
        ({"titre": "ab"}, "titre"),
        ({"tarif_jour": 0}, "tarif_jour"),
        ({"couleur": "rouge"}, "couleur"),
    ],
)
def test_modifier_item_avec_corps_invalide_renvoie_422(
    client_alice: TestClient,
    item_velo: dict[str, Any],
    payload: dict[str, Any],
    champ_en_erreur: str,
) -> None:
    response = client_alice.patch(f"/items/{item_velo['id']}", json=payload)

    assert response.status_code == 422
    assert champ_en_erreur in champs_en_erreur(response)


# --- Suppression ------------------------------------------------------------


def test_supprimer_item_renvoie_204_sans_corps_puis_get_renvoie_404(
    client: TestClient, client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_alice.delete(f"/items/{item_velo['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/items/{item_velo['id']}").status_code == 404


def test_supprimer_item_absent_renvoie_404(client_alice: TestClient) -> None:
    response = client_alice.delete("/items/999")

    assert response.status_code == 404


def test_supprimer_deux_fois_le_meme_item_renvoie_404_la_seconde_fois(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    client_alice.delete(f"/items/{item_velo['id']}")

    response = client_alice.delete(f"/items/{item_velo['id']}")

    assert response.status_code == 404
