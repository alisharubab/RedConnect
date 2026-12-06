"""Demand forecast (FR-1003): a deliberately simple model. Deterministic code, no LLM.

expected(day) = recent level x weekday factor. The band is a Poisson band around the expectation, because
demand is a small count per day: sqrt(expected) is the natural spread. It runs on SYNTHETIC history only, and
every screen that shows it says "Sample data" (CLAUDE.md rule 4).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from math import sqrt


@dataclass(frozen=True)
class ForecastDay:
    day: date
    expected: float
    low: float
    high: float


def weekday_factors(history: Sequence[float], last_day: date, weeks: int) -> list[float]:
    """Factor per weekday (Monday = 0): that weekday's mean demand over the mean of all days, over the last `weeks`."""
    window = list(history)[-weeks * 7:]
    if not window:
        return [1.0] * 7
    first_day = last_day - timedelta(days=len(window) - 1)
    sums, counts = [0.0] * 7, [0] * 7
    for i, v in enumerate(window):
        wd = (first_day + timedelta(days=i)).weekday()
        sums[wd] += v
        counts[wd] += 1
    overall = sum(window) / len(window)
    if overall <= 0:
        return [1.0] * 7
    return [(sums[d] / counts[d]) / overall if counts[d] else 1.0 for d in range(7)]


def forecast(
    history: Sequence[float], last_day: date, *, horizon: int, level_days: int, season_weeks: int, z: float,
) -> list[ForecastDay]:
    """`history` is daily demand, oldest first, ending on `last_day`. Returns the next `horizon` days."""
    hist = list(history)
    if not hist:
        return [ForecastDay(last_day + timedelta(days=i + 1), 0.0, 0.0, 0.0) for i in range(horizon)]
    recent = hist[-level_days:]
    level = sum(recent) / len(recent)
    factors = weekday_factors(hist, last_day, season_weeks)
    out: list[ForecastDay] = []
    for i in range(1, horizon + 1):
        day = last_day + timedelta(days=i)
        expected = level * factors[day.weekday()]
        spread = z * sqrt(expected)
        out.append(ForecastDay(day, round(expected, 2), round(max(0.0, expected - spread), 2), round(expected + spread, 2)))
    return out
