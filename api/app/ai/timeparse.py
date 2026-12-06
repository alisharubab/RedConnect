"""Needed-by time from Urdu, Roman Urdu and English phrases ("kal subah tak", "aaj raat", "in 3 hours").

Deterministic and conservative: a vague phrase maps to a typical clock time from rules.yaml
(`urgency.day_parts`), never to something later than a reasonable reading. Returns the exact phrase used
so the UI can underline it (FR-203).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.config import Rules
from app.hospitals.normalize import _DIGITS

_NOW = re.compile(r"(?<![\w])(abhi|foran|immediately|right\s+now|now|asap|ابھی|فوری|فوراً)(?![\w])", re.I)
_REL = re.compile(
    r"(?:(?P<pre>in|within)\s+)?(?P<n>\d{1,2}(?:\.\d)?)\s*"
    r"(?P<unit>hours?|hrs?|ghant(?:e|ay|a|on)|ghanta|گھنٹ[ےے]?|minutes?|mins?|منٹ)"
    r"(?:\s+(?P<post>mein|me|main|ke\s+andar|baad|tak|later|میں|بعد))?(?![\w])",
    re.I,
)
_CLOCK = re.compile(
    r"(?<![\d:])(?P<h>\d{1,2})(?::(?P<m>\d{2}))?\s*(?P<suf>am|pm|a\.m\.|p\.m\.|baje|bje|بجے)(?![\w])", re.I
)
_TODAY = re.compile(r"(?<![\w])(aaj|aj|today|tonight|آج)(?![\w])", re.I)
_TOMORROW = re.compile(r"(?<![\w])(kal|tomorrow|tmrw|tmr|کل)(?![\w])", re.I)
_DAY_AFTER = re.compile(r"(?<![\w])(parso|parson|parsoon|day\s+after\s+tomorrow|پرسوں)(?![\w])", re.I)
_WEEKDAYS = {
    "monday": 0, "somwar": 0, "tuesday": 1, "mangal": 1, "wednesday": 2, "budh": 2, "thursday": 3,
    "jumeraat": 3, "friday": 4, "jumma": 4, "juma": 4, "jummah": 4, "saturday": 5, "sunday": 6, "itwar": 6,
}
_WEEKDAY_RE = re.compile(r"(?<![\w])(" + "|".join(_WEEKDAYS) + r")(?![\w])", re.I)
_PART = re.compile(
    r"(?<![\w])(subah|savere|morning|dopahar|afternoon|shaam|evening|raat|night|tonight|صبح|دوپہر|شام|رات)(?![\w])", re.I
)
_PART_KEY = {"savere": "subah", "صبح": "subah", "دوپہر": "dopahar", "شام": "shaam", "رات": "raat"}
_TAK = re.compile(r"\s+(tak|by|تک)(?![\w])", re.I)


@dataclass(frozen=True)
class TimeResult:
    when: datetime | None
    source: str | None
    kind: str | None  # now | relative | scheduled
    day_label: str | None = None  # today | tomorrow | weekday name, for reason text
    part_label: str | None = None  # morning | evening | night ...


def _ascii_digits(text: str) -> str:
    return text.translate(_DIGITS)


def _part_hour(word: str, rules: Rules) -> int | None:
    w = _PART_KEY.get(word.lower(), word.lower())
    return rules.urgency.day_parts.get(w)


def parse_needed_by(text: str, now: datetime, rules: Rules) -> TimeResult:
    t = _ascii_digits(text)
    spans: list[tuple[int, int]] = []

    # 1. right now
    m = _NOW.search(t)
    if m:
        return TimeResult(now, t[m.start() : m.end()], "now")

    # 2. relative: "in 3 hours", "30 min mein". Needs "in/within" before or a word after, so "3 hours old" is ignored.
    for m in _REL.finditer(t):
        if not (m.group("pre") or m.group("post")):
            continue
        n = float(m.group("n"))
        unit = m.group("unit").lower()
        minutes = n if unit.startswith(("min", "من")) else n * 60
        return TimeResult(now + timedelta(minutes=minutes), t[m.start() : m.end()], "relative")

    # 3. scheduled: day words, clock time, part of day
    day_offset: int | None = None
    day_label: str | None = None
    for rx, off, label in ((_DAY_AFTER, 2, "day after tomorrow"), (_TOMORROW, 1, "tomorrow")):
        m = rx.search(t)
        if m:
            day_offset, day_label = off, label
            spans.append(m.span())
            break
    if day_offset is None:
        m = _TODAY.search(t)
        if m:
            day_offset, day_label = 0, "today"
            spans.append(m.span())
    if day_offset is None:
        m = _WEEKDAY_RE.search(t)
        if m:
            wd = _WEEKDAYS[m.group(1).lower()]
            day_offset = (wd - now.weekday()) % 7
            day_label = m.group(1).capitalize()
            spans.append(m.span())

    clock: tuple[int, int, str] | None = None
    m = _CLOCK.search(t)
    if m:
        h, mi = int(m.group("h")), int(m.group("m") or 0)
        if 0 <= h <= 24 and mi < 60:
            clock = (h % 24 if h == 24 else h, mi, m.group("suf").lower().replace(".", ""))
            spans.append(m.span())

    part_word: str | None = None
    part_hour: int | None = None
    for pm in _PART.finditer(t):
        part_word = pm.group(1).lower()
        part_hour = _part_hour(part_word, rules)
        if part_hour is not None:
            spans.append(pm.span())
            break
    if part_word == "tonight" and day_offset is None:
        day_offset, day_label = 0, "today"

    if day_offset is None and clock is None and part_hour is None:
        return TimeResult(None, None, None)

    tz = now.tzinfo
    base = (now + timedelta(days=day_offset or 0)).replace(hour=0, minute=0, second=0, microsecond=0)

    if clock is not None:
        h, mi, suf = clock
        if suf in ("pm", "pm") and h < 12:
            h += 12
        elif suf == "am" and h == 12:
            h = 0
        elif suf in ("baje", "bje", "بجے") and h <= 12:
            if part_word in ("raat", "night", "tonight", "shaam", "evening", "dopahar", "afternoon", "رات", "شام", "دوپہر"):
                h = h + 12 if h < 12 else h
            elif part_word in ("subah", "morning", "صبح", "savere"):
                pass
            elif day_offset is None:  # no day, no am/pm: the next time that clock hour comes round
                cand = base.replace(hour=h, minute=mi)
                cand_pm = base.replace(hour=(h % 12) + 12, minute=mi)
                h = h if cand > now else (h % 12) + 12 if cand_pm > now else h
        when = base.replace(hour=h, minute=mi)
    elif part_hour is not None:
        when = base.replace(hour=part_hour)
    else:  # a day with no time of day
        if day_offset == 0:
            evening = base.replace(hour=rules.urgency.day_parts["tonight"])
            when = evening if evening > now + timedelta(hours=1) else min(now + timedelta(hours=3), base.replace(hour=23, minute=59))
        else:
            when = base.replace(hour=rules.urgency.day_parts["morning"])

    if day_offset is None and when <= now:
        when += timedelta(days=1)
    when = when.replace(tzinfo=tz)

    start = min(s for s, _ in spans)
    end = max(e for _, e in spans)
    tail = _TAK.match(t, end)
    if tail:
        end = tail.end()
    part_label = None
    if part_hour is not None:
        part_label = {"subah": "morning", "morning": "morning", "dopahar": "afternoon", "afternoon": "afternoon",
                      "shaam": "evening", "evening": "evening", "raat": "night", "night": "night", "tonight": "night"}.get(
            _PART_KEY.get(part_word or "", part_word or ""), None)
    return TimeResult(when, t[start:end], "scheduled", day_label, part_label)
