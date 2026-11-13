from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.pages import render_item_detail

router = APIRouter()

MESSAGE_DEJA_ANNULEE = "Cette réservation est déjà annulée."


@router.post("/items/{item_id}/reservations")
def reserver(
    request: Request,
    item_id: int,
    date_debut: Annotated[date, Form()],
    date_fin: Annotated[date, Form()],
) -> Response:
    # Aucune vérification des dates ici : c'est le travail du backend.
    try:
        api_client.create_reservation(
            item_id,
            # TODO séance 5 : l'emprunteur sera l'utilisateur connecté, déduit du jeton
            # par le backend ; ce champ disparaîtra d'ici.
            borrower_id=1,
            date_debut=date_debut,
            date_fin=date_fin,
        )
    except ApiError as exc:
        # 422 : saisie invalide ; 409 : créneau déjà pris ou item indisponible.
        if exc.status_code not in (409, 422):
            raise  # 404, 503... : le gestionnaire global s'en charge
        return render_item_detail(
            request,
            item_id,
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
) -> Response:
    try:
        api_client.annuler_reservation(reservation_id)
    except ApiError as exc:
        if exc.status_code != 409:
            raise
        return render_item_detail(
            request, item_id, erreurs=[MESSAGE_DEJA_ANNULEE], status_code=409
        )
    return RedirectResponse(f"/items/{item_id}?ok=annulation", status_code=303)
