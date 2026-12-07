from pathlib import Path

import httpx
import pytest
import respx

from sentinela.bot.telegram import TelegramClient
from sentinela.config import Settings, load_dotenv

BASE = "https://api.telegram.org/botTOKEN"


def test_settings_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "abc")
    monkeypatch.setenv("TELEGRAM_ALLOWED_CHAT_IDS", "1, 2,")
    monkeypatch.setenv("PRICE_CHECK_INTERVAL_MIN", "15")
    s = Settings.from_env()
    assert s.telegram_bot_token == "abc"
    assert s.telegram_allowed_chat_ids == frozenset({1, 2})
    assert s.price_check_interval_min == 15


def test_load_dotenv_nao_sobrescreve(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    env = tmp_path / ".env"
    env.write_text("# comentário\nA_VAR=do_arquivo\nB_VAR=x  # inline\n", encoding="utf-8")
    monkeypatch.setenv("A_VAR", "do_ambiente")
    monkeypatch.delenv("B_VAR", raising=False)
    load_dotenv(env)
    import os

    assert os.environ["A_VAR"] == "do_ambiente"
    assert os.environ["B_VAR"] == "x"


@respx.mock
async def test_get_updates_avanca_offset() -> None:
    route = respx.get(f"{BASE}/getUpdates").mock(
        return_value=httpx.Response(200, json={"result": [{"update_id": 10}, {"update_id": 11}]})
    )
    async with httpx.AsyncClient() as http:
        tg = TelegramClient(http, "TOKEN")
        assert len(await tg.get_updates(timeout=0)) == 2
        await tg.get_updates(timeout=0)
    assert route.calls[1].request.url.params["offset"] == "12"


@respx.mock
async def test_send() -> None:
    route = respx.post(f"{BASE}/sendMessage").mock(return_value=httpx.Response(200, json={}))
    async with httpx.AsyncClient() as http:
        await TelegramClient(http, "TOKEN").send(5, "oi")
    assert b'"chat_id":5' in route.calls[0].request.content
