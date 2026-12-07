"""WhatsApp Agents channel: rendering, number replies, sending, polling. Network calls are faked with httpx.MockTransport."""

from __future__ import annotations

import httpx
import pytest
from sqlalchemy import select

from app import clock, db, models
from app.channels import agent_platform as ap
from app.channels import router as conv
from app.channels.base import Button, Outbound
from app.channels.whatsapp import Inbound
from app.config import Settings, get_rules
from app.seed import seed
from app.services import reference
from tests.test_phase2 import NOW

REQ = "+923005559001"
SETTINGS = Settings(wa_agent_requester_key="KEY-R", wa_agent_donor_key="KEY-D", wa_agent_base_url="https://agent.test/v1")


def test_render_numbers_the_buttons_and_adds_a_map_link():
    out = Outbound(text="Confirm?", buttons=[Button("a", "Confirm"), Button("b", "Edit")])
    assert ap.render(out) == "Confirm?\n\n1. Confirm\n2. Edit\n\nReply with the number."
    pin = Outbound(kind="location", text="Hospital", lat=33.7, lng=73.05)
    assert "maps?q=33.7,73.05" in ap.render(pin)


def test_long_text_is_split_at_a_line_break():
    text = "a" * 30 + "\n" + "b" * 30
    assert ap.chunks(text, 40) == ["a" * 30, "b" * 30]
    assert ap.chunks("short", 40) == ["short"] and ap.chunks("", 40) == []
    assert all(len(p) <= 40 for p in ap.chunks("x" * 100, 40))


def test_parse_updates_skips_unknown_shapes():
    body = {"next_offset": 5, "entry": [{"changes": [{"value": {"messages": [
        {"from": "u1", "id": "m1", "type": "text", "text": {"body": "hello"}},
        {"from": "u1", "id": "m2", "type": "image", "image": {"id": "x"}},
        {"id": "m3", "type": "text"}, "junk"]}}]}, {"changes": None}, {}]}
    assert ap.parse_updates(body) == [("u1", "m1", "text", "hello"), ("u1", "m2", "image", "")]
    assert ap.parse_updates({}) == []


@pytest.fixture
async def session_factory(tmp_path):
    ap.OWNERS.clear()
    clock.set_now(NOW)
    db.init_engine(f"sqlite+aiosqlite:///{tmp_path / 'ag.db'}")
    await db.create_all()
    async with db.session_factory()() as s:
        await seed(s)
        await reference.sync_hospitals(s)
        await s.commit()
    yield db.session_factory()
    await db.get_engine().dispose()
    clock.set_now(None)


def channel(handler):
    return ap.AgentPlatformChannel(SETTINGS, get_rules(), httpx.AsyncClient(transport=httpx.MockTransport(handler)))


async def test_send_needs_a_known_phone_and_an_owner_who_has_written(session_factory):
    seen: list[httpx.Request] = []

    def ok(req):
        seen.append(req)
        return httpx.Response(200, json={"messages": [{"id": "wamid.1"}]})

    ch = channel(ok)
    async with session_factory() as s:
        assert (await ch.send(s, "+923009999999", Outbound(text="hi"))).error == "no agent chat for this phone"
        assert (await ch.send(s, REQ, Outbound(text="hi"))).error == "owner has not messaged this agent yet"
        s.add(models.Message(channel="agent", direction="in", phone=REQ, kind="text", body={"text": "hi", "agent_user": "u-77"},
                             wa_message_id="m0", status="received"))
        await s.flush()
        res = await ch.send(s, REQ, Outbound(kind="buttons", text="Confirm?", buttons=[Button("x:1", "Yes"), Button("x:2", "No")]))
        assert res.ok and res.channel == "agent" and res.wa_message_id == "wamid.1"
        assert seen[0].headers["authorization"] == "Bearer KEY-R" and str(seen[0].url) == "https://agent.test/v1/messages"
        sent = __import__("json").loads(seen[0].content)
        assert sent["to"] == "u-77" and "1. Yes" in sent["text"]["body"]
        # the message is stored, so a typed "2" now means the "No" button
        assert await ap.button_for_number(s, REQ, "2") == "x:2"
        assert await ap.button_for_number(s, REQ, "3") is None and await ap.button_for_number(s, REQ, "haan") is None


