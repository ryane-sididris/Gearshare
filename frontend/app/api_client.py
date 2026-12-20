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

    def _send(self, method: str, url: str, *, token: str | None = None, **kwargs: Any) -> Any:
        # Le jeton appartient à la requête du navigateur, jamais à l'instance : `api_client`
        # est partagé par tous les utilisateurs, un jeton rangé ici partirait avec la requête
        # suivante, quel qu'en soit l'auteur.
        headers = {"Authorization": f"Bearer {token}"} if token else None
        try:
            response = self._http.request(method, url, headers=headers, **kwargs)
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

    def login(self, email: str, password: str) -> dict[str, Any]:
        # Formulaire OAuth2 : `data=` (encodé comme un formulaire), pas `json=` ;
        # le champ « username » porte l'email.
        return self._send("POST", "/auth/login", data={"username": email, "password": password})

    def register(self, email: str, password: str, display_name: str) -> dict[str, Any]:
        return self._send(
            "POST",
            "/auth/register",
            json={"email": email, "password": password, "display_name": display_name},
        )

    def get_me(self, token: str) -> dict[str, Any]:
        return self._send("GET", "/auth/me", token=token)

    def list_items(self, limit: int = 20) -> list[dict[str, Any]]:
        return self._send("GET", "/items", params={"limit": limit})

    def get_item(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}")

    def create_item(
        self,
        token: str | None,
        titre: str,
        description: str | None,
        tarif_jour: float,
        disponible: bool,
    ) -> dict[str, Any]:
        # Pas d'owner_id : le propriétaire est l'utilisateur du jeton, déduit par le backend.
        return self._send(
            "POST",
            "/items",
            token=token,
            json={
                "titre": titre,
                "description": description,
                "tarif_jour": tarif_jour,
                "disponible": disponible,
            },
        )

    def list_reservations(
        self, token: str | None, item_id: int, limit: int = 100
    ) -> list[dict[str, Any]]:
        # limit=100 : maximum accepté par le backend (20 par défaut tronquerait la liste).
        return self._send(
            "GET",
            "/reservations",
            token=token,
            params={"item_id": item_id, "limit": limit},
        )

    def mes_prets(self, token: str | None) -> dict[str, list[dict[str, Any]]]:
        return self._send("GET", "/reservations/mes-prets", token=token)

    def create_reservation(
        self, token: str | None, item_id: int, date_debut: date, date_fin: date
    ) -> dict[str, Any]:
        # Pas de borrower_id : l'emprunteur est l'utilisateur du jeton. Un token à None est
        # accepté : le backend répond 401, le frontend n'a pas à le deviner.
        return self._send(
            "POST",
            "/reservations",
            token=token,
            json={
                "item_id": item_id,
                "date_debut": date_debut.isoformat(),
                "date_fin": date_fin.isoformat(),
            },
        )

    def annuler_reservation(
        self, token: str | None, reservation_id: int
    ) -> dict[str, Any]:
        return self._send(
            "PATCH",
            f"/reservations/{reservation_id}",
            token=token,
            json={"statut": "annulee"},
        )

    def cloturer_reservation(
        self, token: str | None, reservation_id: int
    ) -> dict[str, Any]:
        return self._send("POST", f"/reservations/{reservation_id}/cloture", token=token)

    def creer_avis(
        self, token: str | None, reservation_id: int, note: int | None, commentaire: str
    ) -> dict[str, Any]:
        # Saisie transmise telle quelle : le backend seul la juge.
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/avis",
            token=token,
            json={"note": note, "commentaire": commentaire},
        )


api_client = ApiClient(base_url=os.environ["API_BASE_URL"])
