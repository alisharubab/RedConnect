"""Reference data: hospitals (database mirror of data/hospitals.json) and the area list for the donor form."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import models
from app.config import DATA_DIR
from app.hospitals.index import get_index


@dataclass(frozen=True)
class Area:
    id: str
    name: str
    city: str
    lat: float
    lng: float


@lru_cache
def load_areas(path: str | None = None) -> tuple[Area, ...]:
    raw = json.loads(Path(path or DATA_DIR / "areas.json").read_text(encoding="utf-8"))["areas"]
    return tuple(Area(a["id"], a["name"], a["city"], a["lat"], a["lng"]) for a in raw)


def find_area(area_id: str) -> Area | None:
    return next((a for a in load_areas() if a.id == area_id), None)


def city_centre(city: str | None) -> tuple[float, float, str]:
    """Mean of the hospitals in a city: the fallback location for a request whose hospital is not listed."""
    idx = get_index()
    hs = idx.by_city(city) if city else []
    if not hs:
        hs = idx.hospitals
        city = "Islamabad"
    return sum(h.lat for h in hs) / len(hs), sum(h.lng for h in hs) / len(hs), city or "Islamabad"


async def sync_hospitals(session: AsyncSession) -> int:
    """Upsert data/hospitals.json into the hospitals table. Returns the number of rows touched."""
    existing = {h.slug: h for h in (await session.scalars(select(models.Hospital))).all()}
    n = 0
    for h in get_index().hospitals:
        row = existing.get(h.id) or models.Hospital(slug=h.id)
        row.name, row.short_name, row.aliases = h.name, h.short_name, list(h.aliases)
        row.area, row.city, row.lat, row.lng = h.area, h.city, h.lat, h.lng
        row.type, row.tier, row.verified, row.replacement_policy = h.type, h.tier, h.verified, h.replacement_policy
        if h.id not in existing:
            session.add(row)
        n += 1
    await session.flush()
    return n


async def hospital_row(session: AsyncSession, slug: str) -> models.Hospital | None:
    return await session.scalar(select(models.Hospital).where(models.Hospital.slug == slug))
