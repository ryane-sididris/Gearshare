from fastapi import Request
from fastapi.responses import HTMLResponse

from app.api_client import api_client
from app.templating import templates

# Messages de confirmation : l'URL ne transporte qu'un CODE (?ok=reservation),
# le texte affiché est fixé ici, côté serveur. Un code inconnu n'affiche rien.
MESSAGES_OK = {
    "reservation": "Votre réservation est enregistrée.",
    "annulation": "La réservation a été annulée.",
    "cloture": "Le prêt est clôturé.",
    "avis": "Votre avis est enregistré.",
}


def render_item_detail(
    request: Request,
    item_id: int,
    *,
    token: str | None = None,
    erreurs: list[str] | None = None,
    saisie: dict | None = None,
    saisie_avis: dict | None = None,
    ok: str | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    """Rend la page de détail d'un item, avec ses réservations.

    Partagée par GET /items/{id} et par les routes de réservation qui
    réaffichent la page en cas d'erreur (422, 409).
    """
    item = api_client.get_item(item_id)
    # La page est publique. Sans cookie, on n'appelle pas GET /reservations (réservé aux
    # utilisateurs connectés) : un visiteur voit l'item et un lien vers la connexion.
    connecte = token is not None
    reservations = api_client.list_reservations(token, item_id) if connecte else []
    # Sert à ne proposer une action qu'à la bonne personne ; le backend reste seul juge.
    moi = api_client.get_me(token) if connecte else None
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        {
            "item": item,
            "connecte": connecte,
            "moi": moi,
            "reservations": reservations,
            "erreurs": erreurs,
            "saisie": saisie,
            "saisie_avis": saisie_avis,
            "message_ok": MESSAGES_OK.get(ok) if ok else None,
        },
        status_code=status_code,
    )
