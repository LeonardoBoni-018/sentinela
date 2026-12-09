import subprocess

import pytest

from sentinela.bot.commands import CommandHandler
from sentinela.ir.lg import LG_COMMANDS, nec_pattern
from sentinela.prices.service import PriceService
from sentinela.sensors import termux
from sentinela.storage.db import Repository
from tests.conftest import FakeSource


class FakeBlaster:
    def __init__(self, result: bool | None = True) -> None:
        self.result = result
        self.sent: list[tuple[int, list[int]]] = []

    def __call__(self, frequency: int, pattern: list[int]) -> bool | None:
        self.sent.append((frequency, pattern))
        return self.result


def make_handler(repo: Repository, blaster: FakeBlaster) -> CommandHandler:
    prices = PriceService(repo, FakeSource())
    return CommandHandler(repo, prices, allowed=frozenset({42}), transmit=blaster)


def test_nec_pattern_do_mudo() -> None:
    pattern = nec_pattern(0x04, 0x09)
    assert pattern[:2] == [9000, 4500]
    assert len(pattern) == 2 + 32 * 2 + 1
    bits = "".join("1" if space > 1000 else "0" for space in pattern[3::2])
    # endereço, endereço invertido, comando, comando invertido (bit menos significativo antes)
    assert bits == "00100000110111111001000001101111"


async def test_tv_mudo_envia_o_codigo(repo: Repository) -> None:
    blaster = FakeBlaster()
    assert await make_handler(repo, blaster).handle(42, "/tv mudo") == "📺 Enviado: mudo."
    assert blaster.sent == [(38000, nec_pattern(0x04, LG_COMMANDS["mudo"]))]


async def test_tv_repete_o_volume(repo: Repository) -> None:
    blaster = FakeBlaster()
    reply = await make_handler(repo, blaster).handle(42, "/tv volume+ 3")
    assert reply == "📺 Enviado: volume+ (3x)."
    assert len(blaster.sent) == 3


@pytest.mark.parametrize(
    "text",
    ["/tv", "/tv explodir", "/tv mudo abc", "/tv volume+ 0", "/tv volume+ 21", "/tv energia 2"],
)
async def test_tv_com_argumento_invalido_nao_envia(repo: Repository, text: str) -> None:
    blaster = FakeBlaster()
    reply = await make_handler(repo, blaster).handle(42, text)
    assert reply is not None and reply.startswith("Uso:")
    assert blaster.sent == []


async def test_tv_chat_nao_autorizado_nao_envia(repo: Repository) -> None:
    blaster = FakeBlaster()
    await make_handler(repo, blaster).handle(7, "/tv energia")
    assert blaster.sent == []


@pytest.mark.parametrize(
    ("result", "expected"), [(None, "só funciona no celular"), (False, "Não consegui")]
)
async def test_tv_informa_falha(repo: Repository, result: bool | None, expected: str) -> None:
    reply = await make_handler(repo, FakeBlaster(result)).handle(42, "/tv mudo")
    assert reply is not None and expected in reply


def test_transmit_ir_fora_do_celular(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(termux, "is_termux", lambda: False)
    assert termux.transmit_ir(38000, [9000, 4500]) is None


def test_transmit_ir_chama_o_comando(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], **_: object) -> None:
        calls.append(cmd)

    monkeypatch.setattr(termux, "is_termux", lambda: True)
    monkeypatch.setattr(subprocess, "run", fake_run)
    assert termux.transmit_ir(38000, [9000, 4500]) is True
    assert calls == [["termux-infrared-transmit", "-f", "38000", "9000,4500"]]


def test_transmit_ir_com_erro(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(cmd: list[str], **_: object) -> None:
        raise subprocess.TimeoutExpired(cmd, 15)

    monkeypatch.setattr(termux, "is_termux", lambda: True)
    monkeypatch.setattr(subprocess, "run", fail)
    assert termux.transmit_ir(38000, [9000, 4500]) is False
