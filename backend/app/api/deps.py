from collections.abc import Generator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models.user import User
from app.repositories.user import UserRepository


def get_db() -> Generator[Session, None, None]:
    """Une session par requête : chaque requête HTTP forme une transaction."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]


# auto_error=False : sans cela, l'absence de jeton donnerait un 401 « Not authenticated »
# différent des autres causes. Ici, un jeton absent arrive en None et suit le même chemin.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)


def _credentials_exception() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Identifiants invalides",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    """Utilisateur connecté, déduit du jeton.

    Quelle que soit la cause (jeton absent, malformé, expiré, utilisateur disparu), le client
    reçoit exactement le même 401 : un message détaillé aide surtout l'attaquant.
    """
    if token is None:
        raise _credentials_exception()
    try:
        user_id = decode_access_token(token)
    except (jwt.PyJWTError, KeyError, ValueError):
        raise _credentials_exception() from None
    # On relit l'utilisateur en base : le compte supprimé ne doit plus pouvoir agir.
    user = UserRepository(db).get(user_id)
    if user is None:
        raise _credentials_exception()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
