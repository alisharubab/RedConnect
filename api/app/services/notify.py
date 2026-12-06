"""Sending messages through the channel adapter, with the language and wording rules in one place."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app import clock, models
from app.channels.base import Button, Outbound, SendResult
from app.channels.messages import msg, norm_lang
from app.channels.whatsapp import get_channel

_DAY = {"en": ("today", "tomorrow"), "roman_ur": ("aaj", "kal"), "ur": ("آج", "کل")}
_BY = {"en": "by", "roman_ur": "tak", "ur": "تک"}


def when_phrase(when: datetime | None, lang: str | None) -> str:
    """'by 10 pm today' style phrase for messages. Western digits, 12-hour clock (UI/UX section 9)."""
    lg = norm_lang(lang)
    if when is None:
        return {"en": "as soon as possible", "roman_ur": "jald az jald", "ur": "جلد از جلد"}[lg]
    local = when.astimezone(clock.tz())
    today = clock.today()
    delta = (local.date() - today).days
    day = _DAY[lg][0] if delta <= 0 else _DAY[lg][1] if delta == 1 else local.strftime("%a %d %b")
    hour = local.strftime("%I:%M %p").lstrip("0").replace(":00", "").replace("AM", "am").replace("PM", "pm")
    return f"{_BY[lg]} {hour} {day}" if lg == "en" else f"{day} {hour} {_BY[lg]}"


async def send(session: AsyncSession, phone: str, out: Outbound, *, force: bool = False) -> SendResult:
    """Deliver through the active channel. Numbers that said STOP get nothing (FR-510) unless `force` (the STOP reply)."""
    if not force:
        conv = await session.get(models.Conversation, phone)
        if conv is not None and (conv.context or {}).get("stopped"):
            return SendResult(False, "opted_out", "recipient sent STOP")
    return await get_channel().send(session, phone, out)


async def to_requester(
    session: AsyncSession, request: models.Request, key: str, buttons: list[Button] | None = None, **vars: object
) -> SendResult | None:
    """One short message per event (FR-504). Silent when the request has no contact number."""
    if request.requester_id is None:
        return None
    requester = await session.get(models.Requester, request.requester_id)
    if requester is None:
        return None
    lang = norm_lang(request.language)
    out = Outbound(kind="buttons" if buttons else "text", text=msg(key, lang, **vars), buttons=buttons or [],
                   purpose=f"requester:{key}", request_id=request.id)
    return await send(session, requester.phone, out)


def buttons(*pairs: tuple[str, str]) -> list[Button]:
    return [Button(id=i, title=t) for i, t in pairs]
