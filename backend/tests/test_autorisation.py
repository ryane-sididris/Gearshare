"""Matrice d'autorisation : pour chaque ligne, anonyme / propriétaire / autre utilisateur.

Les trois identités sont des clients de test DISTINCTS (voir conftest.py) : si elles partageaient
une instance, un test pourrait passer au vert sans tester l'identité qu'il annonce.
"""

from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse
from app.models import Item, Reservation, User
from app.repositories.item import ItemRepository
from app.services.item import ItemService

ITEM_VALIDE: dict[str, Any] = {"titre": "Vélo de ville", "tarif_jour": 8.5}
REMPLACEMENT: dict[str, Any] = {"titre": "Vélo pliant", "tarif_jour": 12.0}
DATES: dict[str, str] = {"date_debut": "2026-09-01", "date_fin": "2026-09-05"}
ANNULATION: dict[str, str] = {"statut": "annulee"}


def champs_en_erreur(response: Any) -> list[str]:
    return [erreur["loc"][-1] for erreur in response.json()["detail"]]


def cas(anonyme: int, proprietaire: int, autre: int) -> list[Any]:
    """Les trois cas d'une ligne de la matrice, avec le code HTTP attendu pour chacun."""
    return [
        pytest.param("anonyme", anonyme, id="anonyme"),
        pytest.param("alice", proprietaire, id="proprietaire"),
        pytest.param("bob", autre, id="autre_utilisateur"),
    ]


@pytest.fixture
def identites(
    client: TestClient,
    client_alice: TestClient,
    client_bob: TestClient,
    client_carol: TestClient,
) -> dict[str, TestClient]:
    return {"anonyme": client, "alice": client_alice, "bob": client_bob, "carol": client_carol}


@pytest.fixture
def utilisateurs(alice: User, bob: User, carol: User) -> dict[str, User]:
    return {"alice": alice, "bob": bob, "carol": carol}


def test_les_identites_sont_des_clients_distincts(identites: dict[str, TestClient]) -> None:
    assert len({id(c) for c in identites.values()}) == 4
    assert "authorization" not in identites["anonyme"].headers
    jetons = {n: c.headers["authorization"] for n, c in identites.items() if n != "anonyme"}
    assert len(set(jetons.values())) == 3  # un jeton par utilisateur


# --- GET /items, GET /items/{id} : publics -----------------------------------


@pytest.mark.parametrize(("qui", "attendu"), cas(200, 200, 200))
def test_lister_les_items_est_public(
    identites: dict[str, TestClient], item_velo: dict[str, Any], qui: str, attendu: int
) -> None:
    assert identites[qui].get("/items").status_code == attendu


@pytest.mark.parametrize(("qui", "attendu"), cas(200, 200, 200))
def test_lire_un_item_est_public(
    identites: dict[str, TestClient], item_velo: dict[str, Any], qui: str, attendu: int
) -> None:
    assert identites[qui].get(f"/items/{item_velo['id']}").status_code == attendu


# --- POST /items : authentifié, le propriétaire vient du jeton ---------------


@pytest.mark.parametrize(("qui", "attendu"), cas(401, 201, 201))
def test_creer_un_item_exige_un_jeton_et_le_proprietaire_est_l_appelant(
    identites: dict[str, TestClient],
    utilisateurs: dict[str, User],
    qui: str,
    attendu: int,
) -> None:
    response = identites[qui].post("/items", json=ITEM_VALIDE)

    assert response.status_code == attendu
    if attendu == 201:
        assert response.json()["owner"]["id"] == utilisateurs[qui].id


# --- PUT, PATCH, DELETE /items/{id} : authentifié ET propriétaire -----------


@pytest.mark.parametrize(("qui", "attendu"), cas(401, 200, 403))
def test_remplacer_un_item_est_reserve_a_son_proprietaire(
    identites: dict[str, TestClient], item_velo: dict[str, Any], qui: str, attendu: int
) -> None:
    response = identites[qui].put(f"/items/{item_velo['id']}", json=REMPLACEMENT)

    assert response.status_code == attendu


