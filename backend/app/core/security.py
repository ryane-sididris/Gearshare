import hashlib
import hmac
import secrets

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
