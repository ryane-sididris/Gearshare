from app.core.exceptions import AccesRefuse, RessourceIntrouvable
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreate, ItemUpdate


class ItemService:
    def __init__(self, items: ItemRepository) -> None:
        self.items = items

    def get(self, item_id: int) -> Item:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return item

    def _get_owned(self, item_id: int, current_user_id: int) -> Item:
        """L'item, s'il existe (404) et appartient à l'utilisateur (403)."""
        item = self.get(item_id)
        if item.owner_id != current_user_id:
            raise AccesRefuse("Vous n'êtes pas le propriétaire de cet item")
        return item

    def list(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        disponible: bool | None = None,
    ) -> list[Item]:
        return self.items.list(skip=skip, limit=limit, q=q, disponible=disponible)

    def create(self, payload: ItemCreate, *, owner_id: int) -> Item:
        return self.items.add(Item(**payload.model_dump(), owner_id=owner_id))

    def replace(
        self, item_id: int, payload: ItemCreate, *, current_user_id: int
    ) -> Item:
        item = self._get_owned(item_id, current_user_id)
        for field, value in payload.model_dump().items():
            setattr(item, field, value)
        return self.items.add(item)

    def update(
        self, item_id: int, payload: ItemUpdate, *, current_user_id: int
    ) -> Item:
        item = self._get_owned(item_id, current_user_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(item, field, value)
        return self.items.add(item)

    def delete(self, item_id: int, *, current_user_id: int) -> None:
        self.items.delete(self._get_owned(item_id, current_user_id))
