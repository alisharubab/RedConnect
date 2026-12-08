"""Request intake: draft -> understanding -> confirm -> tracking (FR-201 to FR-208).

Code decides everything that matters here: the LLM (when configured) only reads the message, and its
output is validated by `ai.extraction` before it reaches this module.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import clock, models
from app.ai import extraction as ext
from app.ai.llm import get_llm
from app.config import Rules, get_rules
from app.hospitals.index import Hospital, HospitalMatch, get_index
from app.privacy import normalize_phone
from app.services import reference, risk

CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O/1/I/L: readable over the phone
CODE_LENGTH = 8  # FR-208: at least 8 random characters
# events a requester may see on the tracking page (no donor identities, no internal notes)
PUBLIC_EVENTS = {"request_confirmed", "donor_confirmed", "bags_covered", "request_closed", "request_cancelled",
                 "wave_started", "requester_note", "donation_confirmed", "card_published"}
OPEN_STATES = ("open", "pending_review")


def new_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


class DraftError(Exception):
    """Something the sender must fix before confirming (shown in their language by the router)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class Understanding:
    draft_id: str
    extraction: ext.Extraction
    hospital: HospitalMatch | None
    can_confirm: bool
    follow_up: str | None
    used_fallback: bool
    blocking: list[str]


# ---------------------------------------------------------------- understanding

def _resolve_hospital(ex: ext.Extraction) -> HospitalMatch | None:
    text = ex.hospital_text.value
    return get_index().find_in_text(text) if text else None


def _understand(draft: models.Draft, ex: ext.Extraction, fallback: bool, rules: Rules) -> Understanding:
    asked = draft.follow_ups_asked
    if asked >= rules.extraction.max_follow_ups:
        ext.apply_assumptions(ex)  # FR-204: after two questions, proceed with flagged assumptions
        ex.follow_up_question = None
    blocking = [m for m in ex.missing if m in ("blood_group", "hospital")]
    hospital = _resolve_hospital(ex)
    can_confirm = not blocking and not (hospital and hospital.ambiguous)
    return Understanding(draft.id, ex, hospital, can_confirm, ex.follow_up_question, fallback, blocking)


async def _run_extraction(text: str, request_id: str | None = None) -> tuple[ext.Extraction, bool]:
    return await ext.extract(text, clock.now(), get_index(), get_llm(), get_rules(), request_id=request_id)


def _use_language(ex: ext.Extraction, language: str, channel: str = "web") -> None:
    """English unless the sender chose another language. The text is still understood in any of them; only our replies follow this."""
    ex.language = language if language in ("en", "ur", "roman_ur") else "en"  # type: ignore[assignment]
    ex.follow_up_question = ext.follow_up_for(ex.missing, ex.language, skip_hint=channel != "web")


_SKIP_WORDS = {"skip", "no", "nahi", "continue", "chor do", "chordo"}


async def create_draft(
    session: AsyncSession, text: str, contact_phone: str | None, channel: str = "web", language: str = "en",
) -> Understanding:
    rules = get_rules()
    phone = normalize_phone(contact_phone) if contact_phone else None
    if contact_phone and phone is None:
        raise DraftError("bad_phone", "That does not look like a Pakistani mobile number.")
    ex, fallback = await _run_extraction(text)
    _use_language(ex, language, channel)
    draft = models.Draft(contact_phone=phone, channel=channel, texts=[text], follow_ups_asked=0)
    if ex.follow_up_question:
        draft.follow_ups_asked = 1
    draft.extraction, draft.used_fallback = ex.model_dump(mode="json"), fallback
    session.add(draft)
    await session.flush()
    return _understand(draft, ex, fallback, rules)


