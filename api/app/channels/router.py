"""Inbound conversation router (TRD 10.4). One entry point for WhatsApp and the simulated phone.

Routing order: idempotency and rate limit, STOP, explicit button ids, a donor's reply to an open offer,
the multi-step state the sender is in, then intent (JOIN, status, new request, help).
Replies match the sender's language (FR-506). The LLM, when present, only reads text; code decides the rest.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import clock, models
from app.agent.executor import tick_request
from app.ai import donor_reply
from app.ai.llm import get_llm
from app.channels.base import Outbound
from app.channels.messages import msg, norm_lang
from app.channels.whatsapp import Inbound
from app.config import Settings, get_rules, get_settings
from app.hospitals.index import get_index
from app.privacy import normalize_phone
from app.services import donors as donor_svc
from app.services import notify, offers
from app.services import requests as req_svc

_JOIN = re.compile(r"^\s*(join|donor|register|start|ڈونر|شامل)\s*[.!]*\s*$", re.I)
_STATUS = re.compile(r"^\s*(status|track|update|kya\s+hua|kia\s+hua|اپڈیٹ)\s*[.!?]*\s*$", re.I)
_GREETING = re.compile(r"^\s*(hi|hello|hey|salam|salaam|assalam\S*|aoa|السلام\S*)\s*[.!]*\s*$", re.I)
_BLOOD = re.compile(r"\b(ab|a|b|o)\s*(\+|-|positive|negative|pos|neg)", re.I)
_YESNO_YES = re.compile(r"^\s*(1|yes|y|haan|han|ji|jee|ok|okay|sahi|ٹھیک|ہاں)\s*[.!]*\s*$", re.I)
_YESNO_NO = re.compile(r"^\s*(2|no|n|nahi|nahin|fix|galat|نہیں)\s*[.!]*\s*$", re.I)
_ROMAN_WORDS = re.compile(r"\b(hai|hain|chahiye|chahie|mein|main|kal|aaj|nahi|haan|zaroorat|zarurat|khoon|bhai|jaldi|abhi)\b", re.I)
_DATE = re.compile(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})")
STEPS = ("name", "group", "sex", "dob", "weight", "last", "location")


# ---------------------------------------------------------------- helpers

# A person switches language by asking. Everything is English until then, whatever language they write in.
_SWITCH = re.compile(r"^\s*(?:language\s*[:\-]?\s*)?(english|inglish|انگریزی|roman\s*urdu|roman|urdu|اردو)\s*[.!]?\s*$", re.I)


def requested_language(text: str) -> str | None:
    m = _SWITCH.match(text)
    if not m:
        return None
    w = m.group(1).lower().replace(" ", "")
    return "en" if w in ("english", "inglish", "انگریزی") else "ur" if w in ("urdu", "اردو") else "roman_ur"


def sender_language(text: str, conv: models.Conversation) -> str:
    """The conversation's language: English by default, changed only when the person asks (see requested_language)."""
    return requested_language(text) or norm_lang(conv.language)


async def _reply(session: AsyncSession, phone: str, lang: str, key: str, buttons: list[tuple[str, str]] | None = None,
                 kind: str | None = None, *, force: bool = False, **vars: object) -> None:
    text = msg(key, lang, **vars)
    if key.startswith("join_") and key not in _UNTAGGED:
        text = msg("tag_donor", lang) + text  # say which flow this question belongs to
    elif key in _REQUEST_KEYS:
        text = msg("tag_request", lang) + text
    out = Outbound(kind=kind or ("buttons" if buttons else "text"), text=text, buttons=notify.buttons(*(buttons or [])),
                   purpose=f"reply:{key}")
    await notify.send(session, phone, out, force=force)


_UNTAGGED = {"join_done", "join_exists", "join_group_unknown", "join_group_skip", "join_bad"}
_REQUEST_KEYS = {"understood", "fix_prompt", "ambiguous_hospital", "request_open"}


def _agent_role(phone: str) -> str | None:
    """On the WhatsApp Agents test channel each chat plays one fixed person. None on every other channel."""
    s = get_settings()
    if s.channel != "agent":
        return None
    if phone == normalize_phone(s.wa_agent_donor_phone):
        return "donor"
    if phone == normalize_phone(s.wa_agent_requester_phone):
        return "receiver"
    return None


async def _help(session: AsyncSession, phone: str, lang: str) -> None:
    role = _agent_role(phone)
    await _reply(session, phone, lang, f"help_{role}" if role else "help")


