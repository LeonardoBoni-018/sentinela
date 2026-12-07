from datetime import datetime

from fastapi.testclient import TestClient

from sentinela.api.app import create_app
from sentinela.storage.db import Repository


def test_health_products_sensors(repo: Repository) -> None:
    p = repo.add_product(
        source="fake", external_id="MLB1", url="u", title="T", target_price=None, chat_id=1
    )
    repo.add_price(p.id, 10.0, datetime(2026, 12, 1))
    repo.add_reading("battery", 90, "%", datetime(2026, 12, 1))
    client = TestClient(create_app(repo))
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/products").json()[0]["history"][0]["price"] == 10.0
    assert client.get("/sensors").json()["battery"]["value"] == 90
