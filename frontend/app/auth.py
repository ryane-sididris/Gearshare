import os
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, Request
from fastapi.responses import Response

COOKIE_JETON = "access_token"
# Non secrète. Par défaut « true » : un oubli de configuration doit produire un cookie trop
# protégé, pas l'inverse. Elle vaut « false » en local (HTTP), via l'environnement du service.
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() == "true"


def get_token(request: Request) -> str | None:
    """Le jeton est une chaîne opaque : le frontend ne le vérifie jamais, le backend seul juge."""
    return request.cookies.get(COOKIE_JETON) or None


Token = Annotated[str | None, Depends(get_token)]


def poser_cookie(response: Response, jeton: str, expires_in: int) -> None:
    response.set_cookie(
        COOKIE_JETON,
        jeton,
        max_age=expires_in,  # le cookie expire en même temps que le jeton
        httponly=True,  # illisible par un script
        secure=COOKIE_SECURE,
        samesite="lax",  # pas d'envoi sur un POST venu d'un autre site (CSRF)
    )


def supprimer_cookie(response: Response) -> None:
    # Mêmes attributs qu'à la pose, pour que le navigateur reconnaisse le même cookie.
    response.delete_cookie(COOKIE_JETON, secure=COOKIE_SECURE, httponly=True, samesite="lax")


def chemin_local(cible: str | None, defaut: str = "/items") -> str:
    """N'autorise qu'un chemin de ce site (anti redirection ouverte).

    Refuse ce qui ne commence pas par « / », « // » (adresse d'un autre site), tout antislash
    (les navigateurs le traitent comme « / ») et tout caractère de contrôle (ils ignorent
    tabulations et retours à la ligne dans une URL : « /\\t/site.fr » deviendrait « //site.fr »).
    """
    if not cible or not cible.startswith("/") or cible.startswith("//"):
        return defaut
    if "\\" in cible or any(ord(c) < 32 or ord(c) == 127 for c in cible):
        return defaut
    parties = urlsplit(cible)
    if parties.scheme or parties.netloc:
        return defaut
    return cible
