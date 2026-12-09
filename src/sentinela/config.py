"""Configuração carregada de variáveis de ambiente (e de um arquivo .env opcional)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def load_dotenv(path: Path = Path(".env")) -> None:
    """Carrega um .env simples (CHAVE=valor) sem sobrescrever variáveis já definidas."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def _int(name: str, default: int) -> int:
    value = os.environ.get(name, "").strip()
    return int(value) if value else default


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str = ""
    telegram_allowed_chat_ids: frozenset[int] = field(default_factory=frozenset)
    database_path: Path = Path("data/sentinela.db")
    price_check_interval_min: int = 60
    meli_access_token: str = ""
    sensor_interval_min: int = 10
    api_host: str = "127.0.0.1"
    api_port: int = 8080
    log_level: str = "INFO"
    tv_host: str = ""
    tv_mac: str = ""
    tv_state_path: Path = Path("data/tv.json")

    @classmethod
    def from_env(cls) -> Settings:
        chat_ids = os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "")
        return cls(
            telegram_bot_token=os.environ.get("TELEGRAM_BOT_TOKEN", "").strip(),
            telegram_allowed_chat_ids=frozenset(int(c) for c in chat_ids.split(",") if c.strip()),
            database_path=Path(os.environ.get("DATABASE_PATH", "data/sentinela.db")),
            price_check_interval_min=_int("PRICE_CHECK_INTERVAL_MIN", 60),
            meli_access_token=os.environ.get("MELI_ACCESS_TOKEN", "").strip(),
            sensor_interval_min=_int("SENSOR_INTERVAL_MIN", 10),
            api_host=os.environ.get("API_HOST", "127.0.0.1"),
            api_port=_int("API_PORT", 8080),
            log_level=os.environ.get("LOG_LEVEL", "INFO").upper(),
            tv_host=os.environ.get("TV_HOST", "").strip(),
            tv_mac=os.environ.get("TV_MAC", "").strip(),
        )
