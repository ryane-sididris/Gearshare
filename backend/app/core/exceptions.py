class DomainError(Exception):
    """Base des erreurs métier. Ne connaît rien de HTTP."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class RessourceIntrouvable(DomainError):
    """La ressource demandée n'existe pas."""


class ConflitMetier(DomainError):
    """L'opération viole une règle métier (état incompatible, doublon, chevauchement...)."""


class EmailDejaUtilise(ConflitMetier):
    """Un compte existe déjà avec cet email (famille « conflit » : 409)."""


class AccesRefuse(DomainError):
    """L'utilisateur n'a pas le droit d'effectuer cette opération."""
