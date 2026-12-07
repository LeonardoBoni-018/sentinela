"""Interpretação dos comandos do bot. Lógica pura e testável (sem rede)."""

from __future__ import annotations

from sentinela.prices.mercadolivre import PriceFetchError
from sentinela.prices.service import PriceService
from sentinela.storage.db import Repository

HELP = """🛰️ Sentinela, comandos:
/ping: verifica se estou vivo
/monitorar <link> [preço-alvo]: acompanha um produto do Mercado Livre
/produtos: lista o que estou monitorando
/remover <id>: para de monitorar
/status: sensores do celular (bateria, energia)"""


def parse_brl(text: str) -> float:
    """Converte '1.999,90', '1999,90', '1999.90' ou 'R$1999' em float."""
    clean = text.replace("R$", "").strip()
    if "," in clean:
        clean = clean.replace(".", "").replace(",", ".")
    return float(clean)


class CommandHandler:
    def __init__(self, repo: Repository, prices: PriceService, allowed: frozenset[int]) -> None:
        self._repo = repo
        self._prices = prices
        self._allowed = allowed

    def is_allowed(self, chat_id: int) -> bool:
        return not self._allowed or chat_id in self._allowed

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
        return "Comando desconhecido. Use /ajuda."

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