async def answer_draft(session: AsyncSession, draft_id: str, text: str) -> Understanding:
    draft = await session.get(models.Draft, draft_id)
    if draft is None or draft.confirmed_request_id:
        raise DraftError("draft_not_found", "This request draft is no longer open.")
    rules = get_rules()
    skip = text.strip().lower() in _SKIP_WORDS
    if not skip:
        draft.texts = [*draft.texts, text]
    ex, fallback = await _run_extraction("\n".join(draft.texts))
    _use_language(ex, (draft.extraction or {}).get("language", "en"), draft.channel)  # the language chosen at the start stays
    if skip:
        draft.follow_ups_asked = rules.extraction.max_follow_ups  # the person chose to continue with what they gave
    elif ex.follow_up_question and draft.follow_ups_asked < rules.extraction.max_follow_ups:
        draft.follow_ups_asked += 1
    draft.extraction, draft.used_fallback = ex.model_dump(mode="json"), fallback
    await session.flush()
    return _understand(draft, ex, fallback, rules)


async def get_understanding(session: AsyncSession, draft_id: str) -> Understanding:
    draft = await session.get(models.Draft, draft_id)
    if draft is None:
        raise DraftError("draft_not_found", "This request draft is no longer open.")
    ex = ext.Extraction.model_validate(draft.extraction or {})
    return _understand(draft, ex, draft.used_fallback, get_rules())


# ---------------------------------------------------------------- confirm

@dataclass
class Edits:
    blood_group: str | None = None
    units: int | None = None
    hospital_id: str | None = None  # a hospital id from data/hospitals.json, chosen by the sender
    component: str | None = None


def _location(ex: ext.Extraction, hospital: Hospital | None, rules: Rules) -> tuple[float, float, str | None, bool]:
    """(lat, lng, city, unknown_hospital)."""
    if hospital is not None:
        return hospital.lat, hospital.lng, hospital.city, False
    text = ex.hospital_text.value or ""
    match_city = next((c for c in ("Rawalpindi", "Islamabad") if c.lower() in text.lower()), None)
    area_text = ex.area_text.value
    if area_text:
        area = next((a for a in reference.load_areas() if a.name.lower() == area_text.lower()), None)
        if area:
            return area.lat, area.lng, area.city, True
    lat, lng, city = reference.city_centre(match_city)
    return lat, lng, city, True


def _flags(ex: ext.Extraction, unknown_hospital: bool, rules: Rules) -> list[tuple[str, str, dict[str, Any]]]:
    out: list[tuple[str, str, dict[str, Any]]] = []
    if ex.mentions_payment:
        out.append(("payment_mention", "high", {"note": "The message mentions money for blood."}))
    if unknown_hospital:
        out.append(("unknown_hospital", "medium", {"text": ex.hospital_text.value}))
    if (ex.units.value or 0) > rules.extraction.max_units:
        out.append(("unrealistic_units", "medium", {"units": ex.units.value}))
    return out


