"""Plain-language reason for a ranked donor (FR-303, TRD 8.3).

Built from the score components with fixed phrase templates (English and Roman Urdu).
No LLM is involved, so the reason can never claim something the numbers do not say.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from app.matching.score import DonorFacts, ScoreBreakdown

Lang = Literal["en", "roman_ur"]
TOP_N = 3


def _months_ago(last: date, today: date) -> tuple[str, int]:
    days = max(0, (today - last).days)
    if days < 60:
        return "days", days
    return "months", round(days / 30.4)


def _phrase(key: str, donor: DonorFacts, bd: ScoreBreakdown, today: date, lang: Lang) -> str:
    ur = lang == "roman_ur"
    if key == "dist":
        return f"{bd.distance_km:.1f} km door" if ur else f"{bd.distance_km:.1f} km away"
    if key == "rel":
        if donor.offers_received == 0:
            return "naya donor, abhi tak koi history nahi" if ur else "new donor, no history yet"
        n, r = donor.offers_received, donor.offers_replied
        return f"{n} mein se {r} requests ka jawab diya" if ur else f"replied to {r} of {n} past requests"
    if key == "exact":
        if bd.exact_kind == "exact":
            return "bilkul same group" if ur else "exact group match"
        if bd.exact_kind == "same_abo":
            return "same ABO group" if ur else "same ABO group, other Rh"
        if bd.exact_kind == "any":
            return "koi bhi group chalega" if ur else "any group accepted"
        return "compatible group" if ur else "compatible group"
    if key == "rest":
        if donor.last_donation_date is None:
            return "pehle kabhi donate nahi kiya" if ur else "has not donated before"
        unit, n = _months_ago(donor.last_donation_date, today)
        if unit == "days":
            return f"aakhri donation {n} din pehle" if ur else f"last donated {n} days ago"
        return f"aakhri donation {n} mahine pehle" if ur else f"last donated {n} months ago"
    if key == "speed":
        if donor.avg_reply_seconds is None:
            return ""  # already said "new donor, no history yet" under reliability; do not repeat it
        mins = max(1, round(donor.avg_reply_seconds / 60))
        return f"aam tor par {mins} minute mein jawab deta hai" if ur else f"usually replies within {mins} min"
    raise KeyError(key)


def reason(donor: DonorFacts, bd: ScoreBreakdown, today: date, lang: Lang = "en") -> str:
    """Top components by weighted contribution, ties broken by a fixed order so output is stable."""
    order = ["dist", "rel", "exact", "speed", "rest"]
    ranked = sorted(order, key=lambda k: (-bd.weighted[k], order.index(k)))
    phrases = [p for p in (_phrase(k, donor, bd, today, lang) for k in ranked) if p][:TOP_N]
    text = ", ".join(phrases)
    return text[:1].upper() + text[1:]
