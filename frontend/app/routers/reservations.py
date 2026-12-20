from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.pages import render_item_detail
from app.templating import templates

router = APIRouter()

MESSAGE_NON_ANNULABLE = (
    "Cette réservation n'est plus active : elle ne peut pas être annulée."
)
MESSAGE_NON_CLOTURABLE = (
    "Cette réservation n'est plus active : elle ne peut pas être clôturée."
)


@router.get("/mes-prets", response_class=HTMLResponse)
def mes_prets_page(request: Request, token: Token) -> HTMLResponse:
    # Aucun paramètre : l'utilisateur est celui du jeton. Sans jeton ou avec un jeton refusé,
    # le 401 du backend passe par le gestionnaire global (connexion, puis retour ici).
    listes = api_client.mes_prets(token)
    return templates.TemplateResponse(request, "reservations/mes_prets.html", listes)


@router.post("/items/{item_id}/reservations")
def reserver(
    request: Request,
    item_id: int,
    token: Token,
    date_debut: Annotated[date, Form()],
    date_fin: Annotated[date, Form()],
) -> Response:
    # Aucune vérification des dates ici : c'est le travail du backend.
    try:
        api_client.create_reservation(token, item_id, date_debut, date_fin)
    except ApiError as exc:
        # 422 : saisie invalide ; 409 : créneau déjà pris ou item indisponible.
        # 401 (pas ou plus de jeton) : le gestionnaire global renvoie vers la connexion.
        if exc.status_code not in (409, 422):
            raise  # 401, 404, 503... : le gestionnaire global s'en charge
        return render_item_detail(
            request,
            item_id,
            token=token,
            erreurs=exc.messages(),
            saisie={"date_debut": date_debut, "date_fin": date_fin},
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}?ok=reservation", status_code=303)


# Un formulaire HTML ne sait pas envoyer de PATCH : le frontend reçoit un POST
# sur la ressource et appelle l'action d'annulation du backend.
@router.post("/reservations/{reservation_id}")
def annuler(
    request: Request,
    reservation_id: int,
    item_id: Annotated[int, Form()],
    token: Token,
) -> Response:
    try:
        api_client.annuler_reservation(token, reservation_id)
    except ApiError as exc:
        # 403 (ni l'emprunteur ni le propriétaire) : page d'erreur lisible, gestionnaire global.
        if exc.status_code != 409:
            raise
        return render_item_detail(
            request, item_id, token=token, erreurs=[MESSAGE_NON_ANNULABLE], status_code=409
        )
    return RedirectResponse(f"/items/{item_id}?ok=annulation", status_code=303)


@router.post("/reservations/{reservation_id}/cloture")
def cloturer(
    request: Request,
    reservation_id: int,
    item_id: Annotated[int, Form()],
    token: Token,
) -> Response:
    try:
        api_client.cloturer_reservation(token, reservation_id)
    except ApiError as exc:
        # 403 (pas le propriétaire) : page d'erreur lisible, gestionnaire global.
        if exc.status_code != 409:
            raise
        return render_item_detail(
            request, item_id, token=token, erreurs=[MESSAGE_NON_CLOTURABLE], status_code=409
        )
    return RedirectResponse(f"/items/{item_id}?ok=cloture", status_code=303)


@router.post("/reservations/{reservation_id}/avis")
def laisser_un_avis(
    request: Request,
    reservation_id: int,
    item_id: Annotated[int, Form()],
    token: Token,
    note: Annotated[int | None, Form()] = None,
    commentaire: Annotated[str, Form()] = "",
) -> Response:
    # Un navigateur envoie « \r\n » là où maxlength ne compte qu'un caractère.
    commentaire = commentaire.replace("\r\n", "\n")
    try:
        api_client.creer_avis(token, reservation_id, note, commentaire)
    except ApiError as exc:
        # 422 : saisie invalide ; 409 : prêt non terminé ou déjà noté.
        if exc.status_code not in (409, 422):
            raise
        return render_item_detail(
            request,
            item_id,
            token=token,
            erreurs=exc.messages(),
            saisie_avis={
                "reservation_id": reservation_id,
                "note": note,
                "commentaire": commentaire,
            },
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}?ok=avis", status_code=303)
