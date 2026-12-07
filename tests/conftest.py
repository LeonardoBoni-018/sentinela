from __future__ import annotations

from collections.abc import Iterator

import pytest

from sentinela.prices.models import Quote
from sentinela.storage.db import Repository


@pytest.fixture
def repo() -> Iterator[Repository]:
    r = Repository(":memory:")
    yield r
    r.close()


class FakeSource:
    """Loja falsa: devolve o preço que o teste definir."""

    source = "fake"

    def __init__(self, price: float = 100.0, title: str = "Produto Teste") -> None:
        self.price = price
        self.title = title

    async def fetch(self, url_or_id: str) -> Quote:
        return Quote(external_id="MLB1234567", title=self.title, price=self.price)


@pytest.fixture
def fake_source() -> FakeSource:
    return FakeSource()