async def _free_text(session: AsyncSession, phone: str, text: str) -> None:
    await notify.send(session, phone, Outbound(text=text, purpose="reply"))


def _set_state(conv: models.Conversation, state: str, **context: object) -> None:
    conv.state, conv.context, conv.updated_at = state, {**{k: v for k, v in (conv.context or {}).items() if k == "stopped"}, **context}, clock.now()


async def _tick(session: AsyncSession, request_id: str) -> None:
    req = await session.get(models.Request, request_id)
    if req is not None:
        await session.flush()
        await tick_request(session, req)


async def _donor_by_phone(session: AsyncSession, phone: str) -> models.Donor | None:
    return await session.scalar(select(models.Donor).where(models.Donor.phone == phone, models.Donor.deleted_at.is_(None)))


async def _pending_offers(session: AsyncSession, donor_id: str) -> list[models.Offer]:
    now = clock.now()
    return list((await session.scalars(select(models.Offer).where(
        models.Offer.donor_id == donor_id, models.Offer.status == "sent", models.Offer.expires_at > now,
    ).order_by(models.Offer.sent_at.desc()))).all())


# ---------------------------------------------------------------- entry point

async def handle_inbound(session: AsyncSession, inb: Inbound, channel: str = "whatsapp", settings: Settings | None = None) -> bool:
    """Process one inbound event. Returns False when it was a duplicate or rate-limited (nothing was done)."""
    rules = get_rules()
    phone = normalize_phone(inb.phone) or inb.phone
    now = clock.now()
    if inb.wa_message_id and await session.scalar(select(models.Message.id).where(models.Message.wa_message_id == inb.wa_message_id)):
        return False  # FR-509: the same incoming message is never processed twice
    recent = await session.scalar(select(func.count()).select_from(models.Message).where(
        models.Message.phone == phone, models.Message.direction == "in", models.Message.created_at >= now - timedelta(minutes=1)))
    session.add(models.Message(channel=channel, direction="in", phone=phone, wa_message_id=inb.wa_message_id, kind=inb.kind,
                               body={"text": inb.text[:500], "button_id": inb.button_id}, status="received"))
    if (recent or 0) >= rules.channels.inbound_per_minute:
        await session.flush()
        return False

    conv = await session.get(models.Conversation, phone)
    if conv is None:
        conv = models.Conversation(phone=phone, state="idle", context={}, language="en")
        session.add(conv)
    conv.last_inbound_at = now
    lang = sender_language(inb.text, conv) if inb.kind == "text" else norm_lang(conv.language)
    conv.language = lang
    await session.flush()

    if inb.kind == "unsupported":
        await _reply(session, phone, lang, "text_only")
        return True
    text = inb.text.strip()

    if inb.kind == "text" and requested_language(text):
        await _reply(session, phone, lang, "language_set")  # English is the default; this is how a person switches
        return True
    if inb.kind == "text" and donor_reply.parse_with_rules(text).action == "stop":
        await _stop(session, conv, phone, lang)
        return True
    if conv.context.get("stopped") and not (inb.kind == "text" and _JOIN.match(text)):
        return True  # silent after STOP until they send JOIN
    if conv.context.get("stopped"):
        conv.context = {k: v for k, v in conv.context.items() if k != "stopped"}

    if inb.kind == "button" and inb.button_id:
        if await _button(session, conv, phone, lang, inb.button_id):
            return True
    donor = await _donor_by_phone(session, phone)
    if inb.kind == "text" and donor is not None:
        pending = await _pending_offers(session, donor.id)
        if pending and not conv.state.startswith("donor_onboarding") and not _JOIN.match(text) and (
                len(text) < 60 or not _BLOOD.search(text)):
            await _donor_text_reply(session, donor, pending[0], text, lang)
            return True

    if conv.state.startswith("donor_onboarding"):
        await _onboarding(session, conv, phone, lang, inb)
        return True
    if inb.kind == "text" and _JOIN.match(text):
        await _start_onboarding(session, conv, phone, lang)
        return True
    if conv.state in ("awaiting_confirmation", "awaiting_follow_up") and conv.context.get("draft_id"):
        await _draft_step(session, conv, phone, lang, inb, channel)
        return True
    if inb.kind == "location":
        await _free_text(session, phone, msg("help", lang))
        return True
    if _STATUS.match(text):
        await _status(session, phone, lang)
        return True
    if not text or _GREETING.match(text):
        await _help(session, phone, lang)
        return True
    await _new_request(session, conv, phone, lang, text, channel)
    return True


