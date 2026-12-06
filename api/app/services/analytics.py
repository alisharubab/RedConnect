"""Database side of analytics (FR-1001 to 1004). Reads only; every number comes from our own tables.

Donor and request rows that are synthetic make the whole payload carry `sample: true`, and the UI says so.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from statistics import median
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import clock, models
from app.analytics import shortage
from app.analytics.forecast import forecast
from app.config import Rules, get_rules
from app.geo import haversine_km
from app.matching import eligibility
from app.matching.compat import GROUPS
from app.services import reference
from app.services import requests as req_svc
from app.services.matching import facts_of

ACCEPTED = ("accepted", "donated", "no_show")


def _minutes(a: Any, b: Any) -> float | None:
    return round((b - a).total_seconds() / 60, 1) if a is not None and b is not None and b >= a else None


def _med(xs: list[float]) -> float | None:
    return round(median(xs), 1) if xs else None


async def overview(session: AsyncSession, rules: Rules | None = None) -> dict[str, Any]:
    rules = rules or get_rules()
    a = rules.analytics
    now = clock.now()
    today = clock.today()
    since = now - timedelta(days=a.window_days)

    donors = (await session.scalars(select(models.Donor).where(models.Donor.deleted_at.is_(None)))).all()
    areas = reference.load_areas()
    requests = (await session.scalars(select(models.Request))).all()
    offers = (await session.scalars(select(models.Offer).where(models.Offer.sent_at.is_not(None)))).all()
    covered_events = {
        e.request_id: e.ts for e in (await session.scalars(
            select(models.RequestEvent).where(models.RequestEvent.type == "bags_covered").order_by(models.RequestEvent.ts))).all()
    }

    # ---- supply: who could be asked today (the same eligibility code the matcher uses)
    available = {d.id for d in donors if eligibility.check(facts_of(d), today, rules, now).ok}
    zone_of_donor = {d.id: shortage.zone_of(d.area_label or "", d.city or "") for d in donors}
    zone_city = {zone_of_donor[d.id]: d.city or "Islamabad" for d in donors}

    # ---- demand: units requested in the window, placed in the nearest donor zone by hospital location
    def zone_for(r: models.Request) -> tuple[str, str] | None:
        if r.lat is None or r.lng is None or not areas:
            return None
        nearest = min(areas, key=lambda ar: haversine_km(r.lat, r.lng, ar.lat, ar.lng))
        return shortage.zone_of(nearest.name, nearest.city), nearest.city

    recent = [r for r in requests if r.confirmed_at is not None and r.confirmed_at >= since and r.status != "cancelled"]
    units_by_group: dict[str, int] = defaultdict(int)
    units_by_cell: dict[tuple[str, str], int] = defaultdict(int)
    for r in recent:
        units_by_group[r.blood_group] += r.units_needed
        placed = zone_for(r)
        if placed:
            units_by_cell[(placed[0], r.blood_group)] += r.units_needed
            zone_city.setdefault(placed[0], placed[1])

    # ---- donors by group and by area
    by_group = [
        {"group": g, "total": sum(1 for d in donors if d.blood_group == g),
         "available": sum(1 for d in donors if d.blood_group == g and d.id in available)}
        for g in GROUPS
    ]
    area_total: dict[str, int] = defaultdict(int)
    area_avail: dict[str, int] = defaultdict(int)
    for d in donors:
        area_total[zone_of_donor[d.id]] += 1
        area_avail[zone_of_donor[d.id]] += d.id in available
    by_area = sorted(({"area": z, "total": area_total[z], "available": area_avail[z]} for z in area_total),
                     key=lambda x: -x["total"])

    # ---- supply versus demand per group
    supply_demand = [{"group": r["group"], "available": r["available"], "units_requested": units_by_group.get(r["group"], 0)}
                     for r in by_group]

    # ---- shortage grid
    zones = sorted(zone_city, key=lambda z: (zone_city[z] != "Islamabad", z))
    cells: list[shortage.Cell] = []
    for z in zones:
        for g in GROUPS:
            n = sum(1 for d in donors if zone_of_donor[d.id] == z and d.blood_group == g and d.id in available)
            units = units_by_cell.get((z, g), 0)
            cells.append(shortage.Cell(z, zone_city[z], g, n, units, shortage.target_for(units, a.min_bench, a.donors_per_unit)))
    grid = [{"area": c.area, "city": c.city, "group": c.group, "donors": c.donors, "units": c.units, "target": c.target,
             "scarcity": c.scarcity, "level": shortage.scarcity_level(c.scarcity)} for c in cells]

    # ---- request timings and acceptance
    first_accept: dict[str, Any] = {}
    for o in offers:
        if o.status in ACCEPTED and o.responded_at is not None:
            cur = first_accept.get(o.request_id)
            first_accept[o.request_id] = o.responded_at if cur is None else min(cur, o.responded_at)
    to_accept, covered_rows = [], []
    for r in requests:
        m = _minutes(r.confirmed_at, first_accept.get(r.id))
        if m is not None:
            to_accept.append(m)
        c = _minutes(r.confirmed_at, covered_events.get(r.id))
        if c is not None:
            covered_rows.append({"code": r.code, "urgency": r.urgency, "minutes": c})
    sent = [o for o in offers if o.status != "undeliverable"]
    accepted = [o for o in sent if o.status in ACCEPTED]

    open_n = sum(1 for r in requests if r.status in (*req_svc.OPEN_STATES, "covered"))
    covered_today = sum(1 for ts in covered_events.values() if ts.astimezone(now.tzinfo).date() == today)

    return {
        "as_of": now, "window_days": a.window_days,
        "sample": any(d.is_synthetic for d in donors) or any(r.is_synthetic for r in requests),
        "headline": {
            "open_requests": open_n, "covered_today": covered_today,
            "median_first_accept_min": _med(to_accept), "median_covered_min": _med([x["minutes"] for x in covered_rows]),
            "offers_sent": len(sent), "acceptance_rate": round(len(accepted) / len(sent), 2) if sent else None,
            "donors": len(donors), "donors_available": len(available),
        },
        "donors_by_group": by_group, "donors_by_area": by_area, "supply_demand": supply_demand,
        "grid": {"areas": zones, "groups": list(GROUPS), "cells": grid},
        "time_to_covered": {
            "points": covered_rows,
            "median_by_urgency": {u: _med([x["minutes"] for x in covered_rows if x["urgency"] == u])
                                  for u in ("critical", "urgent", "planned")},
        },
        "recommendations": shortage.recommendations(cells, a.recommendations),
    }


async def demand_forecast(session: AsyncSession, group: str | None, area: str | None, rules: Rules | None = None) -> dict[str, Any]:
    """FR-1003. `group` None means all groups; `area` None means all hospitals. Always labelled sample data."""
    rules = rules or get_rules()
    f = rules.analytics.forecast
    today = clock.today()
    rows = (await session.scalars(select(models.DemandHistory))).all()
    hospitals = sorted({r.area for r in rows})
    last_day = today - timedelta(days=1)
    start = last_day - timedelta(days=f.history_days - 1)

    def daily(g: str | None) -> list[float]:
        per_day: dict[Any, float] = defaultdict(float)
        for r in rows:
            if (g is None or r.blood_group == g) and (area is None or r.area == area):
                per_day[r.date] += r.units
        return [per_day.get(start + timedelta(days=i), 0.0) for i in range(f.history_days)]

    def run(series: list[float]) -> list[Any]:
        return forecast(series, last_day, horizon=f.horizon_days, level_days=f.level_days,
                        season_weeks=f.season_weeks, z=f.band_z)

    series = daily(group)
    days = run(series) if rows else []
    per_group = [{"group": g, "expected": round(sum(x.expected for x in run(daily(g))), 1)} for g in GROUPS] if rows else []
    return {
        "sample": True, "label": "Sample data. Synthetic history, not real demand.",
        "group": group, "area": area, "hospitals": hospitals,
        "history": [{"date": (start + timedelta(days=i)).isoformat(), "units": v}
                    for i, v in enumerate(series)][-f.level_days:],
        "forecast": [{"date": d.day.isoformat(), "expected": d.expected, "low": d.low, "high": d.high} for d in days],
        "expected_total": round(sum(d.expected for d in days), 1),
        "per_group": per_group,
    }