async def confirm_draft(
    session: AsyncSession, draft_id: str, edits: Edits | None = None, share_requester_phone: bool = False,
) -> models.Request:
    rules = get_rules()
    draft = await session.get(models.Draft, draft_id)
    if draft is None:
        raise DraftError("draft_not_found", "This request draft is no longer open.")
    if draft.confirmed_request_id:
        existing = await session.get(models.Request, draft.confirmed_request_id)
        if existing:
            return existing  # confirming twice is harmless
    ex = ext.Extraction.model_validate(draft.extraction or {})
    edits = edits or Edits()
    index = get_index()

    if edits.blood_group:
        ex.blood_group = ext.Extracted(value=edits.blood_group, source=None, assumed=False)  # type: ignore[arg-type]
    if edits.units:
        ex.units = ext.Extracted(value=edits.units, source=None, assumed=False)
    if edits.component:
        ex.component = ext.Extracted(value=edits.component, source=None, assumed=False)  # type: ignore[arg-type]
    hospital: Hospital | None
    if edits.hospital_id:
        hospital = index.get(edits.hospital_id)
        if hospital is None:
            raise DraftError("unknown_hospital_id", "That hospital is not in the list.")
        ex.hospital_text = ext.Extracted(value=hospital.name, source=ex.hospital_text.source, assumed=False)
    else:
        m = _resolve_hospital(ex)
        if m and m.ambiguous:
            raise DraftError("ambiguous_hospital", "Please choose which hospital you mean.")
        hospital = m.hospital if m else None

    ext.apply_assumptions(ex)
    if ex.blood_group.value is None:
        raise DraftError("missing_blood_group", "Please tell us the blood group.")
    if hospital is None and not ex.hospital_text.value and not ex.area_text.value:
        raise DraftError("missing_hospital", "Please tell us which hospital.")

    now = clock.now()
    # urgency and its reason come from code (ai.urgency, via the extraction); edits above never change them
    needed_by = datetime.fromisoformat(ex.needed_by.value) if ex.needed_by.value else None
    urgency, reason = ex.urgency, ex.urgency_reason

    lat, lng, city, unknown = _location(ex, hospital, rules)
    flags = _flags(ex, unknown, rules)

    requester: models.Requester | None = None
    if draft.contact_phone:
        requester = await session.scalar(select(models.Requester).where(models.Requester.phone == draft.contact_phone))
        if requester is None:
            requester = models.Requester(phone=draft.contact_phone, request_count=0)
            session.add(requester)
            await session.flush()
        requester.request_count += 1

    hospital_row = await reference.hospital_row(session, hospital.id) if hospital else None
    request = models.Request(
        code=new_code(), requester_id=requester.id if requester else None, source_channel=draft.channel,
        raw_text="\n".join(draft.texts), language=ex.language, blood_group=ex.blood_group.value,
        component=ex.component.value or "whole_blood", units_needed=ex.units.value or 1, units_covered=0,
        hospital_id=hospital_row.id if hospital_row else None,
        hospital_text=ex.hospital_text.value if hospital is None else hospital.name,
        area_text=ex.area_text.value, lat=lat, lng=lng, needed_by=needed_by, urgency=urgency,
        urgency_reason=reason, patient_label=ex.patient_label.value, patient_name=ex.patient_name.value,
        patient_age=ex.patient_age.value, patient_condition=ex.patient_condition.value, attendant_phone=ex.attendant_phone.value,
        replacement_required=bool(ex.replacement_required.value), recurring=ex.recurring,
        status="open", wave=0,
        radius_km=rules.waves[urgency][0].radius_km, risk_flags=[f[0] for f in flags],
        extraction=ex.model_dump(mode="json"), share_requester_phone=share_requester_phone, confirmed_at=now,
    )
    session.add(request)
    await session.flush()
    for ftype, severity, detail in flags:
        session.add(models.Flag(request_id=request.id, type=ftype, severity=severity, detail=detail))
    dup = await _possible_duplicate(session, request)
    if dup is not None:
        request.duplicate_of = dup.id
        request.risk_flags = [*request.risk_flags, "possible_duplicate"]
        session.add(models.Flag(request_id=request.id, type="possible_duplicate", severity="medium",
                                detail={"of": dup.code}))
    signals = list(request.risk_flags)
    if requester is not None:
        if requester.request_count == 1:
            signals.append("new_requester")  # counts toward the score, not shown as a flag
        window = now - timedelta(hours=rules.risk.frequent_window_hours)
        recent = await session.scalar(select(func.count()).select_from(models.Request).where(
            models.Request.requester_id == requester.id, models.Request.created_at >= window))
        if (recent or 0) >= rules.risk.frequent_requester_count:
            signals.append("frequent_requester")
            request.risk_flags = [*request.risk_flags, "frequent_requester"]
            session.add(models.Flag(request_id=request.id, type="frequent_requester", severity="medium",
                                    detail={"requests_in_window": recent}))
    request.risk_score = risk.score(signals, rules)
    held = risk.band(request.risk_score, rules) == "review"
    if held:
        request.status = "pending_review"
    draft.confirmed_request_id = request.id
    add_event(session, request.id, "requester", "request_confirmed",
              "Request confirmed. We are finding donors near the hospital." if not held
              else "Request received. A coordinator will check it before donors are asked.",
              data={"urgency": urgency, "fallback": draft.used_fallback})
    if held:
        add_event(session, request.id, "system", "held_for_review",
                  "Held for a coordinator before any donor is asked.", rationale=risk.explain(signals))
    await session.flush()
    return request