async def test_a_failed_send_returns_not_ok_so_the_simulated_phone_takes_over(session_factory):
    ch = channel(lambda req: httpx.Response(429))
    async with session_factory() as s:
        s.add(models.Message(channel="agent", direction="in", phone=REQ, kind="text", body={"agent_user": "u"}, status="received"))
        await s.flush()
        assert (await ch.send(s, REQ, Outbound(text="x"))).ok is False


async def test_send_respects_the_per_minute_cap(session_factory):
    ch = channel(lambda req: httpx.Response(200, json={}))
    async with session_factory() as s:
        s.add(models.Message(channel="agent", direction="in", phone=REQ, kind="text", body={"agent_user": "u"}, status="received"))
        await s.flush()
        cap = get_rules().channels.agent_sends_per_minute
        results = [(await ch.send(s, REQ, Outbound(text=f"m{i}"))).ok for i in range(cap + 2)]
        assert results == [True] * cap + [False, False]


async def test_poller_turns_a_message_into_a_reply_and_remembers_the_sender(session_factory):
    calls: list[str] = []
    replies: list[dict] = []

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append(req.url.path)
        if req.url.path.endswith("/updates"):
            if len(calls) == 1:
                return httpx.Response(200, json={"next_offset": 9, "entry": [{"changes": [{"value": {"messages": [
                    {"from": "u-5", "id": "m-1", "type": "text", "text": {"body": "hello"}}]}}]}]})
            assert req.url.params["offset"] == "9"  # the offset is passed back
            return httpx.Response(204)
        replies.append(__import__("json").loads(req.content))
        return httpx.Response(200, json={"messages": [{"id": "w"}]})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    from app.channels import whatsapp
    whatsapp.set_channel(ap.AgentPlatformChannel(SETTINGS, get_rules(), client))
    try:
        link = ap.links_from(SETTINGS)[0]
        await ap.poll_forever(link, session_factory, SETTINGS, get_rules(), client, max_rounds=2)
    finally:
        whatsapp.set_channel(None)
    assert replies and replies[0]["to"] == "u-5"  # the help reply went back through the agent chat
    async with session_factory() as s:
        row = await s.scalar(select(models.Message).where(models.Message.wa_message_id == "m-1"))
        assert row.channel == "agent" and row.body["agent_user"] == "u-5"


async def test_a_typed_number_confirms_a_draft_like_the_button(session_factory):
    async with session_factory() as s:
        await conv.handle_inbound(s, Inbound("a1", REQ, "text", text="Emergency! PIMS mein abhi 1 bag O+ chahiye, accident hua hai"), channel="agent")
        await s.commit()
    link = ap.links_from(SETTINGS)[0]
    async with session_factory() as s:
        assert await ap.button_for_number(s, REQ, "1") is not None  # the summary carried Confirm / Edit buttons
    await ap.handle_update(session_factory, link, "u-1", "a2", "text", "1")
    async with session_factory() as s:
        assert await s.scalar(select(models.Request).where(models.Request.raw_text.contains("PIMS"))) is not None


@pytest.mark.parametrize("status,stops", [(401, True), (409, True), (500, False)])
async def test_poller_stops_on_bad_key_or_second_poller(session_factory, status, stops):
    n = 0

    def handler(req):
        nonlocal n
        n += 1
        return httpx.Response(status)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))

    async def no_sleep(_s):
        return None

    await ap.poll_forever(ap.links_from(SETTINGS)[0], session_factory, SETTINGS, get_rules(), client, sleep=no_sleep, max_rounds=3)
    assert (n == 1) is stops


async def test_unsupported_message_types_get_the_text_only_reply(session_factory):
    from app.channels import whatsapp
    whatsapp.set_channel(ap.AgentPlatformChannel(SETTINGS, get_rules(), httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={})))))
    try:
        await ap.handle_update(session_factory, ap.links_from(SETTINGS)[1], "u-2", "img-1", "image", "")
    finally:
        whatsapp.set_channel(None)
    async with session_factory() as s:
        outs = (await s.scalars(select(models.Message).where(models.Message.direction == "out"))).all()
        assert outs and outs[0].channel == "agent"  # the reply goes to the chat that just wrote, not the simulated phone
