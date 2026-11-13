from pydantic import BaseModel, ConfigDict


class OwnerRead(BaseModel):
    """Vue publique minimale d'un utilisateur, à embarquer dans une autre ressource.

    Volontairement limitée à id et display_name : jamais d'email ni de password_hash.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str
