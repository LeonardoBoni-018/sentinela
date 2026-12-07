"""Coleta periódica dos sensores e detecção de eventos (ex.: queda de energia)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from sentinela.sensors.termux import BatteryStatus, read_battery
from sentinela.storage.db import Repository


class SensorMonitor:
    def __init__(
        self, repo: Repository, reader: Callable[[], BatteryStatus | None] = read_battery
    ) -> None:
        self._repo = repo
        self._reader = reader
        self._last_plugged: bool | None = None

    def collect(self, now: datetime | None = None) -> list[str]:
        """Lê os sensores, grava e devolve mensagens de evento (se houver)."""
        now = now or datetime.now()
        battery = self._reader()
        if battery is None:
            return []
        self._repo.add_reading("battery", battery.percentage, "%", now)
        self._repo.add_reading("battery_temp", battery.temperature_c, "°C", now)
        self._repo.add_reading("power", 1.0 if battery.plugged else 0.0, "bool", now)

        events: list[str] = []
        if self._last_plugged is True and not battery.plugged:
            events.append(f"⚡ Energia caiu às {now:%H:%M} (carregador desconectado).")
        elif self._last_plugged is False and battery.plugged:
            events.append(f"✅ Energia voltou às {now:%H:%M}.")
        self._last_plugged = battery.plugged
        return events
