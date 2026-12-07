"""Cliente da API oficial do Mercado Livre (https://developers.mercadolivre.com.br)."""

from __future__ import annotations

import re

import httpx

from sentinela.prices.models import Quote

API_BASE = "https://api.mercadolibre.com"
_ID_RE = re.compile(r"(MLB)-?(\d{6,})", re.IGNORECASE)


class PriceFetchError(RuntimeError):
    pass


def parse_item_id(url_or_id: str) -> str:
    """Extrai o id do anúncio (ex.: MLB123456789) de uma URL ou texto."""
    match = _ID_RE.search(url_or_id)
    if not match:
        raise ValueError("Não encontrei um id de anúncio do Mercado Livre (MLB...) no link.")
    return f"{match.group(1).upper()}{match.group(2)}"


class MercadoLivreClient:
    source = "mercadolivre"

    def __init__(self, client: httpx.AsyncClient, access_token: str = "") -> None:
        self._client = client
        self._token = access_token

    async def fetch(self, url_or_id: str) -> Quote:
        item_id = parse_item_id(url_or_id)
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        try:
            resp = await self._client.get(f"{API_BASE}/items/{item_id}", headers=headers)
        except httpx.HTTPError as exc:
            raise PriceFetchError(f"Falha de rede ao consultar {item_id}: {exc}") from exc
        if resp.status_code != 200:
            raise PriceFetchError(f"Mercado Livre respondeu {resp.status_code} para {item_id}.")
        data = resp.json()
        try:
            return Quote(external_id=item_id, title=str(data["title"]), price=float(data["price"]))
        except (KeyError, TypeError, ValueError) as exc:
            raise PriceFetchError(f"Resposta inesperada para {item_id}.") from exc