# ---------------------------------------------------------------- STOP and buttons

async def _stop(session: AsyncSession, conv: models.Conversation, phone: str, lang: str) -> None:
    donor = await _donor_by_phone(session, phone)
    if donor is not None:
        donor.status = "unavailable"
        for o in await _pending_offers(session, donor.id):
            o.status = "cancelled"
    await _reply(session, phone, lang, "stop_ack", force=True)  # the one message after STOP
    _set_state(conv, "idle")
    conv.context = {"stopped": True}


async def _button(session: AsyncSession, conv: models.Conversation, phone: str, lang: str, button_id: str) -> bool:
    parts = button_id.split(":")
    if parts[0] == "offer" and len(parts) == 3:
        offer = await session.get(models.Offer, parts[2])
        donor = await _donor_by_phone(session, phone)
        if offer is None or donor is None or offer.donor_id != donor.id:
            return True
        await _donor_decision(session, donor, offer, parts[1] == "accept", None, None, lang)
        return True
    if parts[0] == "donation" and len(parts) == 3:
        offer = await session.get(models.Offer, parts[2])
        request = await session.get(models.Request, offer.request_id) if offer else None
        requester = await session.get(models.Requester, request.requester_id) if request and request.requester_id else None
        if offer is None or request is None or requester is None or requester.phone != phone:
            return True  # only the requester of that request may confirm a donation
        ok = await offers.confirm_donation(session, offer) if parts[1] == "done" else await offers.report_no_show(session, offer)
        if ok:
            await _tick(session, request.id)
        return True
    if parts[0] == "draft" and len(parts) == 3:
        conv.context = {**conv.context, "draft_id": parts[2]}
        conv.state = "awaiting_confirmation"
        await _draft_step(session, conv, phone, lang, Inbound(None, phone, "text", text="1" if parts[1] == "confirm" else "2"), "whatsapp")
        return True
    return False


# ---------------------------------------------------------------- donor replies

async def _donor_text_reply(session: AsyncSession, donor: models.Donor, offer: models.Offer, text: str, lang: str) -> None:
    reply = await donor_reply.parse_reply(text, get_llm(), offer.request_id)
    if reply.action in ("accept", "decline", "snooze"):
        await _donor_decision(session, donor, offer, reply.action == "accept", reply.decline_reason, reply, lang)
    else:
        await _reply(session, donor.phone, lang, "offer_unclear")


async def _donor_decision(
    session: AsyncSession, donor: models.Donor, offer: models.Offer, accept: bool, reason: str | None,
    reply: donor_reply.DonorReply | None, lang: str,
) -> None:
    dlang = norm_lang(donor.language or lang)
    if offer.status != "sent":
        await _reply(session, donor.phone, dlang, "offer_closed")
        return
    if accept:
        if not await offers.accept(session, offer, reply.eta_minutes if reply else None):
            await _reply(session, donor.phone, dlang, "offer_closed")
            return
    else:
        snooze = reply.snooze_days if reply and reply.action == "snooze" else None
        await offers.decline(session, offer, "snoozed" if snooze else reason)
        if snooze:
            donor.status, donor.snooze_until = "snoozed", donor_svc.snooze_until(snooze)
        await _reply(session, donor.phone, dlang, "offer_declined")
    await _tick(session, offer.request_id)


# ---------------------------------------------------------------- new request

async def _new_request(session: AsyncSession, conv: models.Conversation, phone: str, lang: str, text: str, channel: str) -> None:
    try:
        u = await req_svc.create_draft(session, text, phone, channel, lang)
    except req_svc.DraftError:
        await _reply(session, phone, lang, "help")
        return
    intent = u.extraction.intent
    if intent == "join_donor":
        await _start_onboarding(session, conv, phone, lang)
        return
    if intent == "status_check":
        await _status(session, phone, lang)
        return
    if intent != "new_request":
        await _reply(session, phone, lang, "help")
        return
    if _agent_role(phone) == "donor":
        await _reply(session, phone, lang, "role_note_donor")
    await _after_understanding(session, conv, phone, lang, u)


def _patient_sentence(ex: object, lang: str) -> str:
    """"Patient: Ambreen Ahmad, age 60. Case: ITP. Donors see this only after they accept. " or an empty string."""
    stub = models.Request(patient_name=ex.patient_name.value, patient_age=ex.patient_age.value,
                          patient_condition=ex.patient_condition.value)
    card = offers.patient_card_text(stub, lang)
    return f"{card} {msg('patient_after_accept', lang)} " if card else ""


