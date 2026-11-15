import hashlib

import pytest

from app.core import security
from app.core.security import ALGORITHM, ITERATIONS, hash_password, verify_password

MOT_DE_PASSE = "correct horse battery staple"


@pytest.fixture(scope="module")
def condensat() -> str:
    # Un seul hachage au coût réel pour tout le module : ~0,1 s chacun.
    return hash_password(MOT_DE_PASSE)


def test_deux_hachages_du_meme_mot_de_passe_sont_differents(condensat: str) -> None:
    assert hash_password(MOT_DE_PASSE) != condensat


def test_format_auto_descriptif(condensat: str) -> None:
    algorithme, cout, sel, resultat = condensat.split("$")

    assert algorithme == ALGORITHM
    assert cout == str(ITERATIONS) == "600000"
    assert len(bytes.fromhex(sel)) == 16
    assert len(bytes.fromhex(resultat)) == 32  # SHA-256


def test_bon_mot_de_passe_accepte(condensat: str) -> None:
    assert verify_password(MOT_DE_PASSE, condensat) is True


def test_mauvais_mot_de_passe_refuse(condensat: str) -> None:
    assert verify_password("autre chose", condensat) is False
    assert verify_password(MOT_DE_PASSE + " ", condensat) is False


@pytest.mark.parametrize("secret", ["", "é à ü ñ", "🔑 mot de passe"])
def test_mots_de_passe_non_ascii_ou_vide(secret: str) -> None:
    stocke = _condensat_rapide(secret, iterations=1_000)

    assert verify_password(secret, stocke) is True
    assert verify_password(secret + "x", stocke) is False


@pytest.mark.parametrize(
    "malforme",
    [
        "x",  # l'utilisateur de démonstration de la séance 4
        "",
        "a$b$c",  # pas assez de parties
        "pbkdf2_sha256$1000$00$00$00",  # trop de parties
        "pbkdf2_sha256$abc$00$00",  # coût non numérique
        "pbkdf2_sha256$1000$zz$00",  # sel hexadécimal invalide
        "pbkdf2_sha256$1000$00$zz",  # condensat hexadécimal invalide
        "pbkdf2_sha256$0$00$00",  # coût nul : pbkdf2_hmac lèverait une erreur
        "pbkdf2_sha256$-5$00$00",  # coût négatif
        "md5$1000$00$00",  # algorithme inconnu
    ],
)
def test_condensat_malforme_refuse_sans_erreur(malforme: str) -> None:
    assert verify_password(MOT_DE_PASSE, malforme) is False


def test_mot_de_passe_non_encodable_refuse_sans_erreur(condensat: str) -> None:
    # Un surrogate isolé ne s'encode pas en UTF-8 : refus, pas de 500.
    assert verify_password("\ud800", condensat) is False


def test_condensat_avec_un_autre_cout_reste_verifiable() -> None:
    # Fabriqué à la main avec 1 000 itérations : verify_password relit le coût dans la
    # chaîne, pas dans la constante ITERATIONS.
    stocke = _condensat_rapide(MOT_DE_PASSE, iterations=1_000)

    assert stocke.split("$")[1] == "1000"
    assert verify_password(MOT_DE_PASSE, stocke) is True
    assert verify_password("autre chose", stocke) is False


def test_la_comparaison_finale_est_en_temps_constant(
    condensat: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    appels: list[tuple[bytes, bytes]] = []
    original = security.hmac.compare_digest

    def espion(a: bytes, b: bytes) -> bool:
        appels.append((a, b))
        return original(a, b)

    monkeypatch.setattr(security.hmac, "compare_digest", espion)

    assert verify_password(MOT_DE_PASSE, condensat) is True
    assert len(appels) == 1


def _condensat_rapide(password: str, *, iterations: int) -> str:
    """Condensat au même format, avec un coût réduit pour garder les tests rapides."""
    sel = bytes(range(16))
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), sel, iterations)
    return f"{ALGORITHM}${iterations}${sel.hex()}${dk.hex()}"
