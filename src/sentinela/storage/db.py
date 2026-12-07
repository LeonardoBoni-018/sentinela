"""Persistência em SQLite (arquivo local no celular). Sem ORM para rodar leve no Termux."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from sentinela.prices.models import PricePoint, Product

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    external_id TEXT NOT NULL,
    url TEXT NOT NULL,
    title TEXT NOT NULL,
    target_price REAL,
    chat_id INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (source, external_id, chat_id)
);
CREATE TABLE IF NOT EXISTS price_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    price REAL NOT NULL,
    checked_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_price_product ON price_history(product_id, checked_at);
CREATE TABLE IF NOT EXISTS sensor_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sensor TEXT NOT NULL,
    value REAL NOT NULL,
    unit TEXT NOT NULL,
    read_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_sensor ON sensor_readings(sensor, read_at);
"""


class Repository:
    def __init__(self, path: Path | str) -> None:
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)

    def close(self) -> None:
        self._conn.close()

    # --- produtos -------------------------------------------------------
    def add_product(
        self,
        *,
        source: str,
        external_id: str,
        url: str,
        title: str,
        target_price: float | None,
        chat_id: int,
    ) -> Product:
        with self._conn:
            self._conn.execute(
                """INSERT INTO products (source, external_id, url, title, target_price, chat_id)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT (source, external_id, chat_id)
                   DO UPDATE SET target_price = excluded.target_price, title = excluded.title""",
                (source, external_id, url, title, target_price, chat_id),
            )
        row = self._conn.execute(
            "SELECT * FROM products WHERE source=? AND external_id=? AND chat_id=?",
            (source, external_id, chat_id),
        ).fetchone()
        return _product(row)

    def list_products(self, chat_id: int | None = None) -> list[Product]:
        if chat_id is None:
            rows = self._conn.execute("SELECT * FROM products ORDER BY id").fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM products WHERE chat_id=? ORDER BY id", (chat_id,)
            ).fetchall()
        return [_product(r) for r in rows]

    def remove_product(self, product_id: int, chat_id: int) -> bool:
        with self._conn:
            cur = self._conn.execute(
                "DELETE FROM products WHERE id=? AND chat_id=?", (product_id, chat_id)
            )
        return cur.rowcount > 0

    # --- preços ---------------------------------------------------------
    def add_price(self, product_id: int, price: float, checked_at: datetime) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT INTO price_history (product_id, price, checked_at) VALUES (?, ?, ?)",
                (product_id, price, checked_at.isoformat()),
            )

    def price_history(self, product_id: int) -> list[PricePoint]:
        rows = self._conn.execute(
            "SELECT * FROM price_history WHERE product_id=? ORDER BY checked_at", (product_id,)
        ).fetchall()
        return [
            PricePoint(r["product_id"], r["price"], datetime.fromisoformat(r["checked_at"]))
            for r in rows
        ]

    # --- sensores -------------------------------------------------------
    def add_reading(self, sensor: str, value: float, unit: str, read_at: datetime) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT INTO sensor_readings (sensor, value, unit, read_at) VALUES (?, ?, ?, ?)",
                (sensor, value, unit, read_at.isoformat()),
            )

    def latest_readings(self) -> dict[str, tuple[float, str, str]]:
        rows = self._conn.execute(
            """SELECT sensor, value, unit, MAX(read_at) AS read_at
               FROM sensor_readings GROUP BY sensor ORDER BY sensor"""
        ).fetchall()
        return {r["sensor"]: (r["value"], r["unit"], r["read_at"]) for r in rows}


def _product(row: sqlite3.Row) -> Product:
    return Product(
        id=row["id"],
        source=row["source"],
        external_id=row["external_id"],
        url=row["url"],
        title=row["title"],
        target_price=row["target_price"],
        chat_id=row["chat_id"],
    )
