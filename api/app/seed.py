"""Synthetic seed data (FR-107, CLAUDE.md rule 4). Nothing here is a real person.

    python -m app.seed            # add data if the database has no donors
    python -m app.seed --reset    # wipe and re-seed

Donor phones use the +92300555xxxx block, which is reserved here for fake numbers. Every seeded donor and
request carries `is_synthetic=True`, and the UI labels them as sample data.
"""

from __future__ import annotations

import asyncio
import random
import sys
from datetime import date, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import auth, clock, db, models
from app.config import get_rules
from app.matching import eligibility
from app.services import reference
from app.services import requests as req_svc

SEED = 20261208
N_DONORS = 80
# rough ABO/Rh spread for Pakistan (B and O most common); synthetic, for a realistic demo only
GROUP_WEIGHTS = {"B+": 31, "O+": 26, "A+": 20, "AB+": 8, "B-": 4, "O-": 4, "A-": 4, "AB-": 3}
MALE = ["Ahmed", "Ali", "Bilal", "Hamza", "Usman", "Hassan", "Zain", "Faisal", "Imran", "Kamran", "Saad", "Omar",
        "Talha", "Junaid", "Adeel", "Waqas", "Arslan", "Danish", "Farhan", "Haris", "Khalid", "Naveed", "Rashid", "Tariq"]
FEMALE = ["Ayesha", "Fatima", "Hira", "Maryam", "Sana", "Zainab", "Amna", "Nimra", "Iqra", "Sidra", "Mahnoor",
          "Rabia", "Saba", "Noor", "Aleena", "Bushra", "Hina", "Komal", "Laiba", "Mehwish"]
FAMILY = ["Khan", "Malik", "Butt", "Qureshi", "Siddiqui", "Raza", "Chaudhry", "Abbasi", "Awan", "Mirza", "Shah",
          "Jan", "Baig", "Rana", "Gill", "Hashmi", "Naqvi", "Sheikh"]
SAMPLE_REQUESTS = [
    ("pims", "B+", 2, "urgent", "Surgery tomorrow morning"),
    ("shifa", "O+", 1, "critical", "Accident case"),
    ("holy-family", "A+", 3, "urgent", "Needed tomorrow"),
    ("cmh-rawalpindi", "O-", 1, "planned", "Scheduled transfusion"),
]


def _group(rng: random.Random) -> str:
    return rng.choices(list(GROUP_WEIGHTS), weights=list(GROUP_WEIGHTS.values()))[0]


def make_donors(rng: random.Random, today: date, n: int = N_DONORS) -> list[models.Donor]:
    rules = get_rules()
    areas = list(reference.load_areas())
    # a bit more weight on Islamabad sectors and Rawalpindi centre, where most hospitals are
    donors: list[models.Donor] = []
    for i in range(n):
        area = rng.choice(areas)
        sex = rng.choice(["male", "male", "female"])
        name = f"{rng.choice(MALE if sex == 'male' else FEMALE)} {rng.choice(FAMILY)}"
        age = rng.randint(19, 55)
        dob = today - timedelta(days=age * 365 + rng.randint(0, 364))
        last = None if rng.random() < 0.35 else today - timedelta(days=rng.choice([20, 45, 80, 100, 130, 200, 400, 700]))
        received = rng.choice([0, 0, 3, 5, 8, 12])
        replied = min(received, round(received * rng.uniform(0.4, 1.0)))
        accepted = round(replied * rng.uniform(0.3, 0.9))
        showed = round(accepted * rng.uniform(0.6, 1.0))
        donors.append(models.Donor(
            name=name, phone=f"+92300555{i:04d}", sex=sex, dob=dob, weight_band="50_plus", blood_group=_group(rng),
            lat=round(area.lat + rng.uniform(-0.008, 0.008), 6), lng=round(area.lng + rng.uniform(-0.008, 0.008), 6),
            area_label=area.name, city=area.city, last_donation_date=last,
            next_eligible_date=eligibility.next_eligible_date(last, sex, rules),
            status="available" if rng.random() < 0.9 else rng.choice(["unavailable", "snoozed"]),
            language=rng.choice(["en", "roman_ur", "ur"]), consent_share_phone=True, consent_at=clock.now(),
            offers_received=received, offers_replied=replied, offers_accepted=accepted, showed_up=showed,
            no_shows=accepted - showed, avg_reply_seconds=rng.randint(40, 900) if received else None,
            is_synthetic=True,
        ))
        d = donors[-1]
        if d.status == "snoozed":
            d.snooze_until = clock.now() + timedelta(days=rng.choice([3, 10, 20]))
    return donors


async def seed(session: AsyncSession, *, reset: bool = False) -> dict[str, int]:
    rng = random.Random(SEED)
    if reset:
        for model in (models.Flag, models.RequestEvent, models.Offer, models.Request, models.Draft, models.DemandHistory,
                      models.Donor):
            await session.execute(delete(model).where(model.is_synthetic.is_(True)) if hasattr(model, "is_synthetic")
                                  else delete(model))
        await session.flush()
    await reference.sync_hospitals(session)
    await auth.ensure_admin(session)
    existing = await session.scalar(select(func.count()).select_from(models.Donor).where(models.Donor.is_synthetic.is_(True)))
    if existing:
        await session.commit()
        return {"donors": 0, "requests": 0, "skipped": existing}

    today = clock.today()
    donors = make_donors(rng, today)
    session.add_all(donors)

    now = clock.now()
    n_requests = 0
    for slug, group, units, urgency, reason in SAMPLE_REQUESTS:
        h = await reference.hospital_row(session, slug)
        if h is None:
            continue
        rules = get_rules()
        r = models.Request(
            code=req_svc.new_code(), source_channel="web", raw_text="[sample request]", language="en",
            blood_group=group, units_needed=units, units_covered=rng.randint(0, units - 1) if units > 1 else 0,
            hospital_id=h.id, lat=h.lat, lng=h.lng, urgency=urgency, urgency_reason=reason,
            needed_by=now + timedelta(hours={"critical": 3, "urgent": 20, "planned": 72}[urgency]),
            status="open", radius_km=rules.waves[urgency][0].radius_km, wave=1, is_synthetic=True,
            confirmed_at=now - timedelta(minutes=rng.randint(4, 90)),
        )
        session.add(r)
        await session.flush()
        req_svc.add_event(session, r.id, "system", "request_confirmed", "Sample request for the demo board.")
        n_requests += 1

    for day in range(90):  # synthetic demand history for the forecast chart (labelled sample data)
        d = today - timedelta(days=day + 1)
        for area in rng.sample(["PIMS", "Holy Family", "Shifa", "CMH", "Benazir Bhutto"], k=3):
            session.add(models.DemandHistory(date=d, area=area, blood_group=_group(rng), units=rng.randint(1, 4)))

    await session.commit()
    return {"donors": len(donors), "requests": n_requests, "skipped": 0}


async def _main() -> None:
    db.init_engine()
    await db.create_all()
    async with db.session_factory()() as session:
        result = await seed(session, reset="--reset" in sys.argv)
    print(f"seed: {result}")
    await db.get_engine().dispose()


if __name__ == "__main__":
    asyncio.run(_main())
