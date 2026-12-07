"""Donor registration and profile (FR-101, 103, 104, 105)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import clock, models
from app.config import get_rules
from app.matching import eligibility
from app.privacy import normalize_phone
from app.services import reference

VALID_GROUPS = {"A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "Unknown"}


class RegistrationError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class NewDonor:
    name: str
    phone: str
    blood_group: str
    sex: str
    dob: date
    weight_band: str
    consent: bool
    area_id: str | None = None
    lat: float | None = None
    lng: float | None = None
    last_donation_date: date | None = None
    language: str = "en"


async def register(session: AsyncSession, data: NewDonor, *, synthetic: bool = False) -> models.Donor:
    rules = get_rules()
    today = clock.today()
    if not data.consent:
        raise RegistrationError("consent_required", "Please tick the consent box so we can contact you for requests.")
    phone = normalize_phone(data.phone)
    if phone is None:
        raise RegistrationError("bad_phone", "Enter a Pakistani mobile number, for example 0300 1234567.")
    if data.blood_group not in VALID_GROUPS:
        raise RegistrationError("bad_group", "Choose your blood group.")
    result = eligibility.check_registration(data.dob, data.weight_band, today, rules)
    if not result.ok:
        raise RegistrationError(result.reason or "ineligible", eligibility.message(result, rules))
    if data.last_donation_date and data.last_donation_date > today:
        raise RegistrationError("bad_date", "The last donation date cannot be in the future.")

    lat, lng, label, city = data.lat, data.lng, None, None
    if data.area_id:
        area = reference.find_area(data.area_id)
        if area is None:
            raise RegistrationError("bad_area", "Choose your area from the list or drop a pin on the map.")
        lat, lng, label, city = area.lat, area.lng, area.name, area.city
    if lat is None or lng is None:
        raise RegistrationError("area_required", "Choose your area from the list or drop a pin on the map.")

    if await session.scalar(select(models.Donor.id).where(models.Donor.phone == phone, models.Donor.deleted_at.is_(None))):
        raise RegistrationError("already_registered", "This number is already registered.")

    donor = models.Donor(
        name=data.name.strip(), phone=phone, sex=data.sex, dob=data.dob, weight_band=data.weight_band,
        blood_group=data.blood_group, lat=lat, lng=lng, area_label=label, city=city,
        last_donation_date=data.last_donation_date,
        next_eligible_date=eligibility.next_eligible_date(data.last_donation_date, data.sex, rules),
        language=data.language, consent_share_phone=True, consent_at=clock.now(), is_synthetic=synthetic,
    )
    session.add(donor)
    await session.flush()
    return donor


def eligibility_view(donor: models.Donor) -> dict[str, object]:
    """Status and countdown for the profile page. Pre-check wording only."""
    rules = get_rules()
    now = clock.now()
    res = eligibility.check(donor, now.date(), rules, now=now)
    days = (res.eligible_on - now.date()).days if res.eligible_on else None
    return {
        "eligible": res.ok, "reason": res.reason, "eligible_on": res.eligible_on, "days_left": days,
        "message": eligibility.message(res, rules), "note": eligibility.PRECHECK_NOTE,
    }


def snooze_until(days: int):  # noqa: ANN201
    return clock.now() + timedelta(days=days)
