"""Cliente mínimo da Bot API do Telegram (long polling) usando apenas httpx."""

from __future__ import annotations

import logging
from typing import Any

import httpx

log = logging.getLogger(__name__)


class TelegramClient:
    def __init__(self, client: httpx.AsyncClient, token: str) -> None:
        self._client = client
        self._base = f"https://api.telegram.org/bot{token}"
        self._offset = 0

    async def get_updates(self, timeout: int = 30) -> list[dict[str, Any]]:
        resp = await self._client.get(
            f"{self._base}/getUpdates",
            params={"offset": self._offset, "timeout": timeout},
            timeout=timeout + 10,
        )
        resp.raise_for_status()
        updates: list[dict[str, Any]] = resp.json().get("result", [])
        if updates:
            self._offset = updates[-1]["update_id"] + 1
        return updates

    async def send(self, chat_id: int, text: str) -> None:
        resp = await self._client.post(
            f"{self._base}/sendMessage",
            json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
        )
        if resp.status_code != 200:
            log.warning("sendMessage falhou (%s)", resp.status_code)
