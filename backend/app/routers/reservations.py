from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

from app.api.deps import CurrentUser, DbSession, get_current_user
from app.models.avis import Avis
from app.models.reservation import Reservation
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis import AvisCreate, AvisRead
from app.schemas.reservation import (
    MesPretsRead,
    ReservationCreate,
    ReservationRead,
    ReservationUpdate,
)
from app.services.avis import AvisService
from app.services.reservation import ReservationService

# Toutes les routes de réservation exigent un utilisateur connecté.
router = APIRouter(
    prefix="/reservations",
    tags=["reservations"],
    dependencies=[Depends(get_current_user)],
)


def get_reservation_service(db: DbSession) -> ReservationService:
    return ReservationService(ReservationRepository(db), ItemRepository(db))


def get_avis_service(db: DbSession) -> AvisService:
    return AvisService(
        AvisRepository(db), ReservationRepository(db), ItemRepository(db)
    )


Service = Annotated[ReservationService, Depends(get_reservation_service)]
ServiceAvis = Annotated[AvisService, Depends(get_avis_service)]
ReservationId = Annotated[int, Path(ge=1)]


@router.post("", response_model=ReservationRead, status_code=status.HTTP_201_CREATED)
def create_reservation(
    payload: ReservationCreate, service: Service, current_user: CurrentUser
) -> Reservation:
    return service.create(payload, borrower_id=current_user.id)


@router.get("", response_model=list[ReservationRead])
def list_reservations(
    service: Service,
    item_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[Reservation]:
    return service.list(skip=skip, limit=limit, item_id=item_id)


# Avant /{reservation_id}, sinon « mes-prets » serait lu comme un identifiant (422).
@router.get("/mes-prets", response_model=MesPretsRead)
def list_mes_prets(
    service: Service, current_user: CurrentUser
) -> dict[str, list[Reservation]]:
    return service.mes_prets(current_user_id=current_user.id)


@router.get("/{reservation_id}", response_model=ReservationRead)
def get_reservation(reservation_id: ReservationId, service: Service) -> Reservation:
    return service.get(reservation_id)


@router.patch("/{reservation_id}", response_model=ReservationRead)
def update_reservation(
    reservation_id: ReservationId,
    payload: ReservationUpdate,  # validé par le schéma : seule la valeur "annulee" passe
    service: Service,
    current_user: CurrentUser,
) -> Reservation:
    return service.cancel(reservation_id, current_user_id=current_user.id)


@router.post("/{reservation_id}/cloture", response_model=ReservationRead)
def close_reservation(
    reservation_id: ReservationId, service: Service, current_user: CurrentUser
) -> Reservation:
    return service.cloturer(reservation_id, current_user_id=current_user.id)


@router.post(
    "/{reservation_id}/avis",
    response_model=AvisRead,
    status_code=status.HTTP_201_CREATED,
)
def create_avis(
    reservation_id: ReservationId,
    payload: AvisCreate,
    service: ServiceAvis,
    current_user: CurrentUser,
) -> Avis:
    return service.creer(reservation_id, payload, current_user_id=current_user.id)
