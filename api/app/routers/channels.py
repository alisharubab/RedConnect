"""Channel routes: the WhatsApp webhook (FR-501 to FR-510) and the simulated phone (FR-508)."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import db, models
from app.channels import router as conv
from app.channels import whatsapp
from app.config import get_settings
from app.db import get_session
from app.services import donors as donor_svc

router = APIRouter()
log = logging.getLogger("redconnect.channels")


# ---------------------------------------------------------------- WhatsApp webhook

@router.get("/webhooks/whatsapp")
async def verify(
    mode: str | None = Query(None, alias="hub.mode"), token: str | None = Query(None, alias="hub.verify_token"),
    challenge: str | None = Query(None, alias="hub.challenge"),
) -> PlainTextResponse:
    expected = get_settings().wa_verify_token
    if mode == "subscribe" and expected and token == expected and challenge is not None:
        return PlainTextResponse(challenge)
    raise HTTPException(403, "verification failed")


async def _process(events: list[whatsapp.Inbound]) -> None:
    for ev in events:
        try:
            async with db.session_factory()() as s:
                await conv.handle_inbound(s, ev, channel="whatsapp")
                await s.commit()
        except Exception:  # noqa: BLE001 - one bad message must not drop the rest
            log.exception("inbound message failed")


@router.post("/webhooks/whatsapp")
async def receive(request: Request, background: BackgroundTasks) -> Response:
    raw = await request.body()
    if not whatsapp.verify_signature(get_settings().wa_app_secret, raw, request.headers.get("x-hub-signature-256")):
        raise HTTPException(403, "bad signature")
    try:
        events = whatsapp.parse_webhook(json.loads(raw))
    except ValueError:
        events = []
    background.add_task(_process, events)  # answer 200 straight away (TRD 10.1)
    return Response(status_code=200)


# ---------------------------------------------------------------- simulated phone

def _sim_enabled() -> None:
    s = get_settings()
    if s.channel != "simulated" and s.app_env == "prod":
        raise HTTPException(404, "not found")


class SimIn(BaseModel):
    phone: str
    text: str = ""
    button_id: str | None = None
    lat: float | None = None
    lng: float | None = None
    client_id: str | None = None


# demo phones the /sim page plays. They belong to the simulator, not to anyone real.
PERSONAS: list[dict[str, Any]] = [
    {"role": "requester", "label": "Requester", "name": "Requester", "phone": "+923005559001"},
    {"role": "donor", "label": "Donor A", "name": "Demo Donor A", "phone": "+923005559002", "blood_group": "O+",
     "sex": "male", "lat": 33.7050, "lng": 73.0560, "area": "G-8, Islamabad", "language": "en"},
    {"role": "donor", "label": "Donor B", "name": "Demo Donor B", "phone": "+923005559003", "blood_group": "O+",
     "sex": "female", "lat": 33.7040, "lng": 73.0480, "area": "G-8, Islamabad", "language": "roman_ur"},
]


async def ensure_personas(session: AsyncSession) -> None:
    """The two demo donors are synthetic rows near PIMS, created on first use (also at start-up with CHANNEL=agent)."""
    for p in PERSONAS:
        if p["role"] != "donor":
            continue
        exists = await session.scalar(select(models.Donor.id).where(models.Donor.phone == p["phone"]))
        if exists is None:
            try:
                async with session.begin_nested():  # two page loads at once may race: the loser just carries on
                    await donor_svc.register(session, donor_svc.NewDonor(
                        name=p["name"], phone=p["phone"], blood_group=p["blood_group"], sex=p["sex"], dob=date(1992, 5, 14),
                        weight_band="50_plus", consent=True, lat=p["lat"], lng=p["lng"], language=p["language"]), synthetic=True)
            except IntegrityError:
                pass
    await session.commit()


@router.get("/sim/personas")
async def personas(session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    """The three phones on the /sim page."""
    _sim_enabled()
    await ensure_personas(session)
    return {"phones": [{k: v for k, v in p.items() if k in ("role", "label", "name", "phone", "blood_group", "language")}
                       for p in PERSONAS], "sample": True, "demo_mode": get_settings().demo_mode}


@router.post("/sim/inbound")
async def sim_inbound(body: SimIn, session: AsyncSession = Depends(get_session)) -> dict[str, bool]:
    _sim_enabled()
    kind = "button" if body.button_id else "location" if body.lat is not None and body.lng is not None else "text"
    ev = whatsapp.Inbound(wa_message_id=body.client_id or f"sim-{uuid.uuid4().hex}", phone=body.phone, kind=kind,
                          text=body.text, button_id=body.button_id, lat=body.lat, lng=body.lng)
    done = await conv.handle_inbound(session, ev, channel="simulated")
    await session.commit()
    return {"processed": done}


@router.get("/sim/outbox/{phone}")
async def outbox(phone: str, after: str | None = None, session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    """Both directions for one simulated phone, oldest first, so the page can draw the chat."""
    _sim_enabled()
    p = "+" + phone.lstrip("+ ")
    stmt = select(models.Message).where(models.Message.phone == p).order_by(models.Message.created_at, models.Message.id)
    rows = (await session.scalars(stmt.limit(200))).all()
    start = 0
    if after:
        ids = [m.id for m in rows]
        start = ids.index(after) + 1 if after in ids else 0
    return {"messages": [{
        "id": m.id, "direction": m.direction, "kind": m.kind, "body": m.body, "ts": m.created_at, "status": m.status,
    } for m in rows[start:]]}
