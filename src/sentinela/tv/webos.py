"""Cliente mínimo do controle remoto por rede das TVs LG webOS (protocolo SSAP)."""

from __future__ import annotations

import asyncio
import json
import logging
import socket
import ssl
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from pathlib import Path
from typing import Any, Protocol

from websockets.asyncio.client import connect as ws_connect
from websockets.exceptions import WebSocketException

log = logging.getLogger(__name__)

PORT = 3001
PAIRING_TIMEOUT = 60
TIMEOUT = 8

PERMISSIONS = [
    "LAUNCH",
    "CONTROL_AUDIO",
    "CONTROL_POWER",
    "CONTROL_INPUT_TV",
    "READ_TV_CURRENT_CHANNEL",
    "READ_CURRENT_CHANNEL",
    "READ_UPDATE_INFO",
    "WRITE_NOTIFICATION_TOAST",
]

SIMPLE = {
    "volume+": "audio/volumeUp",
    "volume-": "audio/volumeDown",
    "canal+": "tv/channelUp",
    "canal-": "tv/channelDown",
    "desligar": "system/turnOff",
}
APPS = {
    "netflix": "netflix",
    "youtube": "youtube.leanback.v4",
    "entrada": "com.webos.app.inputpicker",
}
REPEATABLE = frozenset({"volume+", "volume-", "canal+", "canal-"})
ACTIONS = ["parear", "ligar", "desligar", "energia", "mudo", *sorted(REPEATABLE), *APPS]
USAGE = f"Uso: /tv <{' | '.join(ACTIONS)}> [vezes, até 20] ou /tv aviso <texto>"


class Socket(Protocol):
    async def send(self, message: str) -> None: ...
    async def recv(self) -> str | bytes: ...


Connect = Callable[[str], AbstractAsyncContextManager[Any]]


class TvError(RuntimeError):
    pass


def _connect(host: str) -> AbstractAsyncContextManager[Any]:
    # A TV usa certificado autoassinado: o tráfego é cifrado, mas ela não é autenticada.
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return ws_connect(f"wss://{host}:{PORT}", ssl=context, open_timeout=TIMEOUT, close_timeout=2)


def magic_packet(mac: str) -> bytes:
    raw = bytes.fromhex(mac.replace(":", "").replace("-", ""))
    if len(raw) != 6:
        raise ValueError("MAC inválido")
    return b"\xff" * 6 + raw * 16


def _wake(mac: str, host: str) -> None:
    packet = magic_packet(mac)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for target in ("255.255.255.255", host.rsplit(".", 1)[0] + ".255"):
            sock.sendto(packet, (target, 9))


async def _call(ws: Socket, message: dict[str, Any], expect: str) -> dict[str, Any]:
    await ws.send(json.dumps(message))
    while True:
        reply = json.loads(await ws.recv())
        if reply.get("id") != message["id"]:
            continue
        payload: dict[str, Any] = reply.get("payload") or {}
        if reply.get("type") == "error" or payload.get("returnValue") is False:
            raise TvError("A TV recusou o pedido.")
        if reply.get("type") == expect:
            return payload


async def _request(ws: Socket, uri: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    message = {"type": "request", "id": uri, "uri": f"ssap://{uri}", "payload": payload or {}}
    async with asyncio.timeout(TIMEOUT):
        return await _call(ws, message, "response")


async def _register(ws: Socket, client_key: str, wait: float) -> str:
    payload: dict[str, Any] = {
        "pairingType": "PROMPT",
        "manifest": {"manifestVersion": 1, "permissions": PERMISSIONS},
    }
    if client_key:
        payload["client-key"] = client_key
    message = {"type": "register", "id": "register", "payload": payload}
    async with asyncio.timeout(wait):
        return str((await _call(ws, message, "registered"))["client-key"])


class WebOsTv:
    def __init__(
        self,
        host: str,
        state_path: Path,
        mac: str = "",
        connect: Connect = _connect,
        wake: Callable[[str, str], None] = _wake,
    ) -> None:
        self._host = host
        self._state_path = state_path
        self._mac = mac
        self._connect = connect
        self._wake = wake

    async def execute(self, action: str, args: list[str]) -> str:
        """Executa uma ação do /tv e devolve a resposta para o usuário."""
        times = 1
        if action == "aviso":
            if not args:
                return USAGE
        elif action not in ACTIONS:
            return USAGE
        elif args:
            if action not in REPEATABLE or not args[0].isdecimal() or not 1 <= int(args[0]) <= 20:
                return USAGE
            times = int(args[0])

        try:
            if action == "parear":
                return await self._pair()
            state = self._load()
            if not state.get("client_key"):
                return "📺 A TV ainda não foi pareada. Ligue-a e mande /tv parear."
            if action == "ligar":
                return self._turn_on(state)
            try:
                async with self._connect(self._host) as ws:
                    await _register(ws, state["client_key"], TIMEOUT)
                    await self._run(ws, action, args, times)
            except OSError:
                # TV desligada não aceita conexão: "energia" então significa ligar.
                if action == "energia":
                    return self._turn_on(state)
                raise
        except TvError as exc:
            return f"❌ {exc}"
        except (OSError, TimeoutError, WebSocketException, ValueError, KeyError) as exc:
            log.warning("Falha ao controlar a TV: %s", type(exc).__name__)
            return "❌ Não consegui falar com a TV. Ela está ligada e no mesmo Wi-Fi?"
        suffix = f" ({times}x)" if times > 1 else ""
        return f"📺 Feito: {action}{suffix}."

    async def _run(self, ws: Socket, action: str, args: list[str], times: int) -> None:
        if action == "mudo":
            muted = bool((await _request(ws, "audio/getStatus"))["mute"])
            await _request(ws, "audio/setMute", {"mute": not muted})
        elif action == "aviso":
            text = " ".join(args)
            await _request(ws, "system.notifications/createToast", {"message": text})
        elif action in APPS:
            await _request(ws, "system.launcher/launch", {"id": APPS[action]})
        else:
            uri = SIMPLE["desligar" if action == "energia" else action]
            for _ in range(times):
                await _request(ws, uri)

    async def _pair(self) -> str:
        async with self._connect(self._host) as ws:
            key = await _register(ws, self._load().get("client_key", ""), PAIRING_TIMEOUT)
            state = {"client_key": key}
            self._save(state)
            try:
                info = await _request(ws, "com.webos.service.update/getCurrentSWInformation")
                state["mac"] = str(info["device_id"])
                self._save(state)
            except (TvError, KeyError, TimeoutError):
                log.warning("A TV não informou o MAC; defina TV_MAC para ligá-la pela rede.")
        return "📺 TV pareada."

    def _turn_on(self, state: dict[str, str]) -> str:
        mac = self._mac or state.get("mac", "")
        if not mac:
            return "❌ Não sei o MAC da TV. Defina TV_MAC no .env."
        self._wake(mac, self._host)
        return (
            "📺 Pedi para a TV ligar. Se ela não ligar, ative 'Ligar via Wi-Fi' nas "
            "configurações dela."
        )

    def _load(self) -> dict[str, str]:
        if not self._state_path.exists():
            return {}
        data: dict[str, str] = json.loads(self._state_path.read_text(encoding="utf-8"))
        return data

    def _save(self, state: dict[str, str]) -> None:
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        self._state_path.write_text(json.dumps(state), encoding="utf-8")
        self._state_path.chmod(0o600)
