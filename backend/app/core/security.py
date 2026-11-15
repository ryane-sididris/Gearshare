import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt  # PyJWT

from app.core.config import settings

JWT_ALGORITHM = "HS256"

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 600_000
SALT_BYTES = 16


def hash_password(password: str) -> str:
    """Condensat auto-descriptif : algorithme$coût$sel$condensat (sel et condensat en hex)."""
    salt = secrets.token_bytes(SALT_BYTES)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"{ALGORITHM}${ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(plain: str, stored: str) -> bool:
    """Vérifie un mot de passe. Un condensat malformé renvoie False, jamais d'exception."""
    try:
        algorithm, iterations_str, salt_hex, hash_hex = stored.split("$")
        iterations = int(iterations_str)
        salt, expected = bytes.fromhex(salt_hex), bytes.fromhex(hash_hex)
        if algorithm != ALGORITHM or iterations <= 0:
            return False
        # Le coût est relu dans la chaîne stockée, pas dans la constante ITERATIONS :
        # les comptes créés avec un ancien coût restent vérifiables.
        dk = hashlib.pbkdf2_hmac("sha256", plain.encode(), salt, iterations)
    except ValueError:  # mauvais nombre de parties, entier ou hex invalide, encodage impossible
        return False
    # Comparaison en temps constant (pas de ==) : évite l'attaque temporelle.
    return hmac.compare_digest(dk, expected)


def create_access_token(user_id: int) -> str:
    """JWT signé HS256. `sub` est une chaîne (exigé par la spécification)."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> int:
    """Renvoie l'identifiant de l'utilisateur, ou lève une erreur de PyJWT / ValueError.

    - `algorithms` est une liste explicite : on ne fait jamais confiance au champ `alg` du jeton
      (refus de `alg: none` et des confusions d'algorithme) ;
    - `exp` est vérifiée par jwt.decode, et exigée : un jeton sans expiration est refusé.
    """
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[JWT_ALGORITHM],
        options={"require": ["exp", "iat", "sub"]},
    )
    return int(payload["sub"])
