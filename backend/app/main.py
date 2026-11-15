from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.exceptions import AccesRefuse, ConflitMetier, DomainError, RessourceIntrouvable
from app.routers import auth, items, reservations

app = FastAPI(title="GearShare API", version="0.1.0")
app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)

# Seul endroit qui associe une exception métier à un code HTTP.
STATUS_PAR_EXCEPTION: dict[type[DomainError], int] = {
    RessourceIntrouvable: status.HTTP_404_NOT_FOUND,
    ConflitMetier: status.HTTP_409_CONFLICT,
    AccesRefuse: status.HTTP_403_FORBIDDEN,
}


@app.exception_handler(DomainError)
def handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
    # On remonte la hiérarchie de la classe : une sous-classe hérite du code de sa famille
    # (EmailDejaUtilise -> ConflitMetier -> 409). Hors de toute famille connue : 400.
    code = next(
        (STATUS_PAR_EXCEPTION[c] for c in type(exc).__mro__ if c in STATUS_PAR_EXCEPTION),
        status.HTTP_400_BAD_REQUEST,
    )
    return JSONResponse(status_code=code, content={"detail": exc.message})


@app.get("/health", tags=["monitoring"])
def health() -> dict[str, str]:
    return {"status": "ok"}
