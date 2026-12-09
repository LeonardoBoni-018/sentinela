import subprocess
from datetime import datetime

import pytest

from sentinela.sensors import termux
from sentinela.sensors.monitor import SensorMonitor
from sentinela.sensors.termux import BatteryStatus, parse_battery
from sentinela.storage.db import Repository


def test_parse_battery() -> None:
    b = parse_battery(
        {"percentage": 87, "temperature": 31.2, "plugged": "PLUGGED_AC", "status": "CHARGING"}
    )
    assert b.plugged and b.percentage == 87.0


def test_detecta_queda_e_retorno_de_energia(repo: Repository) -> None:
    states = iter([True, False, True])
    monitor = SensorMonitor(repo, reader=lambda: BatteryStatus(80, 30, next(states), "X"))
    t = datetime(2026, 12, 1, 22, 15)
    assert monitor.collect(t) == []
    assert "Energia caiu" in monitor.collect(t)[0]
    assert "Energia voltou" in monitor.collect(t)[0]
    assert repo.latest_readings()["power"][0] == 1.0


def test_fora_do_celular_nao_grava(repo: Repository) -> None:
    assert SensorMonitor(repo, reader=lambda: None).collect() == []
    assert repo.latest_readings() == {}


@pytest.mark.parametrize(
    "error",
    [
        subprocess.TimeoutExpired("termux-battery-status", 15),
        subprocess.CalledProcessError(1, "termux-battery-status"),
        OSError("sem o comando"),
        ValueError("resposta que não é JSON"),
        KeyError("percentage"),
    ],
)
def test_falha_na_leitura_da_bateria_vira_none(
    monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    def fail(cmd: list[str], timeout: float = 15) -> None:
        raise error

    monkeypatch.setattr(termux, "is_termux", lambda: True)
    monkeypatch.setattr(termux, "_run_json", fail)
    assert termux.read_battery() is None
