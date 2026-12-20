from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import OwnerRead


class ItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Pas d'owner_id : le propriétaire vient du jeton, jamais du corps de la requête.
    titre: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    disponible: bool = True


class ItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titre: str | None = Field(default=None, min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    disponible: bool | None = None

    @field_validator("titre", "tarif_jour", "disponible")
    @classmethod
    def refuser_null(cls, value):
        # Un champ absent reste non fourni (exclude_unset) ; un null explicite est refusé.
        # Seule `description` accepte null (pour effacer le texte).
        if value is None:
            raise ValueError("ne peut pas être null")
        return value


class ItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titre: str
    description: str | None
    tarif_jour: Decimal
    disponible: bool
    owner: OwnerRead


class ItemDetailRead(ItemRead):
    """Une annonce consultée seule : avec le résumé de ses avis."""

    nb_avis: int
    note_moyenne: float | None
