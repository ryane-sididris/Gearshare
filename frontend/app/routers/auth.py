from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import chemin_local, poser_cookie, supprimer_cookie
from app.templating import templates

router = APIRouter()

# Le texte affiché est fixé ici : l'URL ne transporte qu'un code (?inscription=ok).
MESSAGE_INSCRIPTION_OK = "Votre compte est créé. Vous pouvez vous connecter."


@router.get("/connexion", response_class=HTMLResponse)
def connexion_page(
    request: Request, suivant: str | None = None, inscription: str | None = None
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "auth/connexion.html",
        {
            "suivant": suivant,
            "message_ok": MESSAGE_INSCRIPTION_OK if inscription == "ok" else None,
        },
    )


@router.post("/connexion")
def connexion(
    request: Request,
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    suivant: Annotated[str | None, Form()] = None,
) -> Response:
    try:
        jeton = api_client.login(email, password)
    except ApiError as exc:
        # La route attrape elle-même le 401 : laissé au gestionnaire global, il redirigerait
        # vers /connexion, qui n'afficherait jamais l'erreur (boucle).
        if exc.status_code not in (401, 422):
            raise
        return templates.TemplateResponse(
            request,
            "auth/connexion.html",
            {
                "erreurs": exc.messages(),  # « Email ou mot de passe incorrect », tel que le backend
                "saisie": {"email": email},  # jamais le mot de passe
                "suivant": suivant,
            },
            status_code=exc.status_code,
        )
    response = RedirectResponse(chemin_local(suivant), status_code=303)
    poser_cookie(response, jeton["access_token"], jeton["expires_in"])
    return response


@router.get("/inscription", response_class=HTMLResponse)
def inscription_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "auth/inscription.html", {})


@router.post("/inscription")
def inscription(
    request: Request,
    email: Annotated[str, Form()],
    display_name: Annotated[str, Form()],
    password: Annotated[str, Form()],
) -> Response:
    try:
        api_client.register(email, password, display_name)
    except ApiError as exc:
        # 409 : email déjà utilisé ; 422 : saisie invalide.
        if exc.status_code not in (409, 422):
            raise
        return templates.TemplateResponse(
            request,
            "auth/inscription.html",
            {
                "erreurs": exc.messages(),
                "saisie": {"email": email, "display_name": display_name},  # jamais le mot de passe
            },
            status_code=exc.status_code,
        )
    return RedirectResponse("/connexion?inscription=ok", status_code=303)


# Un POST (bouton de formulaire), jamais un lien : une déconnexion déclenchée par un GET
# pourrait l'être par n'importe quelle page tierce.
@router.post("/deconnexion")
def deconnexion() -> Response:
    response = RedirectResponse("/items", status_code=303)
    supprimer_cookie(response)
    return response
