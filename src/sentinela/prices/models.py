from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Product:
    id: int
    source: str  # ex.: "mercadolivre"
    external_id: str  # ex.: "MLB123456789"
    url: str
    title: str
    target_price: float | None
    chat_id: int


@dataclass(frozen=True)
class PricePoint:
    product_id: int
    price: float
    checked_at: datetime


@dataclass(frozen=True)
class Quote:
    """Resultado de uma consulta a uma loja."""

    external_id: str
    title: str
    price: float
