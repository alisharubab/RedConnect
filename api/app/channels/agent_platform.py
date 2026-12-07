"""WhatsApp "Agents" channel (testing only, CLAUDE.md rule 2: it sits behind ChannelAdapter like the others).

WhatsApp's Agents feature (Settings > Agents) gives you a private chat with a program you run, reached with an
API key. Two limits shape this file:
- an agent chat can only talk to its owner, so it plays ONE demo person (the "receiver" agent plays the requester,
  the "donor" agent plays Demo Donor A). It cannot message real donors; every other phone stays on the simulated channel.
- there are no reply buttons or location pins. Buttons are sent as a numbered list and a typed "1", "2" or "3" is
  turned back into the button.

The endpoints below come from a community client (muaazdev/whatsapp-agent), not from a Meta document I could read,
so the base URL is configurable and every failure falls back to the simulated phone. Inbound is a long poll:
GET /updates?timeout&limit&offset, then POST /messages to reply. No public URL is needed.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import models
from app.channels.base import Outbound, SendResult
from app.channels.whatsapp import Inbound
from app.config import Rules, Settings, get_rules, get_settings

log = logging.getLogger("redconnect.agent")


# Who to answer for each demo phone. Set the moment a message arrives (the reply to that very message is sent before
# the inbound row is saved) and also stored on the inbound row, so it survives a restart.
OWNERS: dict[str, str] = {}


@dataclass
class AgentLink:
    role: str  # requester | donor
    key: str
    phone: str  # the simulator persona this agent chat plays
    sent: deque[float] = field(default_factory=deque)  # send times in the last minute


def links_from(s: Settings) -> list[AgentLink]:
    out = []
    if s.wa_agent_requester_key:
        out.append(AgentLink("requester", s.wa_agent_requester_key, s.wa_agent_requester_phone))
    if s.wa_agent_donor_key:
        out.append(AgentLink("donor", s.wa_agent_donor_key, s.wa_agent_donor_phone))
    return out


def render(msg: Outbound) -> str:
    """Plain text for a chat that has no buttons or pins."""
    text = msg.text
    if msg.kind in ("location", "location_request") and msg.lat is not None and msg.lng is not None:
        text += f"\nhttps://www.google.com/maps?q={msg.lat},{msg.lng}"
    if msg.buttons:
        lines = [f"{i}. {b.title}" for i, b in enumerate(msg.buttons[:3], start=1)]
        text += "\n\n" + "\n".join(lines) + "\n\nReply with the number."
    return text


def chunks(text: str, limit: int) -> list[str]:
    """Split at a line break near the limit when there is one."""
    out = []
    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)
        cut = cut if cut > limit // 2 else limit
        out.append(text[:cut].rstrip())
        text = text[cut:].lstrip("\n")
    return [*out, text] if text else out


def parse_updates(body: dict[str, Any]) -> list[tuple[str, str, str, str]]:
    """(sender id, message id, type, text) for every message in an /updates body. Unknown shapes are skipped."""
    out = []
    for entry in body.get("entry") or []:
        for change in entry.get("changes") or []:
            for m in (change.get("value") or {}).get("messages") or []:
                if not isinstance(m, dict) or not m.get("from") or not m.get("id"):
                    continue
                kind = str(m.get("type") or "")
                text = str((m.get("text") or {}).get("body") or "") if kind == "text" else ""
                out.append((str(m["from"]), str(m["id"]), kind, text))
    return out


async def _last(session: AsyncSession, phone: str, direction: str, *, with_buttons: bool = False) -> models.Message | None:
    stmt = select(models.Message).where(models.Message.phone == phone, models.Message.direction == direction)
    if with_buttons:
        stmt = stmt.where(models.Message.kind == "buttons")
    return await session.scalar(stmt.order_by(models.Message.created_at.desc(), models.Message.id.desc()).limit(1))


async def button_for_number(session: AsyncSession, phone: str, text: str) -> str | None:
    """A typed 1, 2 or 3 picks that button of the newest message that carried buttons."""
    t = text.strip().rstrip(".")
    if t not in ("1", "2", "3"):
        return None
    last = await _last(session, phone, "out", with_buttons=True)
    buttons = (last.body or {}).get("buttons") if last else None
    if isinstance(buttons, list) and len(buttons) >= int(t):
        return str(buttons[int(t) - 1]["id"])
    return None


class AgentPlatformChannel:
    name = "agent"

    def __init__(self, settings: Settings | None = None, rules: Rules | None = None, client: httpx.AsyncClient | None = None) -> None:
        self.s = settings or get_settings()
        self.rules = rules or get_rules()
        self._client = client
        self.links = {link.phone: link for link in links_from(self.s)}

    async def send(self, session: AsyncSession, phone: str, msg: Outbound) -> SendResult:
        link = self.links.get(phone)
        if link is None:
            return SendResult(False, self.name, "no agent chat for this phone")  # falls back to the simulated phone
        user = OWNERS.get(phone)
        if not user:
            last_in = await _last(session, phone, "in")
            user = (last_in.body or {}).get("agent_user") if last_in else None
        if not user:
            return SendResult(False, self.name, "owner has not messaged this agent yet")
        now = time.monotonic()
        while link.sent and now - link.sent[0] > 60:
            link.sent.popleft()
        parts = chunks(render(msg), self.rules.channels.agent_text_limit)
        if len(link.sent) + len(parts) > self.rules.channels.agent_sends_per_minute:
            return SendResult(False, self.name, "rate limit")
        try:
            client = self._client or httpx.AsyncClient(timeout=10)
            try:
                wa_id = None
                for part in parts:
                    r = await client.post(
                        f"{self.s.wa_agent_base_url}/messages", headers={"Authorization": f"Bearer {link.key}"},
                        json={"messaging_product": "whatsapp", "to": user, "type": "text", "text": {"body": part}})
                    if r.status_code >= 400:
                        return SendResult(False, self.name, str(r.status_code))
                    link.sent.append(time.monotonic())
                    try:
                        wa_id = wa_id or ((r.json().get("messages") or [{}])[0].get("id"))
                    except ValueError:
                        pass
            finally:
                if self._client is None:
                    await client.aclose()
        except Exception as exc:  # noqa: BLE001 - network failures must not break a request
            log.warning("agent send failed: %s", type(exc).__name__)
            return SendResult(False, self.name, type(exc).__name__)
        session.add(models.Message(channel=self.name, direction="out", phone=phone, donor_id=msg.donor_id, request_id=msg.request_id,
                                   kind=msg.kind, body=msg.body(), status="sent", wa_message_id=wa_id))
        await session.flush()
        return SendResult(True, self.name, wa_message_id=wa_id)


# ---------------------------------------------------------------- inbound: long poll

async def handle_update(
    session_factory: async_sessionmaker[AsyncSession], link: AgentLink, user: str, msg_id: str, kind: str, text: str,
) -> None:
    from app.channels import router as conv  # late import: router imports the channel module for sending

    OWNERS[link.phone] = user
    async with session_factory() as s:
        if kind == "text":
            button = await button_for_number(s, link.phone, text)
            ev = Inbound(msg_id, link.phone, "button", button_id=button) if button else Inbound(msg_id, link.phone, "text", text=text)
        else:
            ev = Inbound(msg_id, link.phone, "unsupported")
        done = await conv.handle_inbound(s, ev, channel="agent")
        if done:  # remember who to answer, so later messages (offers, updates) reach the same chat
            row = await s.scalar(select(models.Message).where(models.Message.wa_message_id == msg_id))
            if row is not None:
                row.body = {**(row.body or {}), "agent_user": user}
        await s.commit()


async def poll_forever(
    link: AgentLink, session_factory: async_sessionmaker[AsyncSession], settings: Settings | None = None,
    rules: Rules | None = None, client: httpx.AsyncClient | None = None, sleep: Callable[[float], Any] = asyncio.sleep,
    max_rounds: int | None = None,
) -> None:
    """One poller per key (a second poller on the same key gets HTTP 409). Stops on 401 or 409, backs off otherwise."""
    s, rules = settings or get_settings(), rules or get_rules()
    ch = rules.channels
    own = client is None
    client = client or httpx.AsyncClient(timeout=ch.agent_poll_timeout_s + 10)
    offset: Any = None
    rounds = 0
    try:
        while max_rounds is None or rounds < max_rounds:
            rounds += 1
            params: dict[str, Any] = {"timeout": ch.agent_poll_timeout_s, "limit": ch.agent_poll_limit}
            if offset is not None:
                params["offset"] = offset
            try:
                r = await client.get(f"{s.wa_agent_base_url}/updates", params=params, headers={"Authorization": f"Bearer {link.key}"})
            except httpx.HTTPError as exc:
                log.warning("agent poll failed (%s): %s", link.role, type(exc).__name__)
                await sleep(ch.agent_backoff_s)
                continue
            if r.status_code == 204:
                continue
            if r.status_code == 429:
                await sleep(ch.agent_backoff_s)
                continue
            if r.status_code in (401, 409):
                why = "the API key was rejected" if r.status_code == 401 else "another poller is using this key"
                log.error("agent %s stopped: %s", link.role, why)
                return
            if r.status_code >= 400:
                await sleep(ch.agent_backoff_s)
                continue
            body = r.json()
            for user, msg_id, kind, text in parse_updates(body):
                try:
                    await handle_update(session_factory, link, user, msg_id, kind, text)
                except Exception:  # noqa: BLE001 - one bad message must not stop the poller
                    log.exception("agent message failed")
            offset = body.get("next_offset", offset)
    finally:
        if own:
            await client.aclose()
