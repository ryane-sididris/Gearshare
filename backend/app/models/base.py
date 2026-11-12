from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    # Pas de naming_convention : les contraintes CHECK gardent exactement les noms du schéma
    # de la séance 3 (items_tarif_jour_positif, etc.).
    pass
