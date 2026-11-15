from urllib.parse import urlencode

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from app.api_client import ApiError
from app.auth import chemin_local, supprimer_cookie
from app.routers import auth, items, reservations
from app.templating import BASE_DIR, templates

app = FastAPI(title="GearShare — frontend")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)


@app.get("/", include_in_schema=False)
def accueil() -> RedirectResponse:
    return RedirectResponse("/items", status_code=307)


@app.exception_handler(ApiError)
def api_error_page(request: Request, exc: ApiError) -> Response:
    if exc.status_code == 401:
        # Le backend seul juge du jeton : pas de cookie, cookie trafiqué, jeton expiré, compte
        # supprimé donnent tous un 401. On nettoie le cookie et on renvoie vers la connexion.
        cible = "/connexion"
        if request.method == "GET":
            # Le chemin passe par chemin_local comme tout `suivant`, quelle que soit son origine.
            cible += "?" + urlencode({"suivant": chemin_local(request.url.path)})
        response = RedirectResponse(cible, status_code=303)
        supprimer_cookie(response)
        return response
    messages = {
        403: "Vous n'avez pas le droit de faire cette action.",
        404: "Cette page n'existe pas ou plus.",
        503: "Le service est momentanément indisponible. Réessayez dans un instant.",
    }
    message = messages.get(exc.status_code, "Une erreur est survenue.")
    return templates.TemplateResponse(
        request, "erreur.html", {"message": message}, status_code=exc.status_code
    )
