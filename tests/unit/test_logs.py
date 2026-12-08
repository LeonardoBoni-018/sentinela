import io
import logging
from collections.abc import Iterator

import httpx
import pytest

from sentinela.logs import configure_logging

TOKEN = "123456:segredo-do-bot"


@pytest.fixture
def stream() -> Iterator[io.StringIO]:
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    buffer = io.StringIO()
    configure_logging("INFO", [TOKEN, ""], buffer)
    yield buffer
    root.handlers[:] = handlers
    root.setLevel(level)


def test_token_nao_aparece_na_mensagem(stream: io.StringIO) -> None:
    url = httpx.URL(f"https://api.telegram.org/bot{TOKEN}/getUpdates")
    logging.getLogger("httpx").info("HTTP Request: GET %s", url)
    assert TOKEN not in stream.getvalue()
    assert "/bot***/getUpdates" in stream.getvalue()


def test_token_nao_aparece_no_traceback(stream: io.StringIO) -> None:
    try:
        raise RuntimeError(f"falha em https://api.telegram.org/bot{TOKEN}/sendMessage")
    except RuntimeError:
        logging.getLogger("sentinela").exception("Job periódico falhou")
    assert TOKEN not in stream.getvalue()
    assert "RuntimeError" in stream.getvalue()
