"""Leitura de sensores do celular via Termux:API (pacote `termux-api`).

Fora do celular (PC/CI), `is_termux()` é falso e as funções retornam None,
permitindo desenvolver e testar sem o aparelho.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
from dataclasses import dataclass
from typing import Any

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class BatteryStatus:
    percentage: float
    temperature_c: float
    plugged: bool  # False => carregador desconectado (possível queda de energia)
    status: str


def is_termux() -> bool:
    return (
        "com.termux" in os.environ.get("PREFIX", "")
        and shutil.which("termux-battery-status") is not None
    )


def _run_json(cmd: list[str], timeout: float = 15) -> Any:
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=True)
    return json.loads(out.stdout)


def transmit_ir(frequency: int, pattern: list[int]) -> bool | None:
    """Emite um sinal infravermelho. None fora do Termux; False se o envio falhar."""
    if not is_termux():
        return None
    cmd = ["termux-infrared-transmit", "-f", str(frequency), ",".join(map(str, pattern))]
    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=15, check=True)
    except (subprocess.SubprocessError, OSError) as exc:
        log.warning("Envio infravermelho falhou: %s", type(exc).__name__)
        return False
    return True


def parse_battery(data: dict[str, Any]) -> BatteryStatus:
    plugged = str(data.get("plugged", "UNPLUGGED")).upper()
    return BatteryStatus(
        percentage=float(data["percentage"]),
        temperature_c=float(data.get("temperature", 0.0)),
        plugged=plugged != "UNPLUGGED",
        status=str(data.get("status", "UNKNOWN")),
    )


def read_battery() -> BatteryStatus | None:
    if not is_termux():
        return None
    try:
        return parse_battery(_run_json(["termux-battery-status"]))
    except (subprocess.SubprocessError, OSError, ValueError, KeyError) as exc:
        log.warning("Leitura da bateria falhou: %s", exc)
        return None
