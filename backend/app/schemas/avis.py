from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator

LONGUEUR_MAX_COMMENTAIRE = 1000


class AvisCreate(BaseModel):
    # validate_default : une note absente passe aussi par le validateur, et reçoit son message.
    # Déclaré ici et non sur le champ, sinon FastAPI provoque un avertissement Pydantic.
    model_config = ConfigDict(extra="forbid", validate_default=True)

    note: int = None
    commentaire: str | None = None

    # mode="before" : avant toute conversion, pour refuser "4", 4.0 et true.
    @field_validator("note", mode="before")
    @classmethod
    def check_note(cls, valeur: Any) -> int:
        if type(valeur) is not int or not 1 <= valeur <= 5:
            raise ValueError("La note doit être un nombre entier de 1 à 5")
        return valeur

    @field_validator("commentaire", mode="before")
    @classmethod
    def check_type_commentaire(cls, valeur: Any) -> Any:
        if valeur is not None and not isinstance(valeur, str):
            raise ValueError("Le commentaire doit être un texte")
        return valeur

    @field_validator("commentaire")
    @classmethod
    def nettoyer_commentaire(cls, valeur: str | None) -> str | None:
        if valeur is None:
            return None
        valeur = valeur.strip()
        if len(valeur) > LONGUEUR_MAX_COMMENTAIRE:
            raise ValueError(
                f"Le commentaire ne doit pas dépasser {LONGUEUR_MAX_COMMENTAIRE} caractères"
            )
        return valeur or None


class AvisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reservation_id: int
    note: int
    commentaire: str | None