@pytest.mark.parametrize(("qui", "attendu"), cas(401, 200, 403))
def test_modifier_un_item_est_reserve_a_son_proprietaire(
    identites: dict[str, TestClient], item_velo: dict[str, Any], qui: str, attendu: int
) -> None:
    response = identites[qui].patch(f"/items/{item_velo['id']}", json={"titre": "Vélo pliant"})

    assert response.status_code == attendu


@pytest.mark.parametrize(("qui", "attendu"), cas(401, 204, 403))
def test_supprimer_un_item_est_reserve_a_son_proprietaire(
    identites: dict[str, TestClient], item_velo: dict[str, Any], qui: str, attendu: int
) -> None:
    response = identites[qui].delete(f"/items/{item_velo['id']}")

    assert response.status_code == attendu


@pytest.mark.parametrize("qui", ["anonyme", "bob"])
@pytest.mark.parametrize(
    ("methode", "corps"),
    [("put", REMPLACEMENT), ("patch", {"titre": "Piraté"}), ("delete", None)],
)
def test_un_refus_ne_modifie_rien(
    identites: dict[str, TestClient],
    item_velo: dict[str, Any],
    qui: str,
    methode: str,
    corps: dict[str, Any] | None,
) -> None:
    options = {} if corps is None else {"json": corps}

    response = getattr(identites[qui], methode)(f"/items/{item_velo['id']}", **options)

    assert response.status_code in (401, 403)
    # L'item existe toujours, strictement inchangé.
    relu = identites["anonyme"].get(f"/items/{item_velo['id']}")
    assert relu.status_code == 200
    assert relu.json() == {**item_velo, "nb_avis": 0, "note_moyenne": None}


# --- /reservations : authentifié, l'emprunteur vient du jeton ----------------


@pytest.mark.parametrize(("qui", "attendu"), cas(401, 201, 201))
def test_reserver_exige_un_jeton_et_l_emprunteur_est_l_appelant(
    identites: dict[str, TestClient],
    utilisateurs: dict[str, User],
    item_velo: dict[str, Any],
    qui: str,
    attendu: int,
) -> None:
    # Réserver son propre item est accepté : règle volontairement non imposée.
    response = identites[qui].post("/reservations", json={"item_id": item_velo["id"], **DATES})

    assert response.status_code == attendu
    if attendu == 201:
        assert response.json()["borrower_id"] == utilisateurs[qui].id


@pytest.mark.parametrize(("qui", "attendu"), cas(401, 200, 200))
def test_lister_les_reservations_exige_un_jeton(
    identites: dict[str, TestClient],
    reservation_active: dict[str, Any],
    qui: str,
    attendu: int,
) -> None:
    assert identites[qui].get("/reservations").status_code == attendu


@pytest.mark.parametrize(("qui", "attendu"), cas(401, 200, 200))
def test_lire_une_reservation_exige_un_jeton(
    identites: dict[str, TestClient],
    reservation_active: dict[str, Any],
    qui: str,
    attendu: int,
) -> None:
    response = identites[qui].get(f"/reservations/{reservation_active['id']}")

    assert response.status_code == attendu


@pytest.mark.parametrize(
    ("qui", "attendu"),
    [
        pytest.param("anonyme", 401, id="anonyme"),
        pytest.param("bob", 200, id="emprunteur"),
        pytest.param("alice", 200, id="proprietaire_de_l_item"),
        pytest.param("carol", 403, id="tiers"),
    ],
)
def test_annuler_une_reservation_est_reserve_a_l_emprunteur_et_au_proprietaire(
    identites: dict[str, TestClient],
    reservation_active: dict[str, Any],
    qui: str,
    attendu: int,
) -> None:
    response = identites[qui].patch(f"/reservations/{reservation_active['id']}", json=ANNULATION)

    assert response.status_code == attendu


@pytest.mark.parametrize("qui", ["anonyme", "carol"])
def test_un_refus_d_annulation_laisse_la_reservation_active(
    identites: dict[str, TestClient], reservation_active: dict[str, Any], qui: str
) -> None:
    response = identites[qui].patch(f"/reservations/{reservation_active['id']}", json=ANNULATION)

    assert response.status_code in (401, 403)
    relue = identites["bob"].get(f"/reservations/{reservation_active['id']}")
    assert relue.json()["statut"] == "active"


# --- GET /auth/me : authentifié, renvoie l'appelant --------------------------


