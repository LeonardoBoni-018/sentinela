"""Interpretação dos comandos do bot. Lógica pura e testável (sem rede)."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

from sentinela.ir.lg import ADDRESS, FREQUENCY_HZ, LG_COMMANDS, REPEATABLE, nec_pattern
from sentinela.prices.mercadolivre import PriceFetchError
from sentinela.prices.service import PriceService
from sentinela.sensors.termux import transmit_ir
from sentinela.storage.db import Repository
from sentinela.tv.webos import WebOsTv

HELP = """🛰️ Sentinela, comandos:
/ping: verifica se estou vivo
/monitorar <link> [preço-alvo]: acompanha um produto do Mercado Livre
/produtos: lista o que estou monitorando
/remover <id>: para de monitorar
/status: sensores do celular (bateria, energia)
/tv <ação> [vezes]: controla a TV"""

TV_USAGE = f"Uso: /tv <{' | '.join(LG_COMMANDS)}> [vezes, até 20, só volume e canal]"


def parse_brl(text: str) -> float:
    """Converte '1.999,90', '1999,90', '1999.90' ou 'R$1999' em float."""
    clean = text.replace("R$", "").strip()
    if "," in clean:
        clean = clean.replace(".", "").replace(",", ".")
    return float(clean)


class CommandHandler:
    def __init__(
        self,
        repo: Repository,
        prices: PriceService,
        allowed: frozenset[int],
        transmit: Callable[[int, list[int]], bool | None] = transmit_ir,
        tv: WebOsTv | None = None,
    ) -> None:
        self._tv_network = tv
        self._transmit = transmit
        self._repo = repo
        self._prices = prices
        self._allowed = allowed

    def is_allowed(self, chat_id: int) -> bool:
        return chat_id in self._allowed

    async def handle(self, chat_id: int, text: str) -> str | None:
        if not text.startswith("/"):
            return None
        if not self.is_allowed(chat_id):
            return f"⛔ Chat não autorizado. Seu chat_id é {chat_id}."
        cmd, *args = text.split()
        cmd = cmd.split("@", 1)[0].lower()

        if cmd in ("/start", "/ajuda", "/help"):
            return HELP
        if cmd == "/ping":
            return "pong 🏓"
        if cmd == "/monitorar":
            return await self._track(chat_id, args)
        if cmd == "/produtos":
            return self._list(chat_id)
        if cmd == "/remover":
            return self._remove(chat_id, args)
        if cmd == "/status":
            return self._status()
        if cmd == "/tv":
            return await self._tv(args)
        return "Comando desconhecido. Use /ajuda."

    async def _tv(self, args: list[str]) -> str:
        action = args[0].lower() if args else ""
        if self._tv_network is not None:
            return await self._tv_network.execute(action, args[1:])
        count = args[1] if len(args) > 1 else "1"
        if action not in LG_COMMANDS or not count.isdecimal() or not 1 <= int(count) <= 20:
            return TV_USAGE
        times = int(count)
        if times > 1 and action not in REPEATABLE:
            return TV_USAGE
        pattern = nec_pattern(ADDRESS, LG_COMMANDS[action])
        for _ in range(times):
            sent = await asyncio.to_thread(self._transmit, FREQUENCY_HZ, pattern)
            if sent is None:
                return "📺 O controle da TV só funciona no celular."
            if not sent:
                return "❌ Não consegui enviar o sinal infravermelho."
        suffix = f" ({times}x)" if times > 1 else ""
        return f"📺 Enviado: {action}{suffix}."

    async def _track(self, chat_id: int, args: list[str]) -> str:
        if not args:
            return "Uso: /monitorar <link do Mercado Livre> [preço-alvo]"
        target = None
        if len(args) > 1:
            try:
                target = parse_brl(args[1])
            except ValueError:
                return "Preço-alvo inválido. Exemplo: /monitorar <link> 1999,90"
        try:
            product = await self._prices.track(args[0], chat_id, target)
        except (ValueError, PriceFetchError) as exc:
            return f"❌ {exc}"
        alvo = f" | alvo R$ {target:.2f}" if target else ""
        return f"👀 Monitorando #{product.id}: {product.title}{alvo}"

    def _list(self, chat_id: int) -> str:
        products = self._repo.list_products(chat_id)
        if not products:
            return "Nenhum produto monitorado ainda."
        lines = []
        for p in products:
            hist = self._repo.price_history(p.id)
            last = f"R$ {hist[-1].price:.2f}" if hist else "sem preço"
            lines.append(f"#{p.id} {p.title[:50]}: {last}")
        return "\n".join(lines)

    def _remove(self, chat_id: int, args: list[str]) -> str:
        if not args or not args[0].lstrip("#").isdigit():
            return "Uso: /remover <id>"
        ok = self._repo.remove_product(int(args[0].lstrip("#")), chat_id)
        return "🗑️ Removido." if ok else "Não encontrei esse id."

    def _status(self) -> str:
        readings = self._repo.latest_readings()
        if not readings:
            return "Sem leituras de sensores ainda (rodando fora do celular?)."
        return "\n".join(f"{k}: {v:g} {u} ({t[11:16]})" for k, (v, u, t) in readings.items())
