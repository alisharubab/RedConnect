"""Donor scoring (FR-302, TRD 8.2). Deterministic: the same inputs always give the same ranking.

score = 100 * (w_dist*S_dist + w_rel*S_rel + w_exact*S_exact + w_rest*S_rest + w_speed*S_speed)
Weights come from config/rules.yaml.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal

from app.config import Rules, ScoreWeights
from app.geo import haversine_km
from app.matching.compat import match_kind
from app.matching.eligibility import interval_days

REPLY_SPEED_SCALE_S = 300  # 5 minutes: the reply time at which S_speed drops to 0.5


@dataclass(frozen=True)
class DonorFacts:
    """Everything the matching code needs to know about a donor. Built from the ORM row, no I/O here."""

    id: str
    blood_group: str
    lat: float
    lng: float
    dob: date
    sex: str | None = None
    weight_band: str = "50_plus"
    status: str = "available"
    snooze_until: datetime | None = None
    deferred_until: date | None = None
    last_donation_date: date | None = None
    next_eligible_date: date | None = None
    offers_received: int = 0
    offers_replied: int = 0
    offers_accepted: int = 0
    showed_up: int = 0
    avg_reply_seconds: int | None = None


@dataclass(frozen=True)
class ScoreBreakdown:
    total: float  # 0 to 100, rounded to 2 decimals
    distance_km: float
    components: dict[str, float] = field(default_factory=dict)  # S_* values, each 0 to 1
    weighted: dict[str, float] = field(default_factory=dict)  # points each component adds to the total
    exact_kind: str = "other"


def _smoothed(hits: int, trials: int) -> float:
    return (hits + 1) / (trials + 2)


def weights_for(urgency: Literal["critical", "urgent", "planned"], rules: Rules) -> ScoreWeights:
    return rules.scoring.critical if urgency == "critical" else rules.scoring.normal


def score_donor(
    donor: DonorFacts,
    *,
    patient_group: str,
    target_lat: float,
    target_lng: float,
    radius_km: float,
    urgency: Literal["critical", "urgent", "planned"],
    today: date,
    rules: Rules,
) -> ScoreBreakdown:
    w = weights_for(urgency, rules)
    sc = rules.scoring
    d_km = haversine_km(donor.lat, donor.lng, target_lat, target_lng)

    s_dist = math.exp(-d_km / (radius_km / 2))
    has_history = donor.offers_received > 0
    s_rel = (
        0.5 * _smoothed(donor.offers_replied, donor.offers_received)
        + 0.5 * _smoothed(donor.showed_up, donor.offers_accepted)
        if has_history
        else sc.no_history_neutral
    )
    kind = match_kind(patient_group, donor.blood_group)
    s_exact = {"exact": 1.0, "same_abo": sc.exact_same_abo_other_rh, "other": sc.exact_other_compatible,
               "any": sc.exact_other_compatible}[kind]
    if donor.last_donation_date is None:
        s_rest = sc.no_history_neutral
    else:
        days = max(0, (today - donor.last_donation_date).days)
        s_rest = min(1.0, days / (2 * interval_days(donor.sex, rules)))
    s_speed = (
        sc.no_history_neutral
        if donor.avg_reply_seconds is None
        else 1 / (1 + donor.avg_reply_seconds / REPLY_SPEED_SCALE_S)
    )

    comps = {"dist": s_dist, "rel": s_rel, "exact": s_exact, "rest": s_rest, "speed": s_speed}
    weights = {"dist": w.dist, "rel": w.rel, "exact": w.exact, "rest": w.rest, "speed": w.speed}
    weighted = {k: round(100 * weights[k] * comps[k], 3) for k in comps}
    total = round(sum(weighted.values()), 2)
    return ScoreBreakdown(
        total=total,
        distance_km=round(d_km, 2),
        components={k: round(v, 4) for k, v in comps.items()},
        weighted=weighted,
        exact_kind=kind,
    )
