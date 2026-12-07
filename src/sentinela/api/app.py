"""API HTTP de leitura (para o dashboard). Opcional: requer `pip install .[api]`."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI

from sentinela import __version__
from sentinela.storage.db import Repository


def create_app(repo: Repository) -> FastAPI:
    app = FastAPI(title="Sentinela", version=__version__)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.get("/products")
    def products() -> list[dict[str, Any]]:
        out = []
        for p in repo.list_products():
            hist = repo.price_history(p.id)
            out.append(
                {
                    "id": p.id,
                    "title": p.title,
                    "url": p.url,
                    "target_price": p.target_price,
                    "history": [{"price": h.price, "at": h.checked_at.isoformat()} for h in hist],
                }
            )
        return out

    @app.get("/sensors")
    def sensors() -> dict[str, Any]:
        return {
            k: {"value": v, "unit": u, "at": t} for k, (v, u, t) in repo.latest_readings().items()
        }

    return app
