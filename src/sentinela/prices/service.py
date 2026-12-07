"""Orquestra: cadastrar produto, consultar preço, salvar histórico e decidir alertas."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sentinela.prices.analysis import Verdict, analyze
from sentinela.prices.models import Product, Quote
from sentinela.storage.db import Repository

log = logging.getLogger(__name__)


class PriceSource(Protocol):
    source: str

    async def fetch(self, url_or_id: str) -> Quote: ...


@dataclass(frozen=True)
class Alert:
    product: Product
    verdict: Verdict

    def message(self) -> str:
        lines = [f"🔔 {self.product.title}", f"Preço atual: R$ {self.verdict.current:.2f}"]
        lines += [f"• {r}" for r in self.verdict.reasons]
        lines.append(self.product.url)
        return "\n".join(lines)


class PriceService:
    def __init__(self, repo: Repository, source: PriceSource) -> None:
        self._repo = repo
        self._source = source

    async def track(self, url: str, chat_id: int, target: float | None = None) -> Product:
        quote = await self._source.fetch(url)
        product = self._repo.add_product(
            source=self._source.source,
            external_id=quote.external_id,
            url=url,
            title=quote.title,
            target_price=target,
            chat_id=chat_id,
        )
        self._repo.add_price(product.id, quote.price, datetime.now())
        return product

    async def check(self, product: Product, now: datetime | None = None) -> Alert | None:
        now = now or datetime.now()
        quote = await self._source.fetch(product.external_id)
        history = self._repo.price_history(product.id)
        verdict = analyze(history, quote.price, target=product.target_price, now=now)
        self._repo.add_price(product.id, quote.price, now)
        return Alert(product, verdict) if verdict.should_alert else None

    async def check_all(self) -> list[Alert]:
        alerts: list[Alert] = []
        for product in self._repo.list_products():
            try:
                alert = await self.check(product)
            except Exception:  # uma loja fora do ar não pode parar as demais
                log.exception("Falha ao verificar %s", product.external_id)
                continue
            if alert:
                alerts.append(alert)
        return alerts
