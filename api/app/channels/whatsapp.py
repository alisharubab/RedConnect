"""WhatsApp Cloud API channel (TRD section 10). Behind ChannelAdapter; the simulated phone is the fallback.

Check Meta's current docs for the API version before going live (WA_API_VERSION). Free-form messages are only
sent inside the 24-hour customer service window; outside it we never fake a send (FR-507).
"""

from __future__ import annotations

import hashlib
import hmac
import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app import clock, models
from app.channels.base import ChannelAdapter, Outbound, SendResult
from app.channels.simulated import SimulatedChannel
from app.config import Settings, get_settings

log = logging.getLogger("redconnect.whatsapp")
WINDOW = timedelta(hours=24)


def verify_signature(app_secret: str, raw_body: bytes, header: str | None) -> bool:
    """X-Hub-Signature-256: 'sha256=' + HMAC-SHA256(app secret, raw body). Constant-time compare."""
    if not app_secret or not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header.removeprefix("sha256="))


@dataclass
class Inbound:
    wa_message_id: str | None
    phone: str  # E.164 with a leading +
    kind: str  # text | button | location | unsupported
    text: str = ""
    button_id: str | None = None
    lat: float | None = None
    lng: float | None = None


def parse_webhook(payload: dict[str, Any]) -> list[Inbound]:
    """Flatten a Cloud API webhook body into inbound events. Unknown shapes are ignored, never raised."""
    out: list[Inbound] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for m in change.get("value", {}).get("messages", []) or []:
                phone = "+" + str(m.get("from", "")).lstrip("+")
                base = {"wa_message_id": m.get("id"), "phone": phone}
                t = m.get("type")
                if t == "text":
                    out.append(Inbound(kind="text", text=m.get("text", {}).get("body", ""), **base))
                elif t == "interactive":
                    inter = m.get("interactive", {})
                    reply = inter.get("button_reply") or inter.get("list_reply") or {}
                    out.append(Inbound(kind="button", button_id=reply.get("id"), text=reply.get("title", ""), **base))
                elif t == "button":  # quick reply from a template
                    out.append(Inbound(kind="button", button_id=m.get("button", {}).get("payload"),
                                       text=m.get("button", {}).get("text", ""), **base))
                elif t == "location":
                    loc = m.get("location", {})
                    out.append(Inbound(kind="location", lat=loc.get("latitude"), lng=loc.get("longitude"), **base))
                else:  # audio, image, sticker, ...
                    out.append(Inbound(kind="unsupported", **base))
    return out


def payload_for(phone: str, msg: Outbound) -> dict[str, Any]:
    to = phone.lstrip("+")
    base: dict[str, Any] = {"messaging_product": "whatsapp", "to": to}
    if msg.kind == "buttons" and msg.buttons:
        return {**base, "type": "interactive", "interactive": {
            "type": "button", "body": {"text": msg.text[:1024]},
            "action": {"buttons": [{"type": "reply", "reply": {"id": b.id, "title": b.title[:20]}} for b in msg.buttons[:3]]},
        }}
    if msg.kind == "location_request":
        return {**base, "type": "interactive", "interactive": {
            "type": "location_request_message", "body": {"text": msg.text[:1024]}, "action": {"name": "send_location"}}}
    if msg.kind == "location":
        return {**base, "type": "location", "location": {"latitude": msg.lat, "longitude": msg.lng, "name": msg.name or ""}}
    return {**base, "type": "text", "text": {"body": msg.text}}


async def inside_window(session: AsyncSession, phone: str) -> bool:
    conv = await session.get(models.Conversation, phone)
    return bool(conv and conv.last_inbound_at and clock.now() - conv.last_inbound_at < WINDOW)


class WhatsAppChannel:
    name = "whatsapp"

    def __init__(self, settings: Settings | None = None, client: httpx.AsyncClient | None = None) -> None:
        self.s = settings or get_settings()
        self._client = client

    @property
    def configured(self) -> bool:
        s = self.s
        return bool(s.wa_access_token and s.wa_phone_number_id and s.wa_api_version)

    async def send(self, session: AsyncSession, phone: str, msg: Outbound) -> SendResult:
        if not self.configured:
            return SendResult(False, self.name, "not configured")
        if not await inside_window(session, phone):
            # No template is configured in this build, so we never send free-form text outside the window.
            return SendResult(False, self.name, "outside 24h window")
        url = f"https://graph.facebook.com/{self.s.wa_api_version}/{self.s.wa_phone_number_id}/messages"
        try:
            client = self._client or httpx.AsyncClient(timeout=8)
            try:
                r = await client.post(url, json=payload_for(phone, msg),
                                      headers={"Authorization": f"Bearer {self.s.wa_access_token}"})
            finally:
                if self._client is None:
                    await client.aclose()
            if r.status_code >= 400:
                err = (r.json().get("error", {}) if r.headers.get("content-type", "").startswith("application/json") else {})
                return SendResult(False, self.name, f"{err.get('code', r.status_code)}")  # e.g. 131030 not allowlisted
            wa_id = (r.json().get("messages") or [{}])[0].get("id")
            session.add(models.Message(channel=self.name, direction="out", phone=phone, donor_id=msg.donor_id,
                                       request_id=msg.request_id, kind=msg.kind, body=msg.body(), status="sent",
                                       wa_message_id=wa_id))
            await session.flush()
            return SendResult(True, self.name, wa_message_id=wa_id)
        except Exception as exc:  # noqa: BLE001 - network failures must not break a request
            log.warning("whatsapp send failed: %s", type(exc).__name__)
            return SendResult(False, self.name, type(exc).__name__)


class FallbackChannel:
    """Primary channel first; on failure the same message goes to the simulated phone (never lose a message)."""

    def __init__(self, primary: ChannelAdapter, fallback: ChannelAdapter) -> None:
        self.primary, self.fallback = primary, fallback
        self.name = primary.name

    async def send(self, session: AsyncSession, phone: str, msg: Outbound) -> SendResult:
        res = await self.primary.send(session, phone, msg)
        if res.ok:
            return res
        fb = await self.fallback.send(session, phone, msg)
        return SendResult(fb.ok, fb.channel, error=res.error)


_channel: ChannelAdapter | None = None


def get_channel() -> ChannelAdapter:
    global _channel
    if _channel is None:
        s = get_settings()
        sim = SimulatedChannel()
        if s.channel == "agent":
            from app.channels.agent_platform import (
                AgentPlatformChannel,  # late import: it imports Inbound from here
            )

            _channel = FallbackChannel(AgentPlatformChannel(s), sim)
        else:
            _channel = sim if s.channel == "simulated" else FallbackChannel(WhatsAppChannel(s), sim)
    return _channel


def set_channel(ch: ChannelAdapter | None) -> None:
    global _channel
    _channel = ch
