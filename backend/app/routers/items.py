from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.api.deps import CurrentUser, DbSession
from app.models.item import Item
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.item import ItemCreate, ItemDetailRead, ItemRead, ItemUpdate
from app.services.avis import AvisService
from app.services.item import ItemService

router = APIRouter(prefix="/items", tags=["items"])


def get_item_service(db: DbSession) -> ItemService:
    return ItemService(ItemRepository(db))


def get_avis_service(db: DbSession) -> AvisService:
    return AvisService(
        AvisRepository(db), ReservationRepository(db), ItemRepository(db)
    )


Service = Annotated[ItemService, Depends(get_item_service)]
ServiceAvis = Annotated[AvisService, Depends(get_avis_service)]
ItemId = Annotated[int, Path(ge=1)]


@router.get("", response_model=list[ItemRead])
def list_items(
    service: Service,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    q: str | None = None,
    disponible: bool | None = None,
) -> list[Item]:
    return service.list(skip=skip, limit=limit, q=q, disponible=disponible)


@router.post("", response_model=ItemRead, status_code=status.HTTP_201_CREATED)
def create_item(
    payload: ItemCreate, service: Service, current_user: CurrentUser
) -> Item:
    return service.create(payload, owner_id=current_user.id)


@router.get("/{item_id}", response_model=ItemDetailRead)
def get_item(
    item_id: ItemId, service: Service, service_avis: ServiceAvis
) -> ItemDetailRead:
    item = service.get(item_id)  # 404 d'abord
    nb_avis, note_moyenne = service_avis.resume_annonce(item_id)
    return ItemDetailRead(
        **ItemRead.model_validate(item).model_dump(),
        nb_avis=nb_avis,
        note_moyenne=note_moyenne,
    )


@router.put("/{item_id}", response_model=ItemRead)
def replace_item(
    item_id: ItemId,
    payload: ItemCreate,
    service: Service,
    current_user: CurrentUser,
) -> Item:
    return service.replace(item_id, payload, current_user_id=current_user.id)


@router.patch("/{item_id}", response_model=ItemRead)
def update_item(
    item_id: ItemId,
    payload: ItemUpdate,
    service: Service,
    current_user: CurrentUser,
) -> Item:
    return service.update(item_id, payload, current_user_id=current_user.id)


@router.delete(
    "/{item_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response
)
def delete_item(
    item_id: ItemId,
    service: Service,
    current_user: CurrentUser,
) -> None:
    service.delete(item_id, current_user_id=current_user.id)