def _hospital_name(u: req_svc.Understanding) -> str:
    return u.hospital.hospital.name if u.hospital else (u.extraction.hospital_text.value or "")


async def _after_understanding(session: AsyncSession, conv: models.Conversation, phone: str, lang: str, u: req_svc.Understanding) -> None:
    ex = u.extraction
    lang = norm_lang(ex.language or lang)
    if u.hospital and u.hospital.ambiguous:
        options = ", ".join(h.name for h in [u.hospital.hospital, *u.hospital.alternatives][:3])
        _set_state(conv, "awaiting_follow_up", draft_id=u.draft_id)
        await _reply(session, phone, lang, "ambiguous_hospital", options=options)
        return
    if u.blocking or not u.can_confirm or u.follow_up:
        _set_state(conv, "awaiting_follow_up", draft_id=u.draft_id)
        await _free_text(session, phone, msg("tag_request", lang) + (u.follow_up or msg("fix_prompt", lang)))
        return
    when = notify.when_phrase(datetime.fromisoformat(ex.needed_by.value) if ex.needed_by.value else None, lang)
    _set_state(conv, "awaiting_confirmation", draft_id=u.draft_id)
    await _reply(
        session, phone, lang, "understood",
        buttons=[(f"draft:confirm:{u.draft_id}", msg("btn_confirm", lang)), (f"draft:fix:{u.draft_id}", msg("btn_fix", lang))],
        units=ex.units.value or 1, group=ex.blood_group.value, hospital=_hospital_name(u), when=when,
        reason=ex.urgency_reason or "", patient=_patient_sentence(ex, lang))


async def _draft_step(session: AsyncSession, conv: models.Conversation, phone: str, lang: str, inb: Inbound, channel: str) -> None:
    draft_id = str(conv.context["draft_id"])
    text = inb.text.strip()
    try:
        if conv.state == "awaiting_confirmation" and _YESNO_YES.match(text):
            req = await req_svc.confirm_draft(session, draft_id, share_requester_phone=True)
            _set_state(conv, "idle")
            hospital = await offers.hospital_of(session, req)
            rlang = norm_lang(req.language)
            if req.status == "pending_review":
                await _reply(session, phone, rlang, "held_review", code=req.code)
            else:
                await _reply(session, phone, rlang, "request_open", code=req.code,
                             hospital=hospital.name if hospital else req.hospital_text,
                             url=f"{(settings_origin())}/r/{req.code}")
                await _tick(session, req.id)
            return
        if conv.state == "awaiting_confirmation" and _YESNO_NO.match(text):
            _set_state(conv, "awaiting_follow_up", draft_id=draft_id)
            await _reply(session, phone, lang, "fix_prompt")
            return
        if inb.kind == "location" and inb.lat is not None and inb.lng is not None:
            near = get_index().nearest(inb.lat, inb.lng, k=1, max_km=3)
            if not near:
                await _reply(session, phone, lang, "fix_prompt")
                return
            text = near[0][0].name  # FR-505: a shared pin can stand in for the hospital name
        u = await req_svc.answer_draft(session, draft_id, text)
    except req_svc.DraftError:
        _set_state(conv, "idle")
        await _reply(session, phone, lang, "help")
        return
    await _after_understanding(session, conv, phone, lang, u)


def settings_origin() -> str:
    return get_settings().web_origin.rstrip("/")


async def _status(session: AsyncSession, phone: str, lang: str) -> None:
    requester = await session.scalar(select(models.Requester).where(models.Requester.phone == phone))
    req = await session.scalar(select(models.Request).where(models.Request.requester_id == requester.id)
                               .order_by(models.Request.created_at.desc()).limit(1)) if requester else None
    if req is None:
        await _reply(session, phone, lang, "status_none")
        return
    onway = int(await session.scalar(select(func.count()).select_from(models.Offer).where(
        models.Offer.request_id == req.id, models.Offer.status == "accepted")) or 0)
    await _reply(session, phone, lang, "status", code=req.code, covered=req.units_covered, needed=req.units_needed,
                 onway=onway, status=req.status.replace("_", " "))


# ---------------------------------------------------------------- donor onboarding (FR-102)

def _parse_date(text: str) -> date | None:
    m = _DATE.search(text)
    if not m:
        return None
    try:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None


