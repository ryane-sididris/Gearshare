from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ReservationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: int = Field(ge=1)
    # Pas de borrower_id : l'emprunteur vient du jeton, jamais du corps de la requête.
    date_debut: date
    date_fin: date

    @model_validator(mode="after")
    def check_dates(self):
        if self.date_fin <= self.date_debut:
            raise ValueError("date_fin doit être postérieure à date_debut")
        return self


class ReservationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Le seul changement autorisé par l'API est l'annulation.
    statut: Literal["annulee"]


class ReservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    borrower_id: int
    date_debut: date
    date_fin: date
    statut: Literal["active", "annulee", "terminee"]
    a_un_avis: bool


class PretRead(BaseModel):
    """Une ligne de « Mes prêts » : ni identité de l'autre personne, ni contenu de l'avis."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    item_titre: str
    date_debut: date
    date_fin: date
    statut: Literal["active", "annulee", "terminee"]
    a_un_avis: bool


class MesPretsRead(BaseModel):
    emprunts: list[PretRead]
    prets: list[PretRead]
