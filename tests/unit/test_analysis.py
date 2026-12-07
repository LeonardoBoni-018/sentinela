from datetime import datetime, timedelta

import pytest

from sentinela.prices.analysis import analyze
from sentinela.prices.models import PricePoint

NOW = datetime(2026, 11, 28, 12, 0)


def series(prices_by_days_ago: list[tuple[int, float]]) -> list[PricePoint]:
    return [PricePoint(1, p, NOW - timedelta(days=d)) for d, p in prices_by_days_ago]


def test_sem_historico_nao_alerta() -> None:
    v = analyze([], 100.0, now=NOW)
    assert not v.should_alert
    assert v.average is None


def test_preco_alvo_atingido() -> None:
    v = analyze([], 90.0, target=95.0, now=NOW)
    assert v.hit_target and v.should_alert


def test_queda_real_detectada() -> None:
    hist = series([(d, 100.0) for d in range(20, 0, -1)])
    v = analyze(hist, 85.0, now=NOW)
    assert v.is_real_drop
    assert not v.is_fake_promo


def test_promocao_falsa_detectada() -> None:
    # preço normal ~100, subiu para 130 na última semana e "caiu" para 99
    hist = series([(d, 100.0) for d in range(25, 8, -1)] + [(5, 130.0), (3, 130.0)])
    v = analyze(hist, 99.0, now=NOW)
    assert v.is_fake_promo
    assert not v.is_real_drop
    assert "suspeita" in v.reasons[0]


@pytest.mark.parametrize("current", [98.0, 100.0, 103.0])
def test_variacao_pequena_nao_alerta(current: float) -> None:
    hist = series([(d, 100.0) for d in range(20, 0, -1)])
    assert not analyze(hist, current, now=NOW).should_alert


def test_ignora_pontos_fora_da_janela() -> None:
    hist = series([(60, 500.0), (10, 100.0)])
    v = analyze(hist, 100.0, now=NOW)
    assert v.average == 100.0
