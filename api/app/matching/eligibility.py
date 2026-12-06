"""Donor eligibility (BR-02, BR-03). Pure functions, boundary-tested.

Wording rule (CLAUDE.md rule 6): this is a pre-check. The blood bank decides. Hemoglobin is never
self-reported; the blood bank tests it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Protocol

from app.config import Rules

PRECHECK_NOTE = "This is a pre-check. The blood bank makes the final decision."

WEIGHT_UNDER = "under_50"
WEIGHT_OK = "50_plus"


class DonorLike(Protocol):
    dob: date
    sex: str | None
    weight_band: str
    status: str
    snooze_until: datetime | None
    deferred_until: date | None
    last_donation_date: date | None
    next_eligible_date: date | None


@dataclass(frozen=True)
class EligibilityResult:
    ok: bool
    reason: str | None = None  # too_young, too_old, underweight, cooldown, snoozed, unavailable, deferred
    eligible_on: date | None = None  # when they may come back, if that is a date


def age_on(dob: date, today: date) -> int:
    years = today.year - dob.year
    if (today.month, today.day) < (dob.month, dob.day):
        years -= 1
    return years


def _add_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:  # 29 Feb
        return d.replace(year=d.year + years, day=28)


def interval_days(sex: str | None, rules: Rules) -> int:
    table = rules.eligibility.interval_days
    return table.get(sex or "unknown", table["unknown"])


def next_eligible_date(last_donation: date | None, sex: str | None, rules: Rules) -> date | None:
    """BR-03: last donation plus the interval for the donor's sex. None means no cooldown applies."""
    if last_donation is None:
        return None
    return last_donation + timedelta(days=interval_days(sex, rules))


def check_registration(dob: date, weight_band: str, today: date, rules: Rules) -> EligibilityResult:
    """FR-101: block registration when under 18, over 60 or under 50 kg, with a clear reason."""
    age = age_on(dob, today)
    if age < rules.eligibility.min_age:
        return EligibilityResult(False, "too_young", _add_years(dob, rules.eligibility.min_age))
    if age > rules.eligibility.max_age:
        return EligibilityResult(False, "too_old")
    if weight_band == WEIGHT_UNDER:
        return EligibilityResult(False, "underweight")
    return EligibilityResult(True)


def check(donor: DonorLike, today: date, rules: Rules, now: datetime | None = None) -> EligibilityResult:
    """Full eligibility on `today` (for Critical) or on the request's needed-by date (otherwise)."""
    base = check_registration(donor.dob, donor.weight_band, today, rules)
    if not base.ok:
        return base

    if donor.deferred_until and today < donor.deferred_until:
        return EligibilityResult(False, "deferred", donor.deferred_until)

    nxt = donor.next_eligible_date or next_eligible_date(donor.last_donation_date, donor.sex, rules)
    if nxt and today < nxt:  # BR-02: today >= next_eligible_date
        return EligibilityResult(False, "cooldown", nxt)

    if donor.status == "unavailable":
        return EligibilityResult(False, "unavailable")
    if donor.status == "snoozed":
        if donor.snooze_until is not None:
            moment = now or datetime.combine(today, datetime.min.time(), tzinfo=donor.snooze_until.tzinfo)
            if moment < donor.snooze_until:
                return EligibilityResult(False, "snoozed", donor.snooze_until.date())
        # snooze ended (or no end recorded): treat as available; a scheduler flips the status back
    return EligibilityResult(True)


# Plain-language messages for the UI. Short, no diagnosis.
_MESSAGES = {
    "too_young": "You can register again when you turn {n}.",
    "too_old": "Donors register up to age {n}. Thank you for thinking of it.",
    "underweight": "Donors need to weigh {n} kg or more.",
    "cooldown": "You can donate again from {date}.",
    "snoozed": "You are paused until {date}.",
    "unavailable": "You are marked as not available.",
    "deferred": "Please wait until {date}. The blood bank can explain.",
}


def message(result: EligibilityResult, rules: Rules) -> str:
    if result.ok:
        return "You are eligible now. " + PRECHECK_NOTE
    template = _MESSAGES[result.reason or "unavailable"]
    n = {
        "too_young": rules.eligibility.min_age,
        "too_old": rules.eligibility.max_age,
        "underweight": rules.eligibility.min_weight_kg,
    }.get(result.reason or "", "")
    when = f"{result.eligible_on:%d %b}".lstrip("0") if result.eligible_on else ""
    return template.format(n=n, date=when)
