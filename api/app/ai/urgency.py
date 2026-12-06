"""Urgency level and the one-sentence reason (BR-05, FR-207). Deterministic code.

The AI may propose a level, but this module is what the system trusts: Critical is needed within
6 hours or an emergency (accident, bleeding, delivery complication, surgery today); Urgent within
24 hours (and, per rules.yaml, by the end of tomorrow); Planned is later or recurring.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from app.ai.timeparse import TimeResult
from app.config import Rules

Level = Literal["critical", "urgent", "planned"]
Lang = Literal["en", "ur", "roman_ur", "mixed"]

_EMERGENCY = {
    "accident": re.compile(r"accident|hadsa|hadsay|road\s*accident|حادث", re.I),
    "bleeding": re.compile(r"bleeding|hemorrhag|haemorrhag|khoon\s*beh|blood\s*loss|خون\s*بہ|خون\s*ضائع", re.I),
    "delivery": re.compile(r"delivery\s+complication|complicat|labou?r\s+pain|post\s*partum|زچگی", re.I),
    "emergency": re.compile(r"emergency|ایمرجنسی|ventilator|\bicu\b|code\s*red|trauma", re.I),
}
_SURGERY = re.compile(r"surgery|operation|oprn|\bot\b|آپریشن|سرجری|operation\s*theat", re.I)
_DENGUE = re.compile(r"dengue|ڈینگی", re.I)
_RECURRING = re.compile(
    r"thalass?a?emia|تھیلیسیمیا|har\s+\d+\s*(?:hafta|hafte|haftay|week|din|days?)|every\s+\d+\s*(?:weeks?|days?)|"
    r"regular(?:ly)?|monthly|weekly|transfusion\s+dependent",
    re.I,
)


def is_recurring(text: str) -> bool:
    return bool(_RECURRING.search(text))


def emergency_kind(text: str) -> str | None:
    for kind, rx in _EMERGENCY.items():
        if rx.search(text):
            return kind
    return None


def classify(text: str, tr: TimeResult, now: datetime, rules: Rules) -> tuple[Level, str]:
    """(level, reason key). Reason keys feed `reason_sentence`."""
    kind = emergency_kind(text)
    if kind:
        return "critical", kind

    surgery = bool(_SURGERY.search(text))
    if tr.when is None:
        if is_recurring(text):
            return "planned", "recurring"
        return "urgent", "surgery" if surgery else "default"  # no time given: assume sooner rather than later

    hours = (tr.when - now).total_seconds() / 3600
    same_day = tr.when.date() == now.date()
    if surgery and same_day:
        return "critical", "surgery_today"
    if hours <= rules.urgency.critical_hours:
        return "critical", "time"
    if is_recurring(text):
        return "planned", "recurring"
    next_day = (tr.when.date() - now.date()).days <= 1
    if hours <= rules.urgency.urgent_hours or (rules.urgency.urgent_includes_tomorrow and next_day):
        return "urgent", "surgery" if surgery else "time"
    return "planned", "surgery" if surgery else "time"


# ------------------------------------------------------------------ reason sentence

_WHEN = {
    "en": {"now": "right now", "today": "today", "tomorrow": "tomorrow", "night": "tonight", "morning": "morning",
           "evening": "evening", "afternoon": "afternoon"},
    "roman_ur": {"now": "abhi", "today": "aaj", "tomorrow": "kal", "night": "aaj raat", "morning": "subah",
                 "evening": "shaam", "afternoon": "dopahar"},
    "ur": {"now": "ابھی", "today": "آج", "tomorrow": "کل", "night": "آج رات", "morning": "صبح",
           "evening": "شام", "afternoon": "دوپہر"},
}

_TEMPLATES = {
    "en": {
        "accident": "Accident case", "bleeding": "Bleeding", "delivery": "Delivery complication",
        "emergency": "Emergency", "recurring": "Scheduled transfusion", "default": "Needed soon, time not given",
        "surgery_today": "Surgery {when}", "surgery": "Surgery {when}", "time": "Needed {when}",
    },
    "roman_ur": {
        "accident": "Accident ka case", "bleeding": "Khoon beh raha hai", "delivery": "Delivery mein masla",
        "emergency": "Emergency", "recurring": "Baqaida transfusion", "default": "Jaldi chahiye, waqt nahi bataya",
        "surgery_today": "{when} surgery hai", "surgery": "{when} surgery hai", "time": "{when} chahiye",
    },
    "ur": {
        "accident": "حادثے کا کیس", "bleeding": "خون بہہ رہا ہے", "delivery": "زچگی میں پیچیدگی",
        "emergency": "ایمرجنسی", "recurring": "باقاعدہ انتقالِ خون", "default": "جلد ضرورت ہے، وقت نہیں بتایا",
        "surgery_today": "{when} سرجری ہے", "surgery": "{when} سرجری ہے", "time": "{when} ضرورت ہے",
    },
}


def _when_phrase(tr: TimeResult, lang: str) -> str:
    w = _WHEN[lang]
    if tr.kind == "now":
        return w["now"]
    if tr.kind == "relative" and tr.when is not None:
        return {"en": "within a few hours", "roman_ur": "chand ghanton mein", "ur": "چند گھنٹوں میں"}[lang]
    day, part = tr.day_label, tr.part_label
    if part == "night" and (day in (None, "today")):
        return w["night"]
    parts = []
    if day in ("today", "tomorrow"):
        parts.append(w[day])
    elif day:
        parts.append(day if lang == "en" else day)  # weekday name as written
    if part and part != "night":
        parts.append(w[part])
    elif part == "night":
        parts.append(w["night"])
    return " ".join(parts) if parts else w["today"]


def reason_sentence(key: str, tr: TimeResult, lang: Lang) -> str:
    use = "ur" if lang == "ur" else "roman_ur" if lang == "roman_ur" else "en"
    tpl = _TEMPLATES[use].get(key, _TEMPLATES[use]["time"])
    text = tpl.format(when=_when_phrase(tr, use)) if "{when}" in tpl else tpl
    return text[:1].upper() + text[1:] if use != "ur" else text
