"""Coordinator routes (FR-605, FR-606, FR-305). Everything except login needs the coordinator cookie.

Donor phones are masked here until that donor accepted that request (FR-604): the offer's
`phone_revealed_at` is the only thing that unmasks one.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import auth, clock, models, schemas
from app.agent import executor
from app.config import get_rules, get_settings
from app.db import get_session
from app.privacy import phone_for_viewer
from app.services import matching, notify, risk
from app.services import offers as offer_svc
from app.services import requests as req_svc

router = APIRouter(prefix="/admin")
ADMIN_HOURS = 12
URGENCY_ORDER = {"critical": 0, "urgent": 1, "planned": 2}


@router.post("/login")
async def login(body: schemas.LoginIn, response: Response, session: AsyncSession = Depends(get_session)) -> dict[str, str]:
    user = await session.scalar(select(models.User).where(models.User.email == body.email.strip().lower()))
    if user is None or not auth.verify_password(body.password, user.password_hash):
        raise HTTPException(401, {"code": "bad_login", "message": "Email or password is not right."})
    auth.set_cookie(response, auth.ADMIN_COOKIE, auth.make_token(user.id, "admin", ADMIN_HOURS), ADMIN_HOURS)
    return {"email": user.email, "role": user.role}


@router.post("/logout", status_code=204)
async def logout(response: Response) -> Response:
    response.delete_cookie(auth.ADMIN_COOKIE, path="/")
    response.status_code = 204
    return response


@router.get("/me")
async def me(user: models.User = Depends(auth.current_user)) -> dict[str, str]:
    return {"email": user.email, "role": user.role}


def _row(r: models.Request, hospitals: dict[str, models.Hospital]) -> dict[str, Any]:
    h = hospitals.get(r.hospital_id) if r.hospital_id else None
    return {
        "id": r.id, "code": r.code, "status": r.status, "urgency": r.urgency, "urgency_reason": r.urgency_reason,
        "blood_group": r.blood_group, "component": r.component, "units_needed": r.units_needed,
        "units_covered": r.units_covered, "hospital": h.name if h else r.hospital_text,
        "hospital_listed": h is not None, "area": h.area if h else r.area_text, "city": h.city if h else None,
        "needed_by": r.needed_by, "created_at": r.created_at, "confirmed_at": r.confirmed_at,
        "wave": r.wave, "flags": r.risk_flags, "duplicate_of": r.duplicate_of, "language": r.language,
        "source_channel": r.source_channel, "sample": r.is_synthetic,
    }


@router.get("/requests")
async def list_requests(
    status: str | None = Query(None), _: models.User = Depends(auth.current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    stmt = select(models.Request)
    if status == "open":
        stmt = stmt.where(models.Request.status.in_(req_svc.OPEN_STATES))
    elif status:
        stmt = stmt.where(models.Request.status == status)
    rows = (await session.scalars(stmt.order_by(models.Request.created_at.desc()).limit(200))).all()
    hospitals = {h.id: h for h in (await session.scalars(select(models.Hospital))).all()}
    on_way = dict((await session.execute(
        select(models.Offer.request_id, func.count()).where(models.Offer.status == "accepted").group_by(models.Offer.request_id))).all())
    items = [{**_row(r, hospitals), "on_the_way": on_way.get(r.id, 0)} for r in rows]
    items.sort(key=lambda x: (URGENCY_ORDER.get(x["urgency"], 3), -x["created_at"].timestamp()))
    return {"requests": items}


@router.get("/requests/{request_id}")
async def request_detail(request_id: str, _: models.User = Depends(auth.current_user),
                         session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    r = await session.get(models.Request, request_id) or await req_svc.get_by_code(session, request_id)
    if r is None:
        raise HTTPException(404, {"code": "not_found", "message": "Request not found."})
    rules = get_rules()
    hospitals = {h.id: h for h in (await session.scalars(select(models.Hospital))).all()}
    events = (await session.scalars(
        select(models.RequestEvent).where(models.RequestEvent.request_id == r.id).order_by(models.RequestEvent.ts))).all()
    flags = (await session.scalars(select(models.Flag).where(models.Flag.request_id == r.id))).all()
    offer_rows = (await session.scalars(select(models.Offer).where(models.Offer.request_id == r.id))).all()
    offers = {o.donor_id: o for o in offer_rows}

    ranked = await matching.rank_for_request(session, r, rules=rules, limit=rules.offers.max_donors_per_request)
    candidates = []
    for rank, (rd, donor) in enumerate(ranked, start=1):
        offer = offers.get(donor.id)
        candidates.append({
            "rank": rank, "donor_id": donor.id, "name": donor.name, "blood_group": donor.blood_group,
            "area": donor.area_label, "distance_km": rd.breakdown.distance_km, "score": rd.breakdown.total,
            "wave": matching.wave_for_distance(rd.breakdown.distance_km, r.urgency, rules),
            "reason": rd.reason, "components": rd.breakdown.weighted, "exact_kind": rd.breakdown.exact_kind,
            "phone": phone_for_viewer(donor.phone, revealed=bool(offer and offer.phone_revealed_at)),
            "sample": donor.is_synthetic,
        })
    donors_by_id = {d.id: d for d in (await session.scalars(
        select(models.Donor).where(models.Donor.id.in_(list({o.donor_id for o in offer_rows}))))).all()} if offer_rows else {}
    offer_items = [{
        "id": o.id, "donor_id": o.donor_id, "name": donors_by_id[o.donor_id].name if o.donor_id in donors_by_id else "Donor",
        "blood_group": donors_by_id[o.donor_id].blood_group if o.donor_id in donors_by_id else None,
        "status": o.status, "wave": o.wave, "score": o.score, "reason": o.reason, "sent_at": o.sent_at,
        "expires_at": o.expires_at, "responded_at": o.responded_at, "eta_minutes": o.eta_minutes,
        "decline_reason": o.decline_reason,
        "phone": phone_for_viewer(donors_by_id[o.donor_id].phone if o.donor_id in donors_by_id else None,
                                  revealed=o.phone_revealed_at is not None),
        "sample": donors_by_id[o.donor_id].is_synthetic if o.donor_id in donors_by_id else False,
    } for o in sorted(offer_rows, key=lambda o: o.sent_at or clock.now())]
    return {
        **_row(r, hospitals), "patient": {"name": r.patient_name, "age": r.patient_age, "condition": r.patient_condition,
                                          "attendant_phone": r.attendant_phone},
        "raw_text": r.raw_text, "risk_score": r.risk_score, "risk_explanation": risk.explain(r.risk_flags),
        "offers": offer_items, "alerted": r.alerted_at is not None, "committed": await executor.committed_count(session, r), "extraction": r.extraction, "lat": r.lat, "lng": r.lng,
        "radius_km": r.radius_km, "wave_plan": [s.model_dump() for s in rules.waves[r.urgency]],
        "candidates": candidates,
        "flag_items": [{"id": f.id, "type": f.type, "severity": f.severity, "detail": f.detail,
                        "resolved": f.resolved_at is not None} for f in flags],
        "timeline": [{"ts": e.ts, "actor": e.actor, "type": e.type, "message": e.message, "rationale": e.rationale}
                     for e in events],
    }


# ---------------------------------------------------------------- review queue and actions (FR-603, FR-605)

async def _load(session: AsyncSession, request_id: str) -> models.Request:
    r = await session.get(models.Request, request_id)
    if r is None:
        raise HTTPException(404, {"code": "not_found", "message": "Request not found."})
    return r


def _bad(code: str, message: str, status: int = 409) -> HTTPException:
    return HTTPException(status, {"code": code, "message": message})


@router.get("/review")
async def review_queue(_: models.User = Depends(auth.current_user), session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    """Requests held before any donor is asked, most risky first."""
    rows = (await session.scalars(select(models.Request).where(models.Request.status == "pending_review")
                                  .order_by(models.Request.risk_score.desc(), models.Request.created_at))).all()
    hospitals = {h.id: h for h in (await session.scalars(select(models.Hospital))).all()}
    return {"requests": [{**_row(r, hospitals), "risk_score": r.risk_score, "risk_explanation": risk.explain(r.risk_flags),
                          "raw_text": r.raw_text} for r in rows]}


@router.post("/requests/{request_id}/approve")
async def approve(request_id: str, body: schemas.NoteIn, user: models.User = Depends(auth.current_user),
                  session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    r = await _load(session, request_id)
    if r.status != "pending_review":
        raise _bad("not_pending", "This request is not waiting for review.")
    r.status = "open"
    for f in (await session.scalars(select(models.Flag).where(models.Flag.request_id == r.id, models.Flag.resolved_at.is_(None)))).all():
        f.resolved_at, f.resolved_by = clock.now(), user.id
    req_svc.add_event(session, r.id, "coordinator", "review_approved", "A coordinator checked the request. Donors are being asked.",
                      rationale=body.note)
    await notify.to_requester(session, r, "request_open", code=r.code, hospital=r.hospital_text or "the hospital",
                              url=f"{get_settings().web_origin}/r/{r.code}")
    await executor.tick_request(session, r)
    await session.commit()
    return {"status": r.status}


@router.post("/requests/{request_id}/hold")
async def hold(request_id: str, body: schemas.NoteIn, _: models.User = Depends(auth.current_user),
               session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    r = await _load(session, request_id)
    if r.status != "open":
        raise _bad("not_open", "Only an open request can be put on hold.")
    r.status = "pending_review"
    await offer_svc.cancel_pending(session, r)
    req_svc.add_event(session, r.id, "coordinator", "held_for_review", "A coordinator put this request on hold.", rationale=body.note)
    await session.commit()
    return {"status": r.status}


@router.post("/requests/{request_id}/close")
async def close(request_id: str, body: schemas.NoteIn, _: models.User = Depends(auth.current_user),
                session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    r = await _load(session, request_id)
    if r.status in ("closed", "cancelled", "fulfilled", "expired"):
        raise _bad("already_closed", "This request is already closed.")
    r.status, r.closed_at = "closed", clock.now()
    await offer_svc.cancel_pending(session, r)
    req_svc.add_event(session, r.id, "coordinator", "request_closed", "A coordinator closed this request.", rationale=body.note)
    await notify.to_requester(session, r, "cancelled", code=r.code)
    await session.commit()
    return {"status": r.status}


@router.post("/requests/{request_id}/escalate")
async def escalate(request_id: str, _: models.User = Depends(auth.current_user),
                   session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    """Skip the wait: widen to the next wave now."""
    r = await _load(session, request_id)
    if r.status != "open":
        raise _bad("not_open", "Only an open request can be escalated.")
    steps = get_rules().waves[r.urgency]
    if r.wave >= len(steps):
        raise _bad("widest", "The search is already at its widest radius.")
    sent = await executor.start_wave(session, r, max(r.wave, 0) + 1, get_rules(), "A coordinator asked for the next wave.", actor="coordinator")
    await session.commit()
    return {"wave": r.wave, "sent": sent}


@router.post("/requests/{request_id}/urgency")
async def override_urgency(request_id: str, body: schemas.UrgencyIn, _: models.User = Depends(auth.current_user),
                           session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    r = await _load(session, request_id)
    if r.status not in ("open", "pending_review", "covered"):
        raise _bad("closed", "This request is closed.")
    old, r.urgency = r.urgency, body.urgency
    r.wave = min(r.wave, len(get_rules().waves[r.urgency]))
    req_svc.add_event(session, r.id, "coordinator", "urgency_changed", f"Urgency changed from {old} to {body.urgency} by a coordinator.",
                      rationale=body.note)
    await session.commit()
    return {"urgency": r.urgency}


@router.post("/requests/{request_id}/donors/add")
async def add_donor(request_id: str, body: schemas.DonorRef, _: models.User = Depends(auth.current_user),
                    session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    """Ask one specific donor now. Eligibility and daily limits still apply (FR-408): this cannot override them."""
    r = await _load(session, request_id)
    if r.status != "open":
        raise _bad("not_open", "Only an open request can ask more donors.")
    rules = get_rules()
    match = next(((rd, d) for rd, d in await matching.rank_for_request(session, r, rules=rules) if d.id == body.donor_id), None)
    if match is None:
        raise _bad("not_eligible", "This donor cannot be asked: they are not compatible, not eligible, too far, or were already asked.", 422)
    offer = await offer_svc.send_offer(session, r, match[1], match[0], max(r.wave, 1), rules, manual=True)
    req_svc.add_event(session, r.id, "coordinator", "donor_added", f"A coordinator asked {req_svc.first_name(match[1].name)} directly.")
    await session.commit()
    if offer is None:
        raise _bad("undeliverable", "The message could not be delivered to this donor.")
    return {"offer_id": offer.id}


@router.post("/requests/{request_id}/donors/exclude")
async def exclude_donor(request_id: str, body: schemas.DonorRef, _: models.User = Depends(auth.current_user),
                        session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    r = await _load(session, request_id)
    live = await session.scalar(select(models.Offer).where(
        models.Offer.request_id == r.id, models.Offer.donor_id == body.donor_id, models.Offer.status.in_(["sent", "accepted"])))
    if live is not None:
        live.status = "cancelled"
    else:
        session.add(models.Offer(request_id=r.id, donor_id=body.donor_id, status="excluded", wave=max(r.wave, 1)))
    donor = await session.get(models.Donor, body.donor_id)
    req_svc.add_event(session, r.id, "coordinator", "donor_excluded",
                      f"{req_svc.first_name(donor.name) if donor else 'A donor'} will not be asked for this request.")
    await session.commit()
    return {"ok": True}


@router.post("/requests/{request_id}/tick")
async def run_tick(request_id: str, _: models.User = Depends(auth.current_user),
                   session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    """Run the agent once for this request now (the loop does this every few seconds)."""
    r = await _load(session, request_id)
    res = await executor.tick_request(session, r)
    await session.commit()
    return {"sent": res.sent, "actions": res.actions}


@router.post("/flags/{flag_id}/resolve")
async def resolve_flag(flag_id: str, user: models.User = Depends(auth.current_user),
                       session: AsyncSession = Depends(get_session)) -> dict[str, bool]:
    f = await session.get(models.Flag, flag_id)
    if f is None:
        raise HTTPException(404, {"code": "not_found", "message": "Flag not found."})
    f.resolved_at, f.resolved_by = clock.now(), user.id
    await session.commit()
    return {"ok": True}

