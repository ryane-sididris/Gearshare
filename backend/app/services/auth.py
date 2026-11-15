from app.core.exceptions import EmailDejaUtilise
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository


class AuthService:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    def register(self, *, email: str, password: str, display_name: str) -> User:
        # Email en minuscules : la contrainte UNIQUE de PostgreSQL est sensible à la casse,
        # sans cela « Alice@x.fr » et « alice@x.fr » seraient deux comptes.
        email = email.lower()
        # Limite connue, non corrigée : deux inscriptions simultanées du même email peuvent
        # passer cette vérification toutes les deux ; la contrainte UNIQUE rejette alors la
        # seconde au flush, ce qui donne un 500 et non un 409.
        if self.users.get_by_email(email) is not None:
            raise EmailDejaUtilise("Un compte existe déjà avec cet email")
        return self.users.add(
            User(
                email=email,
                display_name=display_name,
                password_hash=hash_password(password),
            )
        )

    def authenticate(self, *, email: str, password: str) -> User | None:
        """Renvoie l'utilisateur, ou None : un seul chemin pour « email inconnu » et
        « mauvais mot de passe », afin que le client ne puisse pas les distinguer."""
        user = self.users.get_by_email(email.lower())
        if user is None or not verify_password(password, user.password_hash):
            return None
        return user