async def _start_onboarding(session: AsyncSession, conv: models.Conversation, phone: str, lang: str) -> None:
    if await _donor_by_phone(session, phone):
        await _reply(session, phone, lang, "join_exists")
        _set_state(conv, "idle")
        return
    _set_state(conv, "donor_onboarding:name", data={})
    await _reply(session, phone, lang, "join_name")


async def _onboarding(session: AsyncSession, conv: models.Conversation, phone: str, lang: str, inb: Inbound) -> None:
    step = conv.state.split(":", 1)[1]
    data: dict[str, object] = dict(conv.context.get("data", {}))
    text = inb.text.strip()

    async def retry(hint: str) -> None:
        await _reply(session, phone, lang, "join_bad", hint=hint)

    def advance(next_step: str) -> None:
        _set_state(conv, f"donor_onboarding:{next_step}", data=data)

    if step == "name":
        if len(text) < 2 or len(text) > 80 or inb.kind != "text":
            return await retry("Please send your full name.")
        data["name"] = text
        advance("group")
        return await _reply(session, phone, lang, "join_group")
    if step == "group":
        if re.sub(r"[^A-Z ]", "", text.upper()).strip() in ("SKIP", "NAHI PATA", "DONT KNOW", "DO NOT KNOW", "UNKNOWN", "NOT SURE", "NAHI MALOOM"):
            data["blood_group"] = "Unknown"  # never guessed: this donor is not asked until the group is set
            advance("sex")
            return await _reply(session, phone, lang, "join_sex")
        m = _BLOOD.search(text) or re.search(r"^\s*(ab|a|b|o)\s*(\+|-)?\s*$", text, re.I)
        sign = (m.group(2) if m and m.lastindex and m.lastindex >= 2 else None) or ""
        if not m or not sign:
            return await retry("Reply like O+ or AB-.")
        sign = "+" if sign.lower().startswith(("+", "p")) else "-"
        data["blood_group"] = m.group(1).upper() + sign
        advance("sex")
        return await _reply(session, phone, lang, "join_sex")
    if step == "sex":
        t = text.lower()
        if t in ("m", "male", "mard", "مرد"):
            data["sex"] = "male"
        elif t in ("f", "female", "aurat", "عورت"):
            data["sex"] = "female"
        else:
            return await retry("Reply M or F.")
        advance("dob")
        return await _reply(session, phone, lang, "join_dob")
    if step == "dob":
        d = _parse_date(text)
        if d is None or d > clock.today() or d.year < 1930:
            return await retry("Reply like 14-03-1994.")
        data["dob"] = d.isoformat()
        advance("weight")
        return await _reply(session, phone, lang, "join_weight")
    if step == "weight":
        if _YESNO_YES.match(text):
            data["weight_band"] = "50_plus"
        elif _YESNO_NO.match(text):
            data["weight_band"] = "under_50"
        else:
            return await retry("Reply YES or NO.")
        advance("last")
        return await _reply(session, phone, lang, "join_last")
    if step == "last":
        if re.match(r"^\s*(never|kabhi\s*nahi|کبھی نہیں)", text, re.I):
            data["last_donation_date"] = None
        else:
            d = _parse_date(text)
            if d is None or d > clock.today():
                return await retry("Reply like 20-09-2026, or NEVER.")
            data["last_donation_date"] = d.isoformat()
        advance("location")
        return await _reply(session, phone, lang, "join_location", kind="location_request")
    if step == "location":
        if inb.kind != "location" or inb.lat is None or inb.lng is None:
            return await _reply(session, phone, lang, "join_location_only", kind="location_request")
        try:
            donor = await donor_svc.register(session, donor_svc.NewDonor(
                name=str(data["name"]), phone=phone, blood_group=str(data["blood_group"]), sex=str(data["sex"]),
                dob=date.fromisoformat(str(data["dob"])), weight_band=str(data["weight_band"]), consent=True,
                lat=round(inb.lat, 2), lng=round(inb.lng, 2),  # about 1 km: an approximate area, not a street address
                last_donation_date=date.fromisoformat(str(data["last_donation_date"])) if data.get("last_donation_date") else None,
                language=lang))
        except donor_svc.RegistrationError as exc:
            _set_state(conv, "idle")
            return await _free_text(session, phone, exc.message)
        _set_state(conv, "idle")
        await _reply(session, phone, lang, "join_done", name=req_svc.first_name(donor.name))
        if donor.blood_group == "Unknown":
            await _reply(session, phone, lang, "join_group_unknown")
        return None