@pytest.mark.parametrize(
    ("qui", "attendu"),
    [
        pytest.param("anonyme", 401, id="anonyme"),
        pytest.param("alice", 200, id="alice"),
        pytest.param("bob", 200, id="autre_utilisateur"),
    ],
)
def test_me_renvoie_le_profil_de_l_appelant(
    identites: dict[str, TestClient], utilisateurs: dict[str, User], qui: str, attendu: int
) -> None:
    response = identites[qui].get("/auth/me")

    assert response.status_code == attendu
    if attendu == 200:
        utilisateur = utilisateurs[qui]
        assert response.json() == {
            "id": utilisateur.id,
            "email": utilisateur.email,
            "display_name": utilisateur.display_name,
        }  # pas de password_hash


@pytest.mark.parametrize(
    ("methode", "chemin", "corps"),
    [
        ("post", "/items", ITEM_VALIDE),
        ("put", "/items/{item}", REMPLACEMENT),
        ("patch", "/items/{item}", {"titre": "Vélo pliant"}),
        ("delete", "/items/{item}", None),
        ("get", "/reservations", None),
        ("get", "/reservations/mes-prets", None),
        ("post", "/reservations", {"item_id": 1, **DATES}),
        ("get", "/reservations/{reservation}", None),
        ("patch", "/reservations/{reservation}", ANNULATION),
        ("post", "/reservations/{reservation}/cloture", None),
        ("post", "/reservations/{reservation}/avis", {"note": 4}),
        ("get", "/auth/me", None),
    ],
)
def test_toute_route_protegee_renvoie_le_meme_401_a_un_anonyme(
    identites: dict[str, TestClient],
    item_velo: dict[str, Any],
    reservation_active: dict[str, Any],
    methode: str,
    chemin: str,
    corps: dict[str, Any] | None,
) -> None:
    url = chemin.format(item=item_velo["id"], reservation=reservation_active["id"])
    options = {} if corps is None else {"json": corps}

    response = getattr(identites["anonyme"], methode)(url, **options)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Identifiants invalides"}


# --- L'identité vient du jeton, jamais du corps ------------------------------


def test_owner_id_dans_le_corps_est_refuse_et_aucun_item_n_est_cree(
    client: TestClient, client_alice: TestClient, bob: User, db: Session
) -> None:
    response = client_alice.post("/items", json={**ITEM_VALIDE, "owner_id": bob.id})

    assert response.status_code == 422
    assert "owner_id" in champs_en_erreur(response)
    assert client.get("/items").json() == []
    assert db.scalar(select(func.count(Item.id))) == 0


def test_borrower_id_dans_le_corps_est_refuse_et_aucune_reservation_n_est_creee(
    client_bob: TestClient, item_velo: dict[str, Any], alice: User, db: Session
) -> None:
    corps = {"item_id": item_velo["id"], **DATES, "borrower_id": alice.id}

    response = client_bob.post("/reservations", json=corps)

    assert response.status_code == 422
    assert "borrower_id" in champs_en_erreur(response)
    assert client_bob.get("/reservations").json() == []
    assert db.scalar(select(func.count(Reservation.id))) == 0


# --- Le service, sans HTTP ----------------------------------------------------


@pytest.fixture
def item_de_alice(db: Session, alice: User) -> Item:
    item = Item(owner_id=alice.id, titre="Vélo de ville", tarif_jour=Decimal("8.50"))
    db.add(item)
    db.flush()
    return item


@pytest.fixture
def item_service(db: Session) -> ItemService:
    return ItemService(ItemRepository(db))


def test_supprimer_l_item_d_un_autre_leve_acces_refuse(
    item_service: ItemService, item_de_alice: Item, bob: User, db: Session
) -> None:
    with pytest.raises(AccesRefuse, match="propriétaire"):
        item_service.delete(item_de_alice.id, current_user_id=bob.id)

    assert db.get(Item, item_de_alice.id) is not None  # l'item existe toujours


def test_supprimer_son_propre_item_reussit(
    item_service: ItemService, item_de_alice: Item, alice: User, db: Session
) -> None:
    item_service.delete(item_de_alice.id, current_user_id=alice.id)

    assert db.get(Item, item_de_alice.id) is None
