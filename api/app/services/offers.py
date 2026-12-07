"""Offer lifecycle primitives (FR-401 to 405, 409, 410). The agent decides *when*; this module does the one thing.

Phone reveal happens in exactly one place, `accept`: it sets `phone_revealed_at` (BR-08, FR-404).
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import clock, models
from app.channels.base import Button, Outbound
from app.channels.messages import msg, norm_lang
from app.config import Rules, get_rules
from app.matching import eligibility
from app.matching.engine import RankedDonor
from app.services import notify
from app.services import requests as req_svc

ACTIVE = ("sent", "accepted")


def effective_minutes(minutes: float, rules: Rules | None = None) -> float:
    """FR-411: demo mode compresses timers (30 minutes become 1 minute with the default factor)."""
    from app.config import get_settings

    rules = rules or get_rules()
    return minutes / rules.demo.time_compression if get_settings().demo_mode else minutes


def first(name: str) -> str:
    return req_svc.first_name(name)


async def hospital_of(session: AsyncSession, request: models.Request) -> models.Hospital | None:
    return await session.get(models.Hospital, request.hospital_id) if request.hospital_id else None


def short_reason(text: str | None) -> str:
    return (text or "").strip().rstrip(".")


async def send_offer(
    session: AsyncSession, request: models.Request, donor: models.Donor, ranked: RankedDonor, wave: int,
    rules: Rules | None = None, *, manual: bool = False,
) -> models.Offer | None:
    """Create the offer, then deliver it. If delivery fails the offer is marked undeliverable and None is returned."""
    rules = rules or get_rules()
    now = clock.now()
    offer = models.Offer(
        request_id=request.id, donor_id=donor.id, wave=wave, score=ranked.breakdown.total,
        score_breakdown={"weighted": ranked.breakdown.weighted, "components": ranked.breakdown.components,
                         "distance_km": ranked.breakdown.distance_km, "manual": manual},
        reason=ranked.reason, status="sent", sent_at=now,
        expires_at=now + timedelta(minutes=effective_minutes(rules.offers.expiry_minutes[request.urgency], rules)),
    )
    session.add(offer)
    await session.flush()
    hospital = await hospital_of(session, request)
    lang = norm_lang(donor.language)
    text = msg("offer", lang, group=request.blood_group, hospital=hospital.name if hospital else request.hospital_text,
               km=f"{ranked.breakdown.distance_km:.1f}", when=notify.when_phrase(request.needed_by, lang),
               reason=short_reason(request.urgency_reason))
    res = await notify.send(session, donor.phone, Outbound(
        kind="buttons", text=text, purpose="offer", request_id=request.id, donor_id=donor.id,
        buttons=[Button(f"offer:accept:{offer.id}", msg("btn_donate", lang)),
                 Button(f"offer:decline:{offer.id}", msg("btn_cant", lang))],
    ))
    if not res.ok:
        offer.status = "undeliverable"
        req_svc.add_event(session, request.id, "system", "offer_undeliverable",
                          f"Could not reach {first(donor.name)}. Moving on to the next donor.",
                          rationale=res.error)
        return None
    donor.offers_received += 1
    return offer


def _update_reply_time(donor: models.Donor, seconds: float, rules: Rules) -> None:
    w = rules.agent.reply_average_weight
    donor.avg_reply_seconds = round(seconds if donor.avg_reply_seconds is None else donor.avg_reply_seconds * (1 - w) + seconds * w)


def patient_card_text(request: models.Request, lang: str) -> str:
    """"Patient: Ambreen Ahmad, age 60. Case: ITP." from whatever fields the request has, or an empty string."""
    who = [x for x in (request.patient_name, msg("patient_age", lang, n=request.patient_age) if request.patient_age else None) if x]
    parts = [msg("patient_line", lang, who=", ".join(who))] if who else []
    if request.patient_condition:
        parts.append(msg("patient_case", lang, case=request.patient_condition))
    return " ".join(parts)


async def accept(session: AsyncSession, offer: models.Offer, eta_minutes: int | None, rules: Rules | None = None) -> bool:
    """Donor says yes. Returns False when the offer is no longer open (expired or request covered)."""
    rules = rules or get_rules()
    if offer.status != "sent":
        return False
    donor = await session.get(models.Donor, offer.donor_id)
    request = await session.get(models.Request, offer.request_id)
    if donor is None or request is None or request.status not in ("open",):
        return False
    now = clock.now()
    offer.status, offer.responded_at, offer.eta_minutes = "accepted", now, eta_minutes
    offer.phone_revealed_at = now  # BR-08: the only place a donor's number becomes visible to the requester
    donor.offers_replied += 1
    donor.offers_accepted += 1
    if offer.sent_at:
        _update_reply_time(donor, (now - offer.sent_at).total_seconds(), rules)

    eta_txt = f", about {eta_minutes} minutes away" if eta_minutes else ""
    req_svc.add_event(session, request.id, "donor", "donor_confirmed", f"{first(donor.name)} accepted{eta_txt}.",
                      data={"offer_id": offer.id})
    hospital = await hospital_of(session, request)
    lang = norm_lang(donor.language)
    share = request.share_requester_phone and request.requester_id
    requester = await session.get(models.Requester, request.requester_id) if share and request.requester_id else None
    # an attendant number typed for this request is the one to call; otherwise the requester's, if they agreed to share it
    phone = request.attendant_phone or (requester.phone if requester else None)
    contact = msg("contact_number", lang, phone=phone) if phone else msg("contact_shared", lang)
    await notify.send(session, donor.phone, Outbound(
        text=msg("offer_accepted", lang, hospital=hospital.name if hospital else request.hospital_text,
                 area=(hospital.area if hospital and hospital.area else hospital.city if hospital else ""), contact=contact),
        purpose="offer_accepted", request_id=request.id, donor_id=donor.id))
    card = patient_card_text(request, lang)
    if card:  # BR-08: the patient's details go to a donor only after that donor accepts
        await notify.send(session, donor.phone, Outbound(text=card, purpose="patient_card", request_id=request.id, donor_id=donor.id))
    if hospital:
        await notify.send(session, donor.phone, Outbound(
            kind="location", lat=hospital.lat, lng=hospital.lng, name=hospital.name, purpose="hospital_pin",
            request_id=request.id, donor_id=donor.id))
    await notify.to_requester(
        session, request, "donor_confirmed" if eta_minutes else "donor_confirmed_no_eta",
        buttons=notify.buttons((f"donation:done:{offer.id}", msg("btn_donated", request.language)),
                               (f"donation:noshow:{offer.id}", msg("btn_noshow", request.language))),
        name=first(donor.name), eta=eta_minutes, phone=donor.phone)
    return True


async def decline(session: AsyncSession, offer: models.Offer, reason: str | None, rules: Rules | None = None) -> bool:
    rules = rules or get_rules()
    if offer.status != "sent":
        return False
    donor = await session.get(models.Donor, offer.donor_id)
    now = clock.now()
    offer.status, offer.responded_at, offer.decline_reason = "declined", now, reason
    if donor:
        donor.offers_replied += 1
        if offer.sent_at:
            _update_reply_time(donor, (now - offer.sent_at).total_seconds(), rules)
        who = first(donor.name)
    else:
        who = "A donor"
    req_svc.add_event(session, offer.request_id, "donor", "donor_declined",
                      f"{who} can't come" + (f" ({reason.replace('_', ' ')})" if reason else "") + ".", data={"offer_id": offer.id})
    return True


async def expire_due(session: AsyncSession, request: models.Request) -> int:
    now = clock.now()
    due = (await session.scalars(select(models.Offer).where(
        models.Offer.request_id == request.id, models.Offer.status == "sent", models.Offer.expires_at <= now))).all()
    for o in due:
        o.status = "expired"
        donor = await session.get(models.Donor, o.donor_id)
        req_svc.add_event(session, request.id, "agent", "offer_expired",
                          f"{first(donor.name) if donor else 'A donor'} did not reply in time.", data={"offer_id": o.id})
    return len(due)


async def cancel_pending(session: AsyncSession, request: models.Request, thank: bool = True) -> int:
    """FR-410: nobody is left waiting. Pending offers are cancelled with thanks."""
    pending = (await session.scalars(select(models.Offer).where(
        models.Offer.request_id == request.id, models.Offer.status == "sent"))).all()
    for o in pending:
        o.status = "cancelled"
        donor = await session.get(models.Donor, o.donor_id)
        if donor and thank:
            await notify.send(session, donor.phone, Outbound(
                text=msg("offer_closed", donor.language), purpose="offer_closed", request_id=request.id, donor_id=donor.id))
    return len(pending)


async def confirm_donation(session: AsyncSession, offer: models.Offer, rules: Rules | None = None) -> bool:
    """FR-409: the requester confirms. Updates the bag meter, donor history and cooldown."""
    rules = rules or get_rules()
    if offer.status != "accepted":
        return False
    donor = await session.get(models.Donor, offer.donor_id)
    request = await session.get(models.Request, offer.request_id)
    if donor is None or request is None:
        return False
    today = clock.today()
    offer.status, offer.donated_at = "donated", clock.now()
    donor.showed_up += 1
    donor.last_donation_date = today
    donor.next_eligible_date = eligibility.next_eligible_date(today, donor.sex, rules)
    request.units_covered += 1
    req_svc.add_event(session, request.id, "requester", "donation_confirmed",
                      f"Donation from {first(donor.name)} confirmed.", data={"offer_id": offer.id})
    await notify.send(session, donor.phone, Outbound(
        text=msg("donation_thanks", donor.language, date=f"{donor.next_eligible_date:%d %b}".lstrip("0")),
        purpose="donation_thanks", request_id=request.id, donor_id=donor.id))
    return True


async def report_no_show(session: AsyncSession, offer: models.Offer) -> bool:
    if offer.status != "accepted":
        return False
    donor = await session.get(models.Donor, offer.donor_id)
    offer.status = "no_show"
    if donor:
        donor.no_shows += 1
    req_svc.add_event(session, offer.request_id, "requester", "no_show",
                      f"{first(donor.name) if donor else 'A donor'} did not arrive. Looking for a replacement.",
                      data={"offer_id": offer.id})
    return True
