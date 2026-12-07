"""Regras de análise de preço: queda real, preço-alvo e detecção de "promoção falsa"."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from statistics import mean

from sentinela.prices.models import PricePoint

DROP_THRESHOLD = 0.10  # queda de 10% abaixo da média = alerta
FAKE_PROMO_INFLATION = 0.15  # subida de 15% antes da "promoção" = suspeita


@dataclass(frozen=True)
class Verdict:
    current: float
    average: float | None
    minimum: float | None
    hit_target: bool = False
    is_real_drop: bool = False
    is_fake_promo: bool = False
    reasons: list[str] = field(default_factory=list)

    @property
    def should_alert(self) -> bool:
        return self.hit_target or self.is_real_drop or self.is_fake_promo


def analyze(
    history: list[PricePoint],
    current: float,
    *,
    target: float | None = None,
    now: datetime | None = None,
    window_days: int = 30,
) -> Verdict:
    """Compara o preço atual com o histórico da janela informada.

    Promoção falsa: o preço subiu >= FAKE_PROMO_INFLATION acima da média antiga
    nos últimos 7 dias e agora "caiu" para um valor que não fica abaixo dessa média.
    """
    now = now or datetime.now()
    window = [p for p in history if p.checked_at >= now - timedelta(days=window_days)]
    prices = [p.price for p in window]
    reasons: list[str] = []

    hit_target = target is not None and current <= target
    if hit_target:
        reasons.append(f"Atingiu o preço-alvo (R$ {target:.2f}).")

    if not prices:
        return Verdict(current, None, None, hit_target=hit_target, reasons=reasons)

    avg, low = mean(prices), min(prices)

    recent_cut = now - timedelta(days=7)
    old = [p.price for p in window if p.checked_at < recent_cut]
    recent = [p.price for p in window if p.checked_at >= recent_cut]
    baseline = mean(old) if old else avg

    is_fake = (
        bool(old and recent)
        and max(recent) >= baseline * (1 + FAKE_PROMO_INFLATION)
        and current < max(recent)
        and current >= baseline * (1 - DROP_THRESHOLD / 2)
    )
    if is_fake:
        reasons.append(
            f"Promoção suspeita: subiu para R$ {max(recent):.2f} antes de 'cair'; "
            f"o preço normal era ~R$ {baseline:.2f}."
        )

    is_drop = not is_fake and current <= baseline * (1 - DROP_THRESHOLD)
    if is_drop:
        pct = (1 - current / baseline) * 100
        reasons.append(f"Queda real de {pct:.0f}% em relação à média (R$ {baseline:.2f}).")

    return Verdict(
        current,
        avg,
        low,
        hit_target=hit_target,
        is_real_drop=is_drop,
        is_fake_promo=is_fake,
        reasons=reasons,
    )
