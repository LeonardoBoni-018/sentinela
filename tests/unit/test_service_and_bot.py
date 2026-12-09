from datetime import datetime, timedelta

import pytest

from sentinela.bot.commands import CommandHandler, parse_brl
from sentinela.prices.service import PriceService
from sentinela.storage.db import Repository
from tests.conftest import FakeSource


@pytest.fixture
def handler(repo: Repository, fake_source: FakeSource) -> CommandHandler:
    return CommandHandler(repo, PriceService(repo, fake_source), allowed=frozenset({42}))


@pytest.mark.parametrize(
    ("text", "value"),
    [("1.999,90", 1999.9), ("1999,90", 1999.9), ("1999.90", 1999.9), ("R$50", 50.0)],
)
def test_parse_brl(text: str, value: float) -> None:
    assert parse_brl(text) == pytest.approx(value)


async def test_ping(handler: CommandHandler) -> None:
    assert await handler.handle(42, "/ping") == "pong 🏓"


async def test_chat_nao_autorizado(handler: CommandHandler) -> None:
    reply = await handler.handle(7, "/ping")
    assert reply is not None and "não autorizado" in reply


async def test_texto_comum_e_ignorado(handler: CommandHandler) -> None:
    assert await handler.handle(42, "oi") is None


async def test_fluxo_monitorar_listar_remover(handler: CommandHandler) -> None:
    reply = await handler.handle(42, "/monitorar MLB1234567 90,00")
    assert reply is not None and "Monitorando #1" in reply
    listed = await handler.handle(42, "/produtos")
    assert listed is not None and "R$ 100.00" in listed
    assert await handler.handle(42, "/remover 1") == "🗑️ Removido."
    assert await handler.handle(42, "/produtos") == "Nenhum produto monitorado ainda."


async def test_monitorar_sem_link(handler: CommandHandler) -> None:
    reply = await handler.handle(42, "/monitorar")
    assert reply is not None and reply.startswith("Uso:")


async def test_servico_gera_alerta_em_queda(repo: Repository, fake_source: FakeSource) -> None:
    service = PriceService(repo, fake_source)
    product = await service.track("MLB1234567", chat_id=42)
    base = datetime.now()
    for d in range(1, 15):
        repo.add_price(product.id, 100.0, base - timedelta(days=d))
    fake_source.price = 80.0
    alerts = await service.check_all()
    assert len(alerts) == 1
    assert "Queda real" in alerts[0].message()


async def test_servico_continua_se_uma_loja_falha(
    repo: Repository, fake_source: FakeSource
) -> None:
    service = PriceService(repo, fake_source)
    await service.track("MLB1234567", chat_id=42)

    async def boom(_: str) -> None:
        raise RuntimeError("loja fora do ar")

    fake_source.fetch = boom  # type: ignore[method-assign,assignment]
    assert await service.check_all() == []


async def test_lista_vazia_nao_autoriza_ninguem(repo: Repository, fake_source: FakeSource) -> None:
    handler = CommandHandler(repo, PriceService(repo, fake_source), allowed=frozenset())
    reply = await handler.handle(7, "/ping")
    assert reply == "⛔ Chat não autorizado. Seu chat_id é 7."
