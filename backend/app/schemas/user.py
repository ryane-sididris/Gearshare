from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OwnerRead(BaseModel):
    """Vue publique minimale d'un utilisateur, à embarquer dans une autre ressource.

    Volontairement limitée à id et display_name : jamais d'email ni de password_hash.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=2, max_length=80)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    display_name: str
    # Pas de password_hash : il ne sort jamais de l'API.


class TokenRead(BaseModel):
    access_token: str
    token_type: str
    expires_in: int  # durée de validité du jeton, en secondes
