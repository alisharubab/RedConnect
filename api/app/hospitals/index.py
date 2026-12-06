"""Hospital directory and recogniser for Islamabad and Rawalpindi (FR-206).

* Loads data/hospitals.json (coordinates and aliases, see scripts/build_hospitals.py).
* `find_in_text` finds a hospital anywhere inside a free-text message, in English, Roman Urdu or Urdu
  script, tolerating spelling variants ("Pims hospital", "Kulsoom", "CMH Pindi", "پمز").
* Never guesses between two real hospitals: when a name fits several, the match is flagged ambiguous
  and the alternatives are returned so the sender can pick.
* `nearest` turns a shared location pin into the closest hospitals (FR-505).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from rapidfuzz import fuzz

from app.config import ExtractionRules, get_rules, get_settings
from app.geo import haversine_km
from app.hospitals.normalize import (
    CITY_WORDS,
    CONNECTIVES,
    city_of,
    is_hospital_word,
    key_of,
    tokenize,
)

MAX_NGRAM = 7
MIN_FUZZY_KEY_LEN = 6  # shorter keys (PIMS, CMH, BBH) must match exactly, or "mh" would match half the alphabet
# Single-word keys that are ordinary words. They only count when "hospital" is written next to them.
GENERIC_KEYS = {"capital", "military", "railway", "reliance", "naval", "rawal", "family", "general", "medical", "health", "social"}


@dataclass(frozen=True)
class Hospital:
    id: str
    name: str
    city: str
    lat: float
    lng: float
    aliases: tuple[str, ...] = ()
    short_name: str | None = None
    area: str | None = None
    type: str = "private"
    tier: str = "minor"
    verified: bool = False
    replacement_policy: str = "any_donor"


@dataclass(frozen=True)
class HospitalMatch:
    hospital: Hospital
    matched_text: str  # the exact phrase the sender wrote
    start: int
    end: int
    score: float  # 100 for an exact alias match
    method: str  # "exact" or "fuzzy"
    ambiguous: bool = False
    alternatives: tuple[Hospital, ...] = ()  # other hospitals the same phrase fits
    city_hint: str | None = None  # a city the sender mentioned ("rawalpindi")
    city_mismatch: bool = False  # the sender's city differs from this hospital's city


def _record(raw: dict) -> Hospital:
    return Hospital(
        id=raw["id"], name=raw["name"], city=raw["city"], lat=raw["lat"], lng=raw["lng"],
        aliases=tuple(raw.get("aliases", ())), short_name=raw.get("short_name"), area=raw.get("area"),
        type=raw.get("type", "private"), tier=raw.get("tier", "minor"), verified=bool(raw.get("verified")),
        replacement_policy=raw.get("replacement_policy", "any_donor"),
    )


def load_hospitals(path: str | Path) -> list[Hospital]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [_record(h) for h in data["hospitals"]]


@dataclass
class HospitalIndex:
    hospitals: list[Hospital]
    cfg: ExtractionRules
    _by_id: dict[str, Hospital] = field(init=False, default_factory=dict)
    _exact: dict[str, list[Hospital]] = field(init=False, default_factory=dict)
    _fuzzy: list[tuple[str, Hospital]] = field(init=False, default_factory=list)

    def __post_init__(self) -> None:
        for h in self.hospitals:
            self._by_id[h.id] = h
            names = {h.name, *h.aliases}
            if h.short_name:
                names.add(h.short_name)
            for n in names:
                k = key_of([t for t, _, _ in tokenize(n)])
                if not k:
                    continue
                bucket = self._exact.setdefault(k, [])
                if h not in bucket:
                    bucket.append(h)
                if len(k) >= MIN_FUZZY_KEY_LEN:
                    self._fuzzy.append((k, h))

    # ------------------------------------------------------------------ lookup

    def get(self, hospital_id: str) -> Hospital | None:
        return self._by_id.get(hospital_id)

    def find_in_text(self, text: str) -> HospitalMatch | None:
        toks = tokenize(text)
        if not toks:
            return None
        city_hint = next((city_of(t) for t, _, _ in toks if city_of(t)), None)

        best: tuple[tuple, HospitalMatch] | None = None
        n_toks = len(toks)
        for n in range(min(MAX_NGRAM, n_toks), 0, -1):
            for i in range(n_toks - n + 1):
                gram = toks[i : i + n]
                words = [t for t, _, _ in gram]
                # a phrase never starts or ends with a connective, and never starts with "hospital"
                if words[0] in CONNECTIVES or words[-1] in CONNECTIVES or is_hospital_word(words[0]):
                    continue
                if words[0] in CITY_WORDS and n > 1:
                    continue
                k = key_of(words)
                if not k:
                    continue
                has_hospital_word = any(is_hospital_word(w) for w in words)
                cand = self._score_gram(k, has_hospital_word)
                if cand is None:
                    continue
                hospitals, score, method = cand
                rank = (method == "exact", n, score)
                if best is None or rank > best[0]:
                    start, end = gram[0][1], gram[-1][2]
                    best = (rank, self._make_match(text, start, end, hospitals, score, method, city_hint))
        return best[1] if best else None

    def match_name(self, name: str) -> HospitalMatch | None:
        """Match a hospital phrase that is already isolated (an LLM-extracted `hospital_text`)."""
        return self.find_in_text(name)

    # --------------------------------------------------------------- internals

    def _score_gram(self, key: str, has_hospital_word: bool) -> tuple[list[Hospital], float, str] | None:
        if key in GENERIC_KEYS and not has_hospital_word:
            return None
        hits = self._exact.get(key)
        if hits:
            return list(hits), 100.0, "exact"
        if len(key) < MIN_FUZZY_KEY_LEN or key in GENERIC_KEYS:
            return None
        scored: dict[str, tuple[float, Hospital]] = {}
        for alias_key, h in self._fuzzy:
            if abs(len(alias_key) - len(key)) > 3:
                continue
            s = fuzz.ratio(key, alias_key)
            if s >= self.cfg.hospital_match_threshold and (h.id not in scored or s > scored[h.id][0]):
                scored[h.id] = (s, h)
        if not scored:
            return None
        top = max(s for s, _ in scored.values())
        close = [h for s, h in scored.values() if top - s <= self.cfg.hospital_ambiguity_margin]
        return close, top, "fuzzy"

    def _make_match(
        self, text: str, start: int, end: int, hospitals: list[Hospital], score: float, method: str,
        city_hint: str | None,
    ) -> HospitalMatch:
        pool = list(hospitals)
        # An explicit city from the sender breaks ties between same-named hospitals.
        if len(pool) > 1 and city_hint:
            same_city = [h for h in pool if h.city.lower() == city_hint]
            if same_city:
                pool = same_city
        # A curated major hospital beats unreviewed minor ones that share the same short name.
        if len(pool) > 1:
            majors = [h for h in pool if h.tier == "major"]
            if len(majors) == 1:
                pool = majors
        pool.sort(key=lambda h: (h.tier != "major", h.name.lower()))
        chosen = pool[0]
        ambiguous = len(pool) > 1
        alts = tuple(h for h in hospitals if h.id != chosen.id)
        return HospitalMatch(
            hospital=chosen,
            matched_text=text[start:end],
            start=start,
            end=end,
            score=score,
            method=method,
            ambiguous=ambiguous,
            alternatives=alts if ambiguous else (),
            city_hint=city_hint,
            city_mismatch=bool(city_hint and chosen.city.lower() != city_hint),
        )

    # ------------------------------------------------------------- geography

    def nearest(self, lat: float, lng: float, k: int = 3, max_km: float | None = None) -> list[tuple[Hospital, float]]:
        """Closest hospitals to a location pin, major hospitals first among near ties."""
        scored = [(h, haversine_km(lat, lng, h.lat, h.lng)) for h in self.hospitals]
        if max_km is not None:
            scored = [(h, d) for h, d in scored if d <= max_km]
        scored.sort(key=lambda hd: (round(hd[1], 1), hd[0].tier != "major", hd[0].id))
        return scored[:k]

    def by_city(self, city: str) -> list[Hospital]:
        return [h for h in self.hospitals if h.city.lower() == city.lower()]


# ------------------------------------------------------- unlisted hospital phrase

_UNLISTED_RE = None


def guess_unlisted_phrase(text: str) -> tuple[str, int, int] | None:
    """For a hospital that is not in our list: the phrase ending in a facility word, as written.

    "Thalassemia Centre Rawalpindi" -> kept as free text and flagged for the coordinator (FR-206).
    """
    import re

    global _UNLISTED_RE
    if _UNLISTED_RE is None:
        facility = r"(?i:hospital|hospitals|clinic|centre|center|institute|medical\s+complex|medical\s+centre|medical\s+center|ہسپتال|کلینک|سینٹر)"
        city = r"(?i:\s+(?:rawalpindi|pindi|islamabad|rwp|isb|راولپنڈی|اسلام\s*آباد))?"
        _UNLISTED_RE = re.compile(
            rf"((?:[A-Z][\w'’.-]*|[؀-ۿ]+)(?:\s+(?:[A-Z][\w'’.-]*|[؀-ۿ]+|of|e|-)){{0,4}}\s+{facility}{city})",
            re.UNICODE,
        )
    m = _UNLISTED_RE.search(text)
    if not m:
        return None
    return m.group(1), m.start(1), m.end(1)


@lru_cache
def get_index() -> HospitalIndex:
    return HospitalIndex(load_hospitals(get_settings().hospitals_path), get_rules().extraction)
