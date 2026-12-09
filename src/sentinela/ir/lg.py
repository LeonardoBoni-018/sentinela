"""Controle remoto de TVs LG: protocolo NEC com portadora de 38 kHz."""

from __future__ import annotations

FREQUENCY_HZ = 38000
ADDRESS = 0x04

LG_COMMANDS = {
    "energia": 0x08,
    "mudo": 0x09,
    "volume+": 0x02,
    "volume-": 0x03,
    "canal+": 0x00,
    "canal-": 0x01,
    "entrada": 0x0B,
}
# Só estes fazem sentido repetidos; repetir "energia" ligaria e desligaria a TV.
REPEATABLE = frozenset({"volume+", "volume-", "canal+", "canal-"})


def nec_pattern(address: int, command: int) -> list[int]:
    """Durações em microssegundos (liga, desliga, ...) de um quadro NEC."""
    pattern = [9000, 4500]
    for byte in (address, address ^ 0xFF, command, command ^ 0xFF):
        for bit in range(8):
            pattern += [560, 1690 if byte >> bit & 1 else 560]
    pattern.append(560)
    return pattern
