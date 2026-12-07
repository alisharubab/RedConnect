"""Public routes: hospital lookup, areas, request drafts, tracking, board (TRD section 6)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import auth, clock, models, schemas
from app.agent.executor import tick_request
from app.config import get_rules, get_settings
from app.db import get_session
from app.hospitals.index import Hospital, HospitalMatch, get_index
from app.services import offers as offer_svc
from app.services import reference
from app.services import requests as svc

router = APIRouter()
REQUESTER_HOURS = 24 * 14
UNDERSTANDING_NOTE = "We read your message to fill this in. Please check it before sending."


def hospital_out(h: Hospital) -> schemas.HospitalOut:
    return schemas.HospitalOut(id=h.id, name=h.name, short_name=h.short_name, city=h.city, area=h.area,
                               lat=h.lat, lng=h.lng, type=h.type)


def match_out(m: HospitalMatch) -> schemas.HospitalMatchOut:
    return schemas.HospitalMatchOut(
        hospital=hospital_out(m.hospital), matched_text=m.matched_text, method=m.method, ambiguous=m.ambiguous,
        alternatives=[hospital_out(h) for h in m.alternatives], city_mismatch=m.city_mismatch,
    )


def understanding_out(u: svc.Understanding) -> schemas.UnderstandingOut:
    ex = u.extraction

    def f(x) -> schemas.FieldOut:  # noqa: ANN001
        return schemas.FieldOut(value=x.value, source=x.source, assumed=x.assumed)

    return schemas.UnderstandingOut(
        draft_id=u.draft_id, language=ex.language, intent=ex.intent, blood_group=f(ex.blood_group),
        component=f(ex.component), units=f(ex.units), hospital_text=f(ex.hospital_text),
        hospital=match_out(u.hospital) if u.hospital else None,
        hospital_listed=u.hospital is not None, area_text=f(ex.area_text), needed_by=f(ex.needed_by),
        urgency=ex.urgency, urgency_reason=ex.urgency_reason, patient_label=f(ex.patient_label),
        patient_name=f(ex.patient_name), patient_age=f(ex.patient_age), patient_condition=f(ex.patient_condition),
        attendant_phone=f(ex.attendant_phone),
        mentions_payment=ex.mentions_payment, recurring=ex.recurring, missing=list(ex.missing),
        follow_up=u.follow_up, can_confirm=u.can_confirm, blocking=u.blocking, used_fallback=u.used_fallback,
        note=UNDERSTANDING_NOTE,
    )


def _draft_error(exc: svc.DraftError) -> HTTPException:
    status = 404 if exc.code == "draft_not_found" else 422
    return HTTPException(status_code=status, detail={"code": exc.code, "message": exc.message})


# ---------------------------------------------------------------- reference data

@router.get("/hospitals")
async def list_hospitals(city: str | None = None, q: str | None = None, limit: int = Query(50, le=200)) -> list[schemas.HospitalOut]:
    """All listed hospitals, optionally by city or a name search (used by the "fix hospital" picker)."""
    idx = get_index()
    items = idx.by_city(city) if city else idx.hospitals
    if q:
        m = idx.find_in_text(q)
        hits = [m.hospital, *m.alternatives] if m else []
        ql = q.lower()
        hits += [h for h in items if ql in h.name.lower() and h not in hits]
        items = hits
    items = sorted(items, key=lambda h: (h.tier != "major", h.city, h.name))
    return [hospital_out(h) for h in items[:limit]]


@router.get("/hospitals/lookup")
async def lookup_hospital(text: str = Query(min_length=2, max_length=300)) -> dict[str, object]:
    """Recognise a hospital named anywhere in free text (Urdu, Roman Urdu or English)."""
    m = get_index().find_in_text(text)
    return {"match": match_out(m) if m else None}


@router.get("/hospitals/nearest")
async def nearest_hospitals(lat: float, lng: float, k: int = Query(3, ge=1, le=10)) -> list[dict[str, object]]:
    return [{"hospital": hospital_out(h), "distance_km": round(d, 2)} for h, d in get_index().nearest(lat, lng, k=k)]


@router.get("/areas")
async def list_areas(city: str | None = None) -> list[dict[str, object]]:
    return [
        {"id": a.id, "name": a.name, "city": a.city, "lat": a.lat, "lng": a.lng}
        for a in reference.load_areas() if not city or a.city.lower() == city.lower()
    ]


# ---------------------------------------------------------------- requests

@router.post("/requests/draft")
async def create_draft(body: schemas.DraftIn, session: AsyncSession = Depends(get_session)) -> schemas.UnderstandingOut:
    try:
        u = await svc.create_draft(session, body.text, body.contact_phone, body.channel, body.language)
    except svc.DraftError as exc:
        raise _draft_error(exc) from exc
    await session.commit()
    return understanding_out(u)


@router.get("/requests/draft/{draft_id}")
async def read_draft(draft_id: str, session: AsyncSession = Depends(get_session)) -> schemas.UnderstandingOut:
    try:
        return understanding_out(await svc.get_understanding(session, draft_id))
    except svc.DraftError as exc:
        raise _draft_error(exc) from exc


@router.post("/requests/draft/{draft_id}/answer")
async def answer_draft(draft_id: str, body: schemas.AnswerIn, session: AsyncSession = Depends(get_session)) -> schemas.UnderstandingOut:
    try:
        u = await svc.answer_draft(session, draft_id, body.text)
    except svc.DraftError as exc:
        raise _draft_error(exc) from exc
    await session.commit()
    return understanding_out(u)


@router.post("/requests/draft/{draft_id}/confirm")
async def confirm_draft(draft_id: str, body: schemas.ConfirmIn, response: Response,
                        session: AsyncSession = Depends(get_session)) -> schemas.ConfirmOut:
    edits = svc.Edits(**body.edits.model_dump()) if body.edits else None
    try:
        req = await svc.confirm_draft(session, draft_id, edits, body.share_requester_phone)
    except svc.DraftError as exc:
        raise _draft_error(exc) from exc
    if req.requester_id:
        auth.set_cookie(response, auth.REQUESTER_COOKIE, auth.make_token(req.requester_id, "requester", REQUESTER_HOURS), REQUESTER_HOURS)
    await session.commit()
    return schemas.ConfirmOut(code=req.code, tracking_url=f"{get_settings().web_origin}/r/{req.code}",
                              status=req.status, urgency=req.urgency)


@router.get("/requests/track/{code}")
async def track(code: str, session: AsyncSession = Depends(get_session)) -> dict[str, object]:
    req = await svc.get_by_code(session, code)
    if req is None:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "We could not find that request."})
    return await svc.track(session, req)


@router.post("/requests/track/{code}/action")
async def track_action(code: str, body: schemas.TrackAction, session: AsyncSession = Depends(get_session)) -> dict[str, object]:
    req = await svc.get_by_code(session, code)
    if req is None:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "We could not find that request."})
    if req.status not in (*svc.OPEN_STATES, "covered"):
        raise HTTPException(status_code=409, detail={"code": "closed", "message": "This request is already closed."})
    await offer_svc.cancel_pending(session, req)
    now = clock.now()
    if body.action == "cancel":
        req.status, req.closed_at = "cancelled", now
        svc.add_event(session, req.id, "requester", "request_cancelled", "The requester cancelled this request.")
    else:
        req.status, req.closed_at = "closed", now
        svc.add_event(session, req.id, "requester", "request_closed", "The requester found blood elsewhere.")
    await session.commit()
    return await svc.track(session, req)


async def _own_request(session: AsyncSession, code: str, requester_id: str | None) -> models.Request:
    req = await svc.get_by_code(session, code)
    if req is None:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "We could not find that request."})
    if requester_id is None or req.requester_id != requester_id:
        raise HTTPException(status_code=403, detail={"code": "not_requester",
                                                     "message": "Only the person who sent this request can see donor details."})
    return req


@router.get("/requests/track/{code}/mine")
async def track_mine(code: str, requester_id: str | None = Depends(auth.current_requester_id),
                     session: AsyncSession = Depends(get_session)) -> dict[str, object]:
    """Donors who accepted, with their numbers. Only the requester's browser gets this (BR-08, FR-404)."""
    req = await _own_request(session, code, requester_id)
    rows = (await session.execute(
        select(models.Offer, models.Donor).join(models.Donor, models.Donor.id == models.Offer.donor_id)
        .where(models.Offer.request_id == req.id, models.Offer.status.in_(["accepted", "donated", "no_show"]),
               models.Offer.phone_revealed_at.is_not(None)).order_by(models.Offer.responded_at))).all()
    return {"donors": [{"offer_id": o.id, "first_name": svc.first_name(d.name), "phone": d.phone, "eta_minutes": o.eta_minutes,
                        "status": o.status, "sample": d.is_synthetic} for o, d in rows]}


