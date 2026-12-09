import json
from pathlib import Path
from typing import Any

import pytest

from sentinela.bot.commands import CommandHandler
from sentinela.config import Settings
from sentinela.prices.service import PriceService
from sentinela.storage.db import Repository
from sentinela.tv.webos import WebOsTv, magic_packet
from tests.conftest import FakeSource


class FakeTv:
    """TV falsa: responde ao registro e a cada pedido, e guarda o que recebeu."""

    def __init__(self, muted: bool = False, reject: bool = False) -> None:
        self.muted = muted
        self.reject = reject
        self.offline = False
        self.requests: list[tuple[str, dict[str, Any]]] = []
        self.keys: list[str | None] = []
        self._replies: list[dict[str, Any]] = []

    async def __aenter__(self) -> "FakeTv":
        if self.offline:
            raise OSError("TV desligada")
        return self

    async def __aexit__(self, *_: object) -> None:
        return None

    async def send(self, raw: str) -> None:
        msg = json.loads(raw)
        if msg["type"] == "register":
            self.keys.append(msg["payload"].get("client-key"))
            if self.reject:
                self._reply(msg, "error", {})
                return
            self._reply(msg, "response", {"pairingType": "PROMPT"})
            self._reply(msg, "registered", {"client-key": "chave-1"})
            return
        uri = msg["uri"].removeprefix("ssap://")
        self.requests.append((uri, msg.get("payload", {})))
        payload: dict[str, Any] = {"returnValue": True}
        if uri == "audio/getStatus":
            payload["mute"] = self.muted
        if uri == "com.webos.service.update/getCurrentSWInformation":
            payload["device_id"] = "AA:BB:CC:DD:EE:FF"
        self._reply(msg, "response", payload)

    def _reply(self, msg: dict[str, Any], kind: str, payload: dict[str, Any]) -> None:
        self._replies.append({"type": kind, "id": msg["id"], "payload": payload})

    async def recv(self) -> str:
        return json.dumps(self._replies.pop(0))


class Net:
    def __init__(self, tmp_path: Path, tv: FakeTv | None = None, mac: str = "") -> None:
        self.tv = tv or FakeTv()
        self.woken: list[str] = []
        self.state = tmp_path / "tv.json"
        self.remote = WebOsTv(
            "10.0.0.5",
            self.state,
            mac,
            connect=lambda _: self.tv,
            wake=lambda m, _: self.woken.append(m),
        )

    async def paired(self) -> "Net":
        await self.remote.execute("parear", [])
        self.tv.requests.clear()
        return self


def test_magic_packet() -> None:
    packet = magic_packet("AA:BB:CC:DD:EE:FF")
    assert packet == b"\xff" * 6 + bytes.fromhex("aabbccddeeff") * 16
    with pytest.raises(ValueError):
        magic_packet("abc")


async def test_parear_guarda_chave_e_mac(tmp_path: Path) -> None:
    net = Net(tmp_path)
    assert "pareada" in await net.remote.execute("parear", [])
    assert json.loads(net.state.read_text()) == {
        "client_key": "chave-1",
        "mac": "AA:BB:CC:DD:EE:FF",
    }


async def test_comando_sem_parear_nao_conecta(tmp_path: Path) -> None:
    net = Net(tmp_path)
    assert "/tv parear" in await net.remote.execute("mudo", [])
    assert net.tv.keys == []


async def test_pareamento_recusado(tmp_path: Path) -> None:
    net = Net(tmp_path, FakeTv(reject=True))
    assert net.remote
    assert (await net.remote.execute("parear", [])).startswith("❌")
    assert not net.state.exists()


@pytest.mark.parametrize("muted", [True, False])
async def test_mudo_alterna(tmp_path: Path, muted: bool) -> None:
    net = await Net(tmp_path, FakeTv(muted=muted)).paired()
    await net.remote.execute("mudo", [])
    assert net.tv.requests[-1] == ("audio/setMute", {"mute": not muted})
    assert net.tv.keys[-1] == "chave-1"


async def test_volume_repetido(tmp_path: Path) -> None:
    net = await Net(tmp_path).paired()
    assert await net.remote.execute("volume+", ["3"]) == "📺 Feito: volume+ (3x)."
    assert [uri for uri, _ in net.tv.requests] == ["audio/volumeUp"] * 3


@pytest.mark.parametrize(
    ("action", "uri", "payload"),
    [
        ("canal-", "tv/channelDown", {}),
        ("desligar", "system/turnOff", {}),
        ("netflix", "system.launcher/launch", {"id": "netflix"}),
        ("youtube", "system.launcher/launch", {"id": "youtube.leanback.v4"}),
        ("entrada", "system.launcher/launch", {"id": "com.webos.app.inputpicker"}),
    ],
)
async def test_acoes(tmp_path: Path, action: str, uri: str, payload: dict[str, str]) -> None:
    net = await Net(tmp_path).paired()
    await net.remote.execute(action, [])
    assert net.tv.requests == [(uri, payload)]


async def test_aviso_na_tela(tmp_path: Path) -> None:
    net = await Net(tmp_path).paired()
    await net.remote.execute("aviso", ["janta", "pronta"])
    assert net.tv.requests == [("system.notifications/createToast", {"message": "janta pronta"})]


@pytest.mark.parametrize(
    ("action", "args"),
    [("", []), ("explodir", []), ("volume+", ["21"]), ("desligar", ["2"]), ("aviso", [])],
)
async def test_argumento_invalido(tmp_path: Path, action: str, args: list[str]) -> None:
    net = await Net(tmp_path).paired()
    assert (await net.remote.execute(action, args)).startswith("Uso:")
    assert net.tv.requests == []


@pytest.mark.parametrize("action", ["ligar", "energia"])
async def test_liga_pela_rede_quando_desligada(tmp_path: Path, action: str) -> None:
    net = await Net(tmp_path).paired()
    net.tv.offline = True
    assert "ligar" in await net.remote.execute(action, [])
    assert net.woken == ["AA:BB:CC:DD:EE:FF"]


async def test_energia_desliga_quando_ligada(tmp_path: Path) -> None:
    net = await Net(tmp_path).paired()
    await net.remote.execute("energia", [])
    assert net.tv.requests == [("system/turnOff", {})]
    assert net.woken == []


async def test_tv_inacessivel(tmp_path: Path) -> None:
    net = await Net(tmp_path).paired()
    net.tv.offline = True
    assert "Não consegui falar" in await net.remote.execute("mudo", [])


async def test_bot_usa_a_tv_pela_rede(repo: Repository, tmp_path: Path) -> None:
    net = await Net(tmp_path).paired()
    handler = CommandHandler(
        repo, PriceService(repo, FakeSource()), allowed=frozenset({42}), tv=net.remote
    )
    assert await handler.handle(42, "/tv NETFLIX") == "📺 Feito: netflix."
    await handler.handle(7, "/tv desligar")
    assert [uri for uri, _ in net.tv.requests] == ["system.launcher/launch"]


def test_config_da_tv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TV_HOST", " 192.168.0.10 ")
    monkeypatch.delenv("TV_MAC", raising=False)
    settings = Settings.from_env()
    assert settings.tv_host == "192.168.0.10"
    assert settings.tv_mac == ""
    assert settings.tv_state_path == Path("data/tv.json")
