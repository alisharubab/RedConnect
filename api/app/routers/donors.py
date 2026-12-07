"""Donor routes: register, profile, availability, delete (FR-101 to FR-106)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import auth, clock, models, schemas
from app.agent.executor import tick_request
from app.config import get_rules
from app.db import get_session
from app.matching import eligibility
from app.privacy import mask_phone
from app.services import donors as svc
from app.services import offers as offer_svc
from app.services import reference

router = APIRouter(prefix="/donors")
SESSION_HOURS = 24 * 30


def profile(donor: models.Donor) -> dict[str, Any]:
    """The donor's own profile. Their own phone is theirs to see; everyone else's goes through mask_phone."""
    return {
        "id": donor.id, "name": donor.name, "phone": donor.phone, "blood_group": donor.blood_group, "sex": donor.sex,
        "dob": donor.dob, "weight_band": donor.weight_band, "area": donor.area_label, "city": donor.city,
        "lat": donor.lat, "lng": donor.lng, "last_donation_date": donor.last_donation_date,
        "status": donor.status, "snooze_until": donor.snooze_until, "language": donor.language,
        "eligibility": svc.eligibility_view(donor),
        "stats": {"offers_received": donor.offers_received, "replied": donor.offers_replied,
                  "accepted": donor.offers_accepted, "showed_up": donor.showed_up},
        "sample": donor.is_synthetic,
    }


def _reg_error(exc: svc.RegistrationError) -> HTTPException:
    status = 409 if exc.code == "already_registered" else 422
    return HTTPException(status_code=status, detail={"code": exc.code, "message": exc.message})


@router.post("", status_code=201)
async def register(body: schemas.DonorIn, response: Response, session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    try:
        donor = await svc.register(session, svc.NewDonor(**body.model_dump()))
    except svc.RegistrationError as exc:
        raise _reg_error(exc) from exc
    await session.commit()
    auth.set_cookie(response, auth.DONOR_COOKIE, auth.make_token(donor.id, "donor", SESSION_HOURS), SESSION_HOURS)
    return profile(donor)


@router.get("/me")
async def me(donor: models.Donor = Depends(auth.current_donor), session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    out = profile(donor)
    helped = await session.scalar(
        select(func.count()).select_from(models.Offer).where(models.Offer.donor_id == donor.id, models.Offer.status == "donated"))
    out["stats"]["requests_helped"] = helped or 0
    return out


@router.patch("/me")
async def update_me(body: schemas.DonorPatch, donor: models.Donor = Depends(auth.current_donor),
                    session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    rules = get_rules()
    if body.name:
        donor.name = body.name.strip()
    if body.language:
        donor.language = body.language
    if body.blood_group:
        if donor.blood_group != "Unknown":
            raise HTTPException(422, {"code": "group_locked", "message": "Your blood group is already set. Ask the blood bank if it is wrong."})
        donor.blood_group = body.blood_group  # self-reported, like at registration; the blood bank still decides
    if body.weight_band:
        res = eligibility.check_registration(donor.dob, body.weight_band, clock.today(), rules)
        if not res.ok:
            raise HTTPException(422, {"code": res.reason, "message": eligibility.message(res, rules)})
        donor.weight_band = body.weight_band
    if body.area_id:
        area = reference.find_area(body.area_id)
        if area is None:
            raise HTTPException(422, {"code": "bad_area", "message": "Choose your area from the list."})
        donor.lat, donor.lng, donor.area_label, donor.city = area.lat, area.lng, area.name, area.city
    elif body.lat is not None and body.lng is not None:
        donor.lat, donor.lng, donor.area_label = body.lat, body.lng, None
    if "last_donation_date" in body.model_fields_set:
        if body.last_donation_date and body.last_donation_date > clock.today():
            raise HTTPException(422, {"code": "bad_date", "message": "The last donation date cannot be in the future."})
        donor.last_donation_date = body.last_donation_date
        donor.next_eligible_date = eligibility.next_eligible_date(body.last_donation_date, donor.sex, rules)
    await session.commit()
    return profile(donor)


@router.post("/me/availability")
async def availability(body: schemas.AvailabilityIn, donor: models.Donor = Depends(auth.current_donor),
                       session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    donor.status = body.status
    donor.snooze_until = svc.snooze_until(body.snooze_days or 7) if body.status == "snoozed" else None
    await session.commit()
    return profile(donor)


async def _offer_view(session: AsyncSession, o: models.Offer) -> dict[str, Any]:
    r = await session.get(models.Request, o.request_id)
    h = await session.get(models.Hospital, r.hospital_id) if r and r.hospital_id else None
    revealed = o.phone_revealed_at is not None
    requester = await session.get(models.Requester, r.requester_id) if r and r.requester_id and r.share_requester_phone else None
    return {
        "id": o.id, "status": o.status, "sent_at": o.sent_at, "expires_at": o.expires_at, "eta_minutes": o.eta_minutes,
        "reason": o.reason, "blood_group": r.blood_group if r else None, "urgency": r.urgency if r else None,
        "urgency_reason": r.urgency_reason if r else None, "needed_by": r.needed_by if r else None,
        "hospital": h.name if h else (r.hospital_text if r else None), "area": h.area if h else None,
        "hospital_lat": h.lat if h and revealed else None, "hospital_lng": h.lng if h and revealed else None,
        "distance_km": (o.score_breakdown or {}).get("distance_km"),
        # the requester's number is shared with a donor only after that donor accepts
        "requester_phone": (r.attendant_phone or (requester.phone if requester else None)) if revealed and r else None,
        "patient": {"name": r.patient_name, "age": r.patient_age, "condition": r.patient_condition}
        if revealed and r and (r.patient_name or r.patient_age or r.patient_condition) else None,
    }


@router.get("/me/offers")
async def my_offers(donor: models.Donor = Depends(auth.current_donor), session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    rows = (await session.scalars(select(models.Offer).where(
        models.Offer.donor_id == donor.id, models.Offer.status.not_in(["undeliverable"]))
        .order_by(models.Offer.sent_at.desc()).limit(30))).all()
    views = [await _offer_view(session, o) for o in rows]
    return {"open": [v for v in views if v["status"] == "sent"], "history": [v for v in views if v["status"] != "sent"]}


@router.post("/me/offers/{offer_id}/respond")
async def respond(offer_id: str, body: schemas.OfferResponseIn, donor: models.Donor = Depends(auth.current_donor),
                  session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    offer = await session.get(models.Offer, offer_id)
    if offer is None or offer.donor_id != donor.id:
        raise HTTPException(404, {"code": "not_found", "message": "We could not find that request."})
    ok = (await offer_svc.accept(session, offer, body.eta_minutes) if body.action == "accept"
          else await offer_svc.decline(session, offer, body.reason))
    if not ok:
        raise HTTPException(409, {"code": "offer_closed", "message": "This request is already covered or has expired. Thank you."})
    req = await session.get(models.Request, offer.request_id)
    if req is not None:
        await tick_request(session, req)
    await session.commit()
    return await _offer_view(session, offer)


@router.delete("/me", status_code=204)
async def delete_me(response: Response, donor: models.Donor = Depends(auth.current_donor),
                    session: AsyncSession = Depends(get_session)) -> Response:
    """FR-106: remove personal fields in one request. Offers keep anonymised counts."""
    donor.name, donor.phone = "Deleted donor", f"deleted:{donor.id}"
    donor.lat, donor.lng, donor.area_label, donor.dob = 0.0, 0.0, None, donor.dob.replace(month=1, day=1)
    donor.status, donor.deleted_at = "unavailable", clock.now()
    await session.commit()
    response.delete_cookie(auth.DONOR_COOKIE, path="/")
    response.status_code = 204
    return response


def masked_phone(donor: models.Donor) -> str | None:
    return mask_phone(donor.phone)
