"""Candidate selection: hard filters (FR-301), then scoring and ranking (FR-302 to 304).

Pure over DonorFacts so it is fully unit-testable. The service layer loads donors from the database
(with a bounding-box pre-filter), builds DonorFacts and calls `rank_candidates`.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

from app.config import Rules
from app.geo import haversine_km
from app.matching import eligibility
from app.matching.compat import compatible_donors
from app.matching.explain import reason as explain_reason
from app.matching.score import DonorFacts, ScoreBreakdown, score_donor

Urgency = Literal["critical", "urgent", "planned"]


@dataclass(frozen=True)
class MatchContext:
    patient_group: str
    component: str
    target_lat: float
    target_lng: float
    radius_km: float
    urgency: Urgency
    today: date  # eligibility is checked on this date (today for Critical, needed-by date otherwise)
    now: datetime
    excluded_ids: frozenset[str] = frozenset()  # already offered, declined, expired or manually excluded
    offers_today: Mapping[str, int] | None = None  # offers each donor already received today (BR-09)


@dataclass(frozen=True)
class RankedDonor:
    donor: DonorFacts
    breakdown: ScoreBreakdown
    reason: str


def daily_limit(urgency: Urgency, rules: Rules) -> int:
    base = rules.offers.max_per_donor_per_day
    return base + (rules.offers.critical_extra_per_day if urgency == "critical" else 0)


def passes_hard_filters(donor: DonorFacts, ctx: MatchContext, rules: Rules) -> bool:
    if donor.id in ctx.excluded_ids:
        return False
    if donor.blood_group not in compatible_donors(ctx.patient_group, ctx.component):
        return False
    if not eligibility.check(donor, ctx.today, rules, now=ctx.now).ok:
        return False
    if haversine_km(donor.lat, donor.lng, ctx.target_lat, ctx.target_lng) > ctx.radius_km:
        return False
    if ctx.offers_today is not None and ctx.offers_today.get(donor.id, 0) >= daily_limit(ctx.urgency, rules):
        return False
    return True


def rank_candidates(
    donors: Iterable[DonorFacts], ctx: MatchContext, rules: Rules, limit: int | None = None
) -> list[RankedDonor]:
    ranked: list[RankedDonor] = []
    for d in donors:
        if not passes_hard_filters(d, ctx, rules):
            continue
        bd = score_donor(
            d,
            patient_group=ctx.patient_group,
            target_lat=ctx.target_lat,
            target_lng=ctx.target_lng,
            radius_km=ctx.radius_km,
            urgency=ctx.urgency,
            today=ctx.today,
            rules=rules,
        )
        ranked.append(RankedDonor(d, bd, explain_reason(d, bd, ctx.today)))
    # total desc, then nearer, then id: a total order so ranking is identical on every run
    ranked.sort(key=lambda r: (-r.breakdown.total, r.breakdown.distance_km, r.donor.id))
    return ranked[:limit] if limit is not None else ranked
