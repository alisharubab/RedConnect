"""Synthetic demand history for the forecast chart (FR-1003). Nothing here is real demand (CLAUDE.md rule 4).

Daily units per hospital and blood group are Poisson draws around a mean built from the weekday pattern, the
hospital's share, the group's share and a small trend. Seeded, so a re-seed gives the same history.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from math import exp

from app import models
from app.config import Rules, get_rules


def _poisson(rng: random.Random, lam: float) -> int:
    limit, k, p = exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def make_history(today: date, rules: Rules | None = None) -> list[models.DemandHistory]:
    rules = rules or get_rules()
    a = rules.analytics
    s = a.sample
    rng = random.Random(s.seed)
    group_total = sum(s.groups.values())
    hospital_total = sum(s.hospitals.values())
    rows: list[models.DemandHistory] = []
    days = a.forecast.history_days
    for back in range(days, 0, -1):
        d = today - timedelta(days=back)
        base = s.units_per_day * s.weekday[d.weekday()] * (1 + s.trend_per_day * (days - back))
        for hospital, hs in s.hospitals.items():
            for group, gs in s.groups.items():
                units = _poisson(rng, base * hs / hospital_total * gs / group_total)
                if units:
                    rows.append(models.DemandHistory(date=d, area=hospital, blood_group=group, units=units))
    return rows