@router.post("/requests/track/{code}/offers/{offer_id}/{action}")
async def donation_action(code: str, offer_id: str, action: str, requester_id: str | None = Depends(auth.current_requester_id),
                          session: AsyncSession = Depends(get_session)) -> dict[str, object]:
    """FR-409: the requester confirms a donation (`donated`) or reports that the donor did not come (`no_show`)."""
    if action not in ("donated", "no_show"):
        raise HTTPException(status_code=404, detail="Unknown action")
    req = await _own_request(session, code, requester_id)
    offer = await session.get(models.Offer, offer_id)
    if offer is None or offer.request_id != req.id:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "That donor is not on this request."})
    ok = await offer_svc.confirm_donation(session, offer) if action == "donated" else await offer_svc.report_no_show(session, offer)
    if not ok:
        raise HTTPException(status_code=409, detail={"code": "not_pending", "message": "That donor is no longer waiting for confirmation."})
    await tick_request(session, req)
    await session.commit()
    return await svc.track(session, req)


@router.get("/board")
async def board(session: AsyncSession = Depends(get_session)) -> dict[str, object]:
    return {"requests": await svc.board(session), "generated_at": clock.now()}


@router.get("/stats")
async def stats(session: AsyncSession = Depends(get_session)) -> dict[str, object]:
    """Landing page counters. Counts include synthetic demo donors, so the page labels them as sample data."""
    from sqlalchemy import func, select

    donors = await session.scalar(select(func.count()).select_from(models.Donor).where(models.Donor.deleted_at.is_(None)))
    synthetic = await session.scalar(select(func.count()).select_from(models.Donor).where(
        models.Donor.deleted_at.is_(None), models.Donor.is_synthetic.is_(True)))
    open_n = await session.scalar(select(func.count()).select_from(models.Request).where(models.Request.status == "open"))
    return {"donors": donors or 0, "synthetic_donors": synthetic or 0, "open_requests": open_n or 0,
            "cities": ["Islamabad", "Rawalpindi"], "hospitals": len(get_index().hospitals)}


@router.get("/health")
async def health(request: Request, session: AsyncSession = Depends(get_session)) -> dict[str, object]:
    from sqlalchemy import text

    from app.ai.llm import get_llm

    settings = get_settings()
    try:
        await session.execute(text("select 1"))
        db = "ok"
    except Exception:  # noqa: BLE001
        db = "down"
    llm = get_llm()
    return {
        "status": "ok" if db == "ok" else "degraded", "db": db,
        "llm": f"{settings.llm_provider}" if llm.available else "fallback (rules)",
        "channel": settings.channel, "demo_mode": settings.demo_mode, "time_compression": get_rules().demo.time_compression,
        "hospitals": len(get_index().hospitals), "time": clock.now(),
    }
