"""Database side of matching: load candidates (bounding-box pre-filter), build DonorFacts, call the engine."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import clock, models
from app.config import Rules, get_rules
from app.geo import bounding_box
from app.matching.compat import compatible_donors
from app.matching.engine import MatchContext, RankedDonor, rank_candidates
from app.matching.score import DonorFacts


def facts_of(d: models.Donor) -> DonorFacts:
    return DonorFacts(
        id=d.id, blood_group=d.blood_group, lat=d.lat, lng=d.lng, dob=d.dob, sex=d.sex,
        weight_band=d.weight_band, status=d.status, snooze_until=d.snooze_until, deferred_until=d.deferred_until,
        last_donation_date=d.last_donation_date, next_eligible_date=d.next_eligible_date,
        offers_received=d.offers_received, offers_replied=d.offers_replied, offers_accepted=d.offers_accepted,
        showed_up=d.showed_up, avg_reply_seconds=d.avg_reply_seconds,
    )


def widest_radius_km(urgency: str, rules: Rules) -> float:
    return max(step.radius_km for step in rules.waves[urgency])


def wave_for_distance(distance_km: float, urgency: str, rules: Rules) -> int | None:
    """Which wave would reach a donor this far away (1-based), or None if beyond the last wave."""
    for i, step in enumerate(rules.waves[urgency], start=1):
        if distance_km <= step.radius_km:
            return i
    return None


def eligibility_day(request: models.Request, now: datetime) -> date:
    """BR-02: Critical requests check eligibility today; others on the needed-by date."""
    if request.urgency != "critical" and request.needed_by is not None:
        return request.needed_by.astimezone(now.tzinfo).date()
    return now.date()


async def rank_for_request(
    session: AsyncSession, request: models.Request, *, rules: Rules | None = None, limit: int | None = None,
    radius_km: float | None = None,
) -> list[tuple[RankedDonor, models.Donor]]:
    """Ranked donors for a request, widest wave radius unless `radius_km` is given. Pure read."""
    rules = rules or get_rules()
    if request.lat is None or request.lng is None:
        return []
    radius = radius_km or widest_radius_km(request.urgency, rules)
    now = clock.now()
    south, north, west, east = bounding_box(request.lat, request.lng, radius)
    groups = sorted(compatible_donors(request.blood_group, request.component))
    stmt = select(models.Donor).where(
        models.Donor.deleted_at.is_(None),
        models.Donor.blood_group.in_(groups),
        models.Donor.lat.between(south, north),
        models.Donor.lng.between(west, east),
    )
    donors = {d.id: d for d in (await session.scalars(stmt)).all()}
    if not donors:
        return []

    excluded = frozenset(
        (await session.scalars(
            select(models.Offer.donor_id).where(
                models.Offer.request_id == request.id,
                models.Offer.status.in_(["sent", "accepted", "declined", "expired", "excluded", "donated", "no_show", "undeliverable"]),
            )
        )).all()
    )
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_counts = dict(
        (await session.execute(
            select(models.Offer.donor_id, func.count()).where(
                models.Offer.sent_at >= start_of_day, models.Offer.sent_at < start_of_day + timedelta(days=1),
                models.Offer.donor_id.in_(list(donors)),
            ).group_by(models.Offer.donor_id)
        )).all()
    )
    ctx = MatchContext(
        patient_group=request.blood_group, component=request.component,
        target_lat=request.lat, target_lng=request.lng, radius_km=radius,
        urgency=request.urgency,  # type: ignore[arg-type]
        today=eligibility_day(request, now), now=now, excluded_ids=excluded, offers_today=today_counts,
    )
    ranked = rank_candidates([facts_of(d) for d in donors.values()], ctx, rules, limit=limit)
    return [(r, donors[r.donor.id]) for r in ranked]
