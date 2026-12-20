from app.models.avis import Avis
from app.models.base import Base
from app.models.item import Item
from app.models.reservation import Reservation
from app.models.user import User

# Importer tous les modèles ici garantit qu'ils sont enregistrés dans Base.metadata :
# sans cela, Alembic ne les verrait pas (et autogenerate proposerait de supprimer les tables).
__all__ = ["Avis", "Base", "Item", "Reservation", "User"]
