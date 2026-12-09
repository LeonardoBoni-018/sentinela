"""Ponto de entrada: sobe bot do Telegram + agendador de preços + coleta de sensores."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

import httpx

from sentinela.bot.commands import CommandHandler
from sentinela.bot.telegram import TelegramClient
from sentinela.config import Settings, load_dotenv
from sentinela.logs import configure_logging
from sentinela.prices.mercadolivre import MercadoLivreClient
from sentinela.prices.service import PriceService
from sentinela.sensors.monitor import SensorMonitor
from sentinela.storage.db import Repository
from sentinela.tv.webos import WebOsTv

log = logging.getLogger("sentinela")


async def every(minutes: int, job: Callable[[], Awaitable[None]]) -> None:
    while True:
        try:
            await job()
        except Exception:
            log.exception("Job periódico falhou")
        await asyncio.sleep(minutes * 60)


async def run(settings: Settings) -> None:
    repo = Repository(settings.database_path)
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "sentinela/0.1"}) as http:
        prices = PriceService(repo, MercadoLivreClient(http, settings.meli_access_token))
        sensors = SensorMonitor(repo)
        tv = None
        if settings.tv_host:
            tv = WebOsTv(settings.tv_host, settings.tv_state_path, settings.tv_mac)
        handler = CommandHandler(repo, prices, settings.telegram_allowed_chat_ids, tv=tv)
        tg = TelegramClient(http, settings.telegram_bot_token)

        async def broadcast(text: str) -> None:
            for chat_id in settings.telegram_allowed_chat_ids:
                await tg.send(chat_id, text)

        async def price_job() -> None:
            for alert in await prices.check_all():
                await tg.send(alert.product.chat_id, alert.message())

        async def sensor_job() -> None:
            for event in sensors.collect():
                await broadcast(event)

        async def bot_loop() -> None:
            log.info("Bot iniciado, aguardando mensagens…")
            while True:
                try:
                    for upd in await tg.get_updates():
                        msg = upd.get("message") or {}
                        chat_id, text = msg.get("chat", {}).get("id"), msg.get("text", "")
                        if chat_id is None:
                            continue
                        reply = await handler.handle(chat_id, text)
                        if reply:
                            await tg.send(chat_id, reply)
                except httpx.HTTPError as exc:
                    log.warning("Erro no polling: %s; tentando de novo em 5s", exc)
                    await asyncio.sleep(5)

        await asyncio.gather(
            bot_loop(),
            every(settings.price_check_interval_min, price_job),
            every(settings.sensor_interval_min, sensor_job),
        )


def main() -> None:
    load_dotenv()
    settings = Settings.from_env()
    configure_logging(settings.log_level, [settings.telegram_bot_token, settings.meli_access_token])
    if not settings.telegram_bot_token:
        raise SystemExit("Defina TELEGRAM_BOT_TOKEN no .env (veja .env.example).")
    if not settings.telegram_allowed_chat_ids:
        log.warning("TELEGRAM_ALLOWED_CHAT_IDS vazio: ninguém pode usar o bot. Mande /ping a ele.")
    asyncio.run(run(settings))