async def _possible_duplicate(session: AsyncSession, request: models.Request) -> models.Request | None:
    """FR-601: same blood group and hospital (or very close), open, created in the last 12 hours. Linked, never merged."""
    since = request.created_at - timedelta(hours=12) if request.created_at else clock.now() - timedelta(hours=12)
    stmt = select(models.Request).where(
        models.Request.id != request.id, models.Request.status.in_(OPEN_STATES),
        models.Request.blood_group == request.blood_group, models.Request.created_at >= since,
    )
    if request.hospital_id:
        stmt = stmt.where(models.Request.hospital_id == request.hospital_id)
    elif request.hospital_text:
        stmt = stmt.where(func.lower(models.Request.hospital_text) == request.hospital_text.lower())
    else:
        return None
    return await session.scalar(stmt.order_by(models.Request.created_at.desc()).limit(1))


def add_event(
    session: AsyncSession, request_id: str, actor: str, type_: str, message: str, rationale: str | None = None,
    data: dict[str, Any] | None = None,
) -> None:
    session.add(models.RequestEvent(request_id=request_id, actor=actor, type=type_, message=message,
                                    rationale=rationale, data=data))


# ---------------------------------------------------------------- tracking and board

async def get_by_code(session: AsyncSession, code: str) -> models.Request | None:
    return await session.scalar(select(models.Request).where(models.Request.code == code.upper()))


def first_name(full: str) -> str:
    return (full or "").strip().split(" ")[0] or "Donor"


async def track(session: AsyncSession, request: models.Request) -> dict[str, Any]:
    """Public tracking view: no phones, first names of confirmed donors only (FR-208, FR-606)."""
    accepted = (await session.execute(
        select(models.Donor.name, models.Offer.eta_minutes, models.Offer.status)
        .join(models.Offer, models.Offer.donor_id == models.Donor.id)
        .where(models.Offer.request_id == request.id, models.Offer.status.in_(["accepted", "donated"]))
        .order_by(models.Offer.responded_at)
    )).all()
    events = (await session.scalars(
        select(models.RequestEvent).where(models.RequestEvent.request_id == request.id,
                                          models.RequestEvent.type.in_(PUBLIC_EVENTS))
        .order_by(models.RequestEvent.ts)
    )).all()
    hospital = await session.get(models.Hospital, request.hospital_id) if request.hospital_id else None
    return {
        "code": request.code, "status": request.status, "urgency": request.urgency,
        "urgency_reason": request.urgency_reason, "blood_group": request.blood_group,
        "component": request.component, "units_needed": request.units_needed, "units_covered": request.units_covered,
        "hospital": hospital.name if hospital else request.hospital_text,
        "hospital_listed": hospital is not None, "area": hospital.area if hospital else request.area_text,
        "city": hospital.city if hospital else None, "needed_by": request.needed_by,
        "created_at": request.created_at, "wave": request.wave,
        "donors": [{"first_name": first_name(n), "eta_minutes": eta, "status": st} for n, eta, st in accepted],
        "timeline": [{"ts": e.ts, "type": e.type, "message": e.message} for e in events],
        "pending_review": request.status == "pending_review",
    }


async def board(session: AsyncSession, limit: int = 12) -> list[dict[str, Any]]:
    """Anonymised open requests for the landing page: no names, no phones, no codes, area only (FR-605 public)."""
    rows = (await session.scalars(
        select(models.Request).where(models.Request.status == "open")
        .order_by(models.Request.confirmed_at.desc()).limit(limit)
    )).all()
    hospitals = {h.id: h for h in (await session.scalars(select(models.Hospital))).all()}
    now = clock.now()
    out = []
    for r in rows:
        h = hospitals.get(r.hospital_id) if r.hospital_id else None
        ref = r.confirmed_at or r.created_at
        out.append({
            "blood_group": r.blood_group, "component": r.component, "units_needed": r.units_needed,
            "units_covered": r.units_covered, "urgency": r.urgency,
            "area": (h.area if h and h.area else None) or r.area_text, "city": h.city if h else None,
            "age_minutes": max(0, int((now - ref).total_seconds() // 60)), "sample": r.is_synthetic,
        })
    return out
