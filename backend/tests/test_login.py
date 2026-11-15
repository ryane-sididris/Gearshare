import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import decode_access_token
from app.models import User
from tests.conftest import MOTS_DE_PASSE

MESSAGE_ECHEC = {"detail": "Email ou mot de passe incorrect"}


def test_login_valide_renvoie_un_jeton_qui_designe_l_utilisateur(
    client: TestClient, alice: User
) -> None:
    response = client.post(
        "/auth/login", data={"username": alice.email, "password": MOTS_DE_PASSE["alice"]}
    )

    assert response.status_code == 200
    corps = response.json()
    assert corps["token_type"] == "bearer"
    assert corps["expires_in"] == settings.jwt_expire_minutes * 60
    assert decode_access_token(corps["access_token"]) == alice.id


@pytest.mark.parametrize(
    ("email", "mot_de_passe"),
    [
        pytest.param("alice@esiee.fr", "mauvais-mot-de-passe-12", id="mauvais_mot_de_passe"),
        pytest.param("inconnu@esiee.fr", MOTS_DE_PASSE["alice"], id="email_inconnu"),
    ],
)
def test_login_refuse_renvoie_401_avec_le_meme_message(
    client: TestClient, alice: User, email: str, mot_de_passe: str
) -> None:
    response = client.post("/auth/login", data={"username": email, "password": mot_de_passe})

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == MESSAGE_ECHEC


def test_login_les_deux_echecs_sont_indiscernables(client: TestClient, alice: User) -> None:
    # Ni le code, ni l'en-tête, ni le corps ne doivent révéler si l'email existe :
    # sinon on offre un oracle pour énumérer les comptes.
    mauvais_mot_de_passe = client.post(
        "/auth/login", data={"username": "alice@esiee.fr", "password": "mauvais-mot-de-passe-12"}
    )
    email_inconnu = client.post(
        "/auth/login", data={"username": "inconnu@esiee.fr", "password": "mauvais-mot-de-passe-12"}
    )

    assert mauvais_mot_de_passe.status_code == email_inconnu.status_code == 401
    assert mauvais_mot_de_passe.content == email_inconnu.content  # octet pour octet
    assert (
        mauvais_mot_de_passe.headers["WWW-Authenticate"]
        == email_inconnu.headers["WWW-Authenticate"]
    )
