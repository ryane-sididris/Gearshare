from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    """Accès aux données des utilisateurs. Aucun commit : la transaction est gérée par get_db."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return self.db.scalars(stmt).one_or_none()

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()  # envoie l'INSERT : l'id est attribué, rien n'est validé
        self.db.refresh(user)
        return user
