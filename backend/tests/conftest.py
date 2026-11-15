from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import Base, User

# Mots de passe de TEST uniquement : ils n'ont rien à voir avec ceux d'un vrai compte.
MOTS_DE_PASSE = {
    "alice": "mot-de-passe-de-test-alice",
    "bob": "mot-de-passe-de-test-bob",
    "carol": "mot-de-passe-de-test-carol",
}


def _verifier_base_de_test(test_url: str | None, dev_url: str) -> str:
    """Garde-fou : le moteur de test fait drop_all(), il ne doit jamais viser la base de dev."""
    if not test_url:
        pytest.exit("TEST_DATABASE_URL est absente : les tests refusent de démarrer.", returncode=2)
    test, dev = make_url(test_url), make_url(dev_url)
    if test.database == dev.database:
        pytest.exit("TEST_DATABASE_URL vise la base de développement : refus.", returncode=2)
    if not (test.database or "").endswith("_test"):
        pytest.exit("Le nom de la base de test doit finir par « _test » : refus.", returncode=2)
    return test_url


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    url = _verifier_base_de_test(settings.test_database_url, settings.database_url)
    engine = create_engine(url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """Une session par test, dans une transaction annulée à la fin."""
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection, autoflush=False, autocommit=False)()

    yield session

    session.close()
    transaction.rollback()  # tout ce que le test a écrit disparaît
    connection.close()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    """Client ANONYME, branché sur la session de test (jamais de commit)."""
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# --- Utilisateurs -----------------------------------------------------------


@pytest.fixture(scope="session")
def condensats() -> dict[str, str]:
    # hash_password coûte ~130 ms : on hache une fois par session, pas une fois par test.
    return {nom: hash_password(mdp) for nom, mdp in MOTS_DE_PASSE.items()}


def _creer_utilisateur(db: Session, nom: str, condensats: dict[str, str]) -> User:
    user = User(
        email=f"{nom}@esiee.fr",
        display_name=nom.capitalize(),
        password_hash=condensats[nom],
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def alice(db: Session, condensats: dict[str, str]) -> User:
    return _creer_utilisateur(db, "alice", condensats)


@pytest.fixture
def bob(db: Session, condensats: dict[str, str]) -> User:
    return _creer_utilisateur(db, "bob", condensats)


@pytest.fixture
def carol(db: Session, condensats: dict[str, str]) -> User:
    return _creer_utilisateur(db, "carol", condensats)


def _bearer(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


# Chaque identité a sa PROPRE instance de TestClient : si elles partageaient `client`, un test
# demandant client et client_alice n'aurait plus de client anonyme. Elles dépendent de `client`
# uniquement pour qu'il installe l'override de get_db.


@pytest.fixture
def client_alice(client: TestClient, alice: User) -> TestClient:
    return TestClient(app, headers=_bearer(alice))


@pytest.fixture
def client_bob(client: TestClient, bob: User) -> TestClient:
    return TestClient(app, headers=_bearer(bob))


@pytest.fixture
def client_carol(client: TestClient, carol: User) -> TestClient:
    return TestClient(app, headers=_bearer(carol))


# --- Données ----------------------------------------------------------------


@pytest.fixture
def item_velo(client_alice: TestClient) -> dict[str, Any]:
    """Un item d'Alice, renvoyé tel que l'API l'expose."""
    response = client_alice.post(
        "/items",
        json={"titre": "Vélo de ville", "description": "Trois vitesses", "tarif_jour": 8.5},
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def item_tente(client_alice: TestClient) -> dict[str, Any]:
    """Un second item d'Alice."""
    response = client_alice.post(
        "/items",
        json={"titre": "Tente deux places", "description": "Légère", "tarif_jour": 12.0},
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def reservation_active(client_bob: TestClient, item_velo: dict[str, Any]) -> dict[str, Any]:
    """Une réservation active de Bob sur `item_velo` (qui appartient à Alice)."""
    response = client_bob.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": "2026-09-01",
            "date_fin": "2026-09-05",
        },
    )
    assert response.status_code == 201
    return response.json()
