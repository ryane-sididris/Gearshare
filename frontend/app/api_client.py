import os
from datetime import date
from typing import Any

import httpx

MESSAGE_PAR_DEFAUT = "Une erreur est survenue."


class ApiError(Exception):
    """Erreur renvoyée par le backend, ou backend injoignable."""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail

    def messages(self) -> list[str]:
        """Transforme `detail` en liste de messages affichables.

        `detail` est une chaîne (HTTPException) ou, pour un 422 de FastAPI,
        une liste d'erreurs `{"loc": [...], "msg": "..."}`, une par champ invalide.
        """
        if isinstance(self.detail, str):
            return [self.detail]
        if isinstance(self.detail, list):
            messages = []
            for erreur in self.detail:
                if not isinstance(erreur, dict) or "msg" not in erreur:
                    continue
                loc = erreur.get("loc") or []
                # loc == ["body"] : erreur du modèle entier (pas d'un champ), rien à préfixer.
                champ = str(loc[-1]) if loc and loc[-1] != "body" else None
                msg = str(erreur["msg"]).removeprefix("Value error, ")
                messages.append(f"{champ} : {msg}" if champ else msg)
            if messages:
                return messages
        return [MESSAGE_PAR_DEFAUT]


class ApiClient:
    """Porte d'entrée unique du frontend vers l'API du backend."""

    def __init__(self, base_url: str, timeout: float = 10) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    def _send(self, method: str, url: str, **kwargs: Any) -> Any:
        try:
            response = self._http.request(method, url, **kwargs)
        except httpx.RequestError as exc:
            raise ApiError(503, "Le service est momentanément indisponible.") from exc
        if response.is_error:
            try:
                body = response.json()
            except ValueError:
                detail = response.text
            else:
                detail = body.get("detail") if isinstance(body, dict) else body
            raise ApiError(response.status_code, detail)
        return response.json() if response.content else None

    def list_items(self, limit: int = 20) -> list[dict[str, Any]]:
        return self._send("GET", "/items", params={"limit": limit})

    def get_item(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}")

    def create_item(
        self,
        owner_id: int,
        titre: str,
        description: str | None,
        tarif_jour: float,
        disponible: bool,
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            "/items",
            json={
                "owner_id": owner_id,
                "titre": titre,
                "description": description,
                "tarif_jour": tarif_jour,
                "disponible": disponible,
            },
        )

    def list_reservations(self, item_id: int, limit: int = 100) -> list[dict[str, Any]]:
        # limit=100 : maximum accepté par le backend (20 par défaut tronquerait la liste).
        return self._send(
            "GET", "/reservations", params={"item_id": item_id, "limit": limit}
        )

    def create_reservation(
        self, item_id: int, borrower_id: int, date_debut: date, date_fin: date
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            "/reservations",
            json={
                "item_id": item_id,
                "borrower_id": borrower_id,
                "date_debut": date_debut.isoformat(),
                "date_fin": date_fin.isoformat(),
            },
        )

    def annuler_reservation(self, reservation_id: int) -> dict[str, Any]:
        return self._send(
            "PATCH", f"/reservations/{reservation_id}", json={"statut": "annulee"}
        )


api_client = ApiClient(base_url=os.environ["API_BASE_URL"])
