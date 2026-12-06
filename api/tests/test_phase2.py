"""Phase 2: offers, the agent, the conversation router, WhatsApp plumbing and phone privacy."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
from datetime import datetime, timedelta

import httpx
import pytest
from sqlalchemy import select

from app import auth, clock, db, models
from app.agent import executor, planner
from app.agent.chooser import Choice, choose
from app.ai import donor_reply
from app.ai.llm import set_llm
from app.channels.base import Button, Outbound
from app.channels.whatsapp import parse_webhook, payload_for, verify_signature
from app.config import get_rules, get_settings
from app.main import create_app
from app.matching import eligibility
from app.seed import seed
from app.services import offers as offer_svc
from app.services import reference, risk

NOW = datetime.fromisoformat("2026-12-06T14:00:00+05:00")
API = "/api/v1"
REQ, DA, DB_ = "+923005559001", "+923005559002", "+923005559003"
PHONE = re.compile(r"\+?92\s?3\d{2}\s?\d{7}|\b03\d{2}[\s-]?\d{7}")
MSG = "PIMS mein kal subah tak 1 bag O+ chahiye, surgery hai"


@pytest.fixture
async def c(tmp_path):
    clock.set_now(NOW)
    set_llm(None)
    db.init_engine(f"sqlite+aiosqlite:///{tmp_path / 'p2.db'}")
    await db.create_all()
    async with db.session_factory()() as s:
        await seed(s)
        await reference.sync_hospitals(s)
        await auth.ensure_admin(s)
        await s.commit()
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assert (await client.get(f"{API}/sim/personas")).status_code == 200
        yield client
    await db.get_engine().dispose()
    clock.set_now(None)


async def say(c, phone, text="", button=None, lat=None, lng=None, client_id=None):
    body = {"phone": phone, "text": text, "button_id": button, "lat": lat, "lng": lng, "client_id": client_id}
    r = await c.post(f"{API}/sim/inbound", json=body)
    assert r.status_code == 200, r.text
    return r.json()["processed"]


async def inbox(c, phone):
    return (await c.get(f"{API}/sim/outbox/{phone.lstrip('+')}")).json()["messages"]


async def outs(c, phone):
    return [m for m in await inbox(c, phone) if m["direction"] == "out"]


def button_id(msg, prefix):
    return next(b["id"] for b in msg["body"].get("buttons", []) if b["id"].startswith(prefix))


async def login(c):
    s = get_settings()
    r = await c.post(f"{API}/admin/login", json={"email": s.admin_email, "password": s.admin_password})
    assert r.status_code == 200


async def open_request(c, text=MSG, phone=REQ):
    """A request confirmed from WhatsApp, the way a requester does it."""
    await say(c, phone, text)
    last = (await outs(c, phone))[-1]
    await say(c, phone, button=button_id(last, "draft:confirm:"))
    await login(c)
    rows = (await c.get(f"{API}/admin/requests")).json()["requests"]
    return next(r for r in rows if r["source_channel"] == "simulated" and r["status"] in ("open", "covered", "pending_review"))


async def offers_for(request_id):
    async with db.session_factory()() as s:
        return list((await s.scalars(select(models.Offer).where(models.Offer.request_id == request_id))).all())


# ---------------------------------------------------------------- pure units

@pytest.mark.parametrize("text,action", [
    ("1", "accept"), ("haan", "accept"), ("yes I can come", "accept"), ("ji haan 20 min mein aa raha hun", "accept"),
    ("2", "decline"), ("nahi", "decline"), ("sorry I can't", "decline"), ("STOP", "stop"),
    ("abhi nahi, ek hafta baad", "snooze"), ("kahan hai hospital?", "question"), ("hmm", "unclear"),
])
def test_donor_reply_rules(text, action):
    assert donor_reply.parse_with_rules(text).action == action


def test_donor_reply_eta_and_reason():
    assert donor_reply.parse_with_rules("haan 20 minute mein").eta_minutes == 20
    assert donor_reply.parse_with_rules("yes in half an hour").eta_minutes == 30
    assert donor_reply.parse_with_rules("nahi, abhi donate kiya tha, recently donated").decline_reason == "recently_donated"


def test_quiet_hours_and_critical(rules):
    night = NOW.replace(hour=2)
    from types import SimpleNamespace as NS
    assert executor.in_quiet_hours(night, rules) and not executor.in_quiet_hours(NOW, rules)
    assert not executor.may_send(NS(urgency="urgent"), night, rules)
    assert executor.may_send(NS(urgency="critical"), night, rules)
    assert executor.may_send(NS(urgency="urgent"), NOW, rules)


def snap(**kw):
    base = dict(urgency="urgent", minutes_left=600, needed=2, committed=0, in_flight=3, wave=1, wave_count=3, wave_n=5,
                wait_min=15, elapsed_min=16, replies=1, eligible_here=4, eligible_next=9, radius_km=8, next_radius_km=15,
                alerted=False, card_published=False)
    base.update(kw)
    return planner.Snapshot(**base)


def test_planner_allowed_and_default(rules):
    s = snap()
    ids = {a.id for a in planner.allowed_actions(s, rules)}
    assert {planner.ActionId.SEND_WAVE, planner.ActionId.WIDEN_RADIUS, planner.ActionId.ALERT_COORDINATOR,
            planner.ActionId.PUBLISH_CARD, planner.ActionId.WAIT} <= ids
    assert planner.default_action(planner.allowed_actions(s, rules), s).id is planner.ActionId.WIDEN_RADIUS
    last = snap(wave=3, next_radius_km=None, eligible_next=0)
    assert planner.ActionId.WIDEN_RADIUS not in {a.id for a in planner.allowed_actions(last, rules)}
    none_left = snap(wave=3, next_radius_km=None, eligible_here=0, eligible_next=0, in_flight=0)
    assert planner.default_action(planner.allowed_actions(none_left, rules), none_left).id is planner.ActionId.ALERT_COORDINATOR
    assert planner.judgment_due(s) and not planner.judgment_due(snap(elapsed_min=2)) and not planner.judgment_due(snap(committed=2))


class FakeLLM:
    available = True

    def __init__(self, out=None, boom=False):
        self.out, self.boom = out, boom

    async def complete_json(self, **kw):
        if self.boom:
            raise RuntimeError("down")
        return self.out


async def test_chooser_validates_ids(rules):
    s = snap()
    allowed = planner.allowed_actions(s, rules)
    default = planner.default_action(allowed, s)
    ok = await choose(allowed, default, s, FakeLLM(Choice(action_id="SEND_WAVE", rationale="Plenty of donors left nearby.")), 4)
    assert ok.action.id is planner.ActionId.SEND_WAVE and not ok.fallback
    bad = await choose(allowed, default, s, FakeLLM(Choice(action_id="CALL_HOSPITAL", rationale="x")), 4)
    assert bad.action is default and bad.fallback
    down = await choose(allowed, default, s, FakeLLM(boom=True), 4)
    assert down.action is default and down.fallback


def test_risk_bands(rules):
    assert risk.band(risk.score(["payment_mention"], rules), rules) == "review"
    assert risk.band(risk.score(["unknown_hospital", "possible_duplicate"], rules), rules) == "flag"
    assert risk.band(risk.score(["new_requester"], rules), rules) == "ok"
    assert risk.score(list(rules.risk.weights), rules) == 1.0


def test_whatsapp_signature_and_payloads():
    body = b'{"x":1}'
    sig = "sha256=" + hmac.new(b"s3cret", body, hashlib.sha256).hexdigest()
    assert verify_signature("s3cret", body, sig)
    assert not verify_signature("s3cret", body, "sha256=00") and not verify_signature("", body, sig) and not verify_signature("s3cret", body, None)
    p = payload_for("+923001234567", Outbound(kind="buttons", text="Can you donate?",
                                              buttons=[Button("offer:accept:1", "I can donate"), Button("offer:decline:1", "I can't")]))
    assert p["to"] == "923001234567" and p["interactive"]["action"]["buttons"][0]["reply"]["id"] == "offer:accept:1"
    assert payload_for("+923001234567", Outbound(kind="location_request", text="Share"))["interactive"]["type"] == "location_request_message"


def wa_body(mid, text="hi", phone="923001112222"):
    return {"entry": [{"changes": [{"value": {"messages": [{"id": mid, "from": phone, "type": "text", "text": {"body": text}}]}}]}]}


def test_parse_webhook_kinds():
    body = {"entry": [{"changes": [{"value": {"messages": [
        {"id": "a", "from": "923001112222", "type": "text", "text": {"body": "hello"}},
        {"id": "b", "from": "923001112222", "type": "interactive", "interactive": {"button_reply": {"id": "offer:accept:9", "title": "I can donate"}}},
        {"id": "c", "from": "923001112222", "type": "location", "location": {"latitude": 33.7, "longitude": 73.0}},
        {"id": "d", "from": "923001112222", "type": "audio"}]}}]}]}
    kinds = [(e.kind, e.button_id) for e in parse_webhook(body)]
    assert kinds == [("text", None), ("button", "offer:accept:9"), ("location", None), ("unsupported", None)]
    assert parse_webhook({"nonsense": True}) == []


# ---------------------------------------------------------------- webhook (FR-509)

async def test_webhook_handshake_signature_and_idempotency(c, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "wa_verify_token", "tok")
    monkeypatch.setattr(s, "wa_app_secret", "s3cret")
    ok = await c.get(f"{API}/webhooks/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "tok", "hub.challenge": "12345"})
    assert ok.status_code == 200 and ok.text == "12345"
    assert (await c.get(f"{API}/webhooks/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "no", "hub.challenge": "1"})).status_code == 403

    raw = json.dumps(wa_body("wamid.1", "hi")).encode()
    assert (await c.post(f"{API}/webhooks/whatsapp", content=raw, headers={"x-hub-signature-256": "sha256=bad"})).status_code == 403
    sig = "sha256=" + hmac.new(b"s3cret", raw, hashlib.sha256).hexdigest()
    for _ in range(2):  # Meta retries: the second delivery must change nothing
        assert (await c.post(f"{API}/webhooks/whatsapp", content=raw, headers={"x-hub-signature-256": sig})).status_code == 200
    async with db.session_factory()() as sess:
        n = len((await sess.scalars(select(models.Message).where(models.Message.wa_message_id == "wamid.1"))).all())
    assert n == 1


async def test_sim_inbound_is_idempotent(c):
    assert await say(c, REQ, "hi", client_id="same-1") is True
    assert await say(c, REQ, "hi", client_id="same-1") is False
    assert len([m for m in await inbox(c, REQ) if m["direction"] == "out"]) == 1  # one help reply, not two


# ---------------------------------------------------------------- the whole happy path over the simulated phones

async def test_whatsapp_request_to_fulfilled(c):
    req = await open_request(c)
    assert req["urgency"] == "urgent" and req["blood_group"] == "O+"
    first_reply = (await outs(c, REQ))[0]["body"]["text"]
    assert "O+" in first_reply and "PIMS" in first_reply or "Pakistan Institute" in first_reply

    # the nearest demo donors were asked, with buttons and typed fallbacks
    offer_a = next(m for m in await outs(c, DA) if "offer:accept:" in json.dumps(m["body"]))
    assert "Your number will be shared" in offer_a["body"]["text"]
    assert not PHONE.search(offer_a["body"]["text"])
    await say(c, DA, "haan 20 minute mein aa raha hun")

    # donor A's number reaches the requester only now (BR-08)
    msgs = [m["body"]["text"] for m in await outs(c, REQ)]
    assert any(DA in t for t in msgs)
    detail = (await c.get(f"{API}/admin/requests/{req['id']}")).json()
    assert detail["status"] == "covered"
    revealed = set(PHONE.findall(json.dumps(detail)))
    assert revealed <= {DA}
    offer_a_row = next(o for o in detail["offers"] if o["status"] == "accepted")
    assert offer_a_row["eta_minutes"] == 20 and offer_a_row["phone"] == DA
    assert all(o["status"] in ("accepted", "cancelled") for o in detail["offers"])  # others released with thanks (FR-410)
    b_offer = next(o for o in detail["offers"] if o["name"] == "Demo Donor B")
    assert b_offer["status"] == "cancelled"
    assert any(m["body"].get("purpose") == "offer_closed" for m in await outs(c, DB_))  # thanked, not left waiting

    # requester confirms the donation (FR-409)
    done = button_id(next(m for m in reversed(await outs(c, REQ)) if "donation:done:" in json.dumps(m["body"])), "donation:done:")
    await say(c, REQ, button=done)
    async with db.session_factory()() as s:
        r = await s.get(models.Request, req["id"])
        donor = await s.scalar(select(models.Donor).where(models.Donor.phone == DA))
        assert (r.units_covered, r.status) == (1, "fulfilled")
        assert donor.last_donation_date == clock.today() and donor.next_eligible_date > clock.today()
    assert any("Thank you for donating" in m["body"]["text"] for m in await outs(c, DA))
    assert (await c.get(f"{API}/requests/track/{req['code']}")).json()["status"] == "fulfilled"


async def test_only_the_requester_can_confirm_a_donation(c):
    req = await open_request(c)
    await say(c, DA, "1")
    done = button_id(next(m for m in reversed(await outs(c, REQ)) if "donation:done:" in json.dumps(m["body"])), "donation:done:")
    await say(c, DB_, button=done)  # a donor tapping the requester's button changes nothing
    await say(c, "+923005559777", button=done)
    async with db.session_factory()() as s:
        assert (await s.get(models.Request, req["id"])).units_covered == 0


async def test_phone_numbers_never_leak_before_acceptance(c):
    req = await open_request(c)
    await login(c)
    blobs = [
        (await c.get(f"{API}/admin/requests")).text,
        (await c.get(f"{API}/admin/requests/{req['id']}")).text,
        (await c.get(f"{API}/admin/review")).text,
        (await c.get(f"{API}/requests/track/{req['code']}")).text,
        (await c.get(f"{API}/board")).text,
        (await c.get(f"{API}/stats")).text,
    ]
    for blob in blobs:
        assert not PHONE.search(blob), blob[:200]
    # after acceptance the public tracking page still shows no numbers, only the requester's own view does
    await say(c, DA, "1")
    assert not PHONE.search((await c.get(f"{API}/requests/track/{req['code']}")).text)
    assert (await c.get(f"{API}/requests/track/{req['code']}/mine")).status_code == 403


# ---------------------------------------------------------------- the agent

async def test_ineligible_donors_are_never_asked_and_daily_limit_holds(c):
    # donor A already received the daily maximum today from other requests
    async with db.session_factory()() as s:
        donor_a = await s.scalar(select(models.Donor).where(models.Donor.phone == DA))
        for _ in range(get_rules().offers.max_per_donor_per_day):
            s.add(models.Offer(request_id="elsewhere", donor_id=donor_a.id, status="expired", sent_at=clock.now()))
        await s.commit()
    req = await open_request(c)
    rows = await offers_for(req["id"])
    assert rows and all(o.donor_id != donor_a.id for o in rows)
    async with db.session_factory()() as s:
        for o in rows:
            d = await s.get(models.Donor, o.donor_id)
            assert eligibility.check(d, clock.today(), get_rules(), now=clock.now()).ok, d.id
            assert d.blood_group in ("O+", "O-")  # compatible with an O+ patient


async def test_silence_widens_the_search_with_a_logged_reason(c):
    req = await open_request(c)
    assert req["wave"] == 1
    before = len(await offers_for(req["id"]))
    clock.set_now(NOW + timedelta(minutes=16))  # urgent wave 1 waits 15 minutes
    res = (await c.post(f"{API}/admin/requests/{req['id']}/tick")).json()
    assert "WIDEN_RADIUS" in res["actions"]
    detail = (await c.get(f"{API}/admin/requests/{req['id']}")).json()
    assert detail["wave"] == 2 and detail["radius_km"] == 15
    ev = next(e for e in detail["timeline"] if e["type"] == "wave_started" and "Wave 2" in e["message"])
    assert ev["rationale"] and "rules default" in ev["rationale"]  # no model answered, so the planner default was used and said so
    assert len(await offers_for(req["id"])) >= before
    # running the same tick again straight away does nothing new (idempotent)
    again = (await c.post(f"{API}/admin/requests/{req['id']}/tick")).json()
    assert again["sent"] == 0 and not [a for a in again["actions"] if a != "alert"]


async def test_dropouts_are_replaced_immediately(c):
    req = await open_request(c, "PIMS mein kal subah tak 2 bag O+ chahiye, surgery hai")
    rows = await offers_for(req["id"])
    sent = [o for o in rows if o.status == "sent"]
    assert len(sent) >= 4
    async with db.session_factory()() as s:
        for o in sent[:-1]:
            await offer_svc.decline(s, await s.get(models.Offer, o.id), "busy")
        await s.commit()
    clock.set_now(NOW + timedelta(seconds=20))
    res = (await c.post(f"{API}/admin/requests/{req['id']}/tick")).json()
    assert "replacement" in res["actions"] and res["sent"] >= 1
    after = await offers_for(req["id"])
    assert len(after) > len(rows)


async def test_expired_offers_are_released(c):
    req = await open_request(c)
    clock.set_now(NOW + timedelta(minutes=31))  # urgent offers expire after 30
    await c.post(f"{API}/admin/requests/{req['id']}/tick")
    statuses = {o.status for o in await offers_for(req["id"])}
    assert "expired" in statuses


async def test_late_acceptance_after_covered_is_politely_refused(c):
    req = await open_request(c)
    await say(c, DA, "1")
    donor_b_offer = next((o for o in await offers_for(req["id"]) if o.status == "cancelled"), None)
    if donor_b_offer is not None:
        async with db.session_factory()() as s:
            d = await s.get(models.Donor, donor_b_offer.donor_id)
        await say(c, d.phone, button=f"offer:accept:{donor_b_offer.id}")
        async with db.session_factory()() as s:
            assert (await s.get(models.Offer, donor_b_offer.id)).status == "cancelled"


# ---------------------------------------------------------------- coordinator actions

async def test_payment_request_is_held_then_approved(c):
    req = await open_request(c, "PIMS mein 2 bag O+ chahiye, hum paise denge, kal subah tak")
    assert req["status"] == "pending_review"
    assert await offers_for(req["id"]) == []  # nobody is asked while it waits
    queue = (await c.get(f"{API}/admin/review")).json()["requests"]
    assert any(q["id"] == req["id"] and q["risk_score"] >= get_rules().risk.review_threshold for q in queue)
    assert (await c.post(f"{API}/admin/requests/{req['id']}/approve", json={})).status_code == 200
    assert len(await offers_for(req["id"])) > 0


async def test_admin_add_exclude_close_and_ineligible_add_refused(c):
    req = await open_request(c)
    async with db.session_factory()() as s:
        young = await s.scalar(select(models.Donor).where(models.Donor.blood_group == "AB+"))
    refused = await c.post(f"{API}/admin/requests/{req['id']}/donors/add", json={"donor_id": young.id})
    assert refused.status_code == 422  # AB+ cannot give to an O+ patient: coordinators cannot override compatibility
    assert (await c.post(f"{API}/admin/requests/{req['id']}/close", json={"note": "found elsewhere"})).status_code == 200
    detail = (await c.get(f"{API}/admin/requests/{req['id']}")).json()
    assert detail["status"] == "closed" and not [o for o in detail["offers"] if o["status"] == "sent"]


# ---------------------------------------------------------------- STOP and onboarding

async def test_stop_halts_messages_and_marks_donor_unavailable(c):
    await open_request(c)
    count = len(await outs(c, DA))
    await say(c, DA, "STOP")
    async with db.session_factory()() as s:
        d = await s.scalar(select(models.Donor).where(models.Donor.phone == DA))
        assert d.status == "unavailable"
        assert not [o for o in await s.scalars(select(models.Offer).where(models.Offer.donor_id == d.id, models.Offer.status == "sent"))]
    after = await outs(c, DA)
    assert len(after) == count + 1 and "will not get more messages" in after[-1]["body"]["text"]
    await say(c, DA, "anything else")
    assert len(await outs(c, DA)) == count + 1


async def test_donor_onboarding_over_whatsapp(c):
    p = "+923005558001"
    await say(c, p, "JOIN")
    for text in ["Hira Khan", "B+", "F", "14-03-1994", "yes", "NEVER"]:
        await say(c, p, text)
    last = (await outs(c, p))[-1]
    assert last["kind"] == "location_request"
    await say(c, p, "I live in G-10")  # a typed address is not enough
    assert (await outs(c, p))[-1]["kind"] == "location_request"
    await say(c, p, lat=33.68123, lng=73.01234)
    async with db.session_factory()() as s:
        d = await s.scalar(select(models.Donor).where(models.Donor.phone == p))
    assert d and d.blood_group == "B+" and d.sex == "female" and (d.lat, d.lng) == (33.68, 73.01)  # approximate area only
    assert "pre-check" in (await outs(c, p))[-1]["body"]["text"]
    await say(c, p, "JOIN")
    assert "already registered" in (await outs(c, p))[-1]["body"]["text"]


async def test_underweight_onboarding_is_declined_kindly(c):
    p = "+923005558002"
    await say(c, p, "JOIN")
    for text in ["Sana Ali", "O-", "F", "02-02-1999", "no", "NEVER"]:
        await say(c, p, text)
    await say(c, p, lat=33.7, lng=73.05)
    async with db.session_factory()() as s:
        assert await s.scalar(select(models.Donor).where(models.Donor.phone == p)) is None


async def test_voice_note_gets_a_polite_text_only_reply(c):
    from app.channels import router as conv
    from app.channels.whatsapp import Inbound
    async with db.session_factory()() as s:
        await conv.handle_inbound(s, Inbound("aud-1", "+923005558003", "unsupported"))
        await s.commit()
    assert "only read text" in (await outs(c, "+923005558003"))[-1]["body"]["text"]


async def test_requester_cookie_shows_donor_numbers_after_web_confirm(c):
    r = await c.post(f"{API}/requests/draft", json={"text": MSG, "contact_phone": "0300 5559001"})
    draft = r.json()["draft_id"]
    conf = await c.post(f"{API}/requests/draft/{draft}/confirm", json={"share_requester_phone": True})
    assert conf.status_code == 200
    code = conf.json()["code"]
    await login(c)
    await c.post(f"{API}/admin/requests/{(await c.get(f'{API}/admin/requests')).json()['requests'][0]['id']}/tick")
    rows = (await c.get(f"{API}/admin/requests")).json()["requests"]
    rid = next(x["id"] for x in rows if x["code"] == code)
    await c.post(f"{API}/admin/requests/{rid}/tick")
    await say(c, DA, "1")
    mine = (await c.get(f"{API}/requests/track/{code}/mine")).json()
    assert [d["phone"] for d in mine["donors"]] == [DA]
    offer_id = mine["donors"][0]["offer_id"]
    done = await c.post(f"{API}/requests/track/{code}/offers/{offer_id}/donated")
    assert done.status_code == 200 and done.json()["units_covered"] == 1


# ---------------------------------------------------------------- FRD section 9 scenarios not covered above

async def test_scenario_noshow_triggers_replacement_with_reason(c):
    req = await open_request(c)
    await say(c, DA, "1")
    noshow = button_id(next(m for m in reversed(await outs(c, REQ)) if "donation:noshow:" in json.dumps(m["body"])), "donation:noshow:")
    before = len(await offers_for(req["id"]))
    await say(c, REQ, button=noshow)
    rows = await offers_for(req["id"])
    assert len(rows) > before and any(o.status == "sent" for o in rows)  # a replacement went out straight away
    detail = (await c.get(f"{API}/admin/requests/{req['id']}")).json()
    types = [e["type"] for e in detail["timeline"]]
    assert "no_show" in types and "request_reopened" in types and "replacement" in types
    assert detail["status"] == "open"


async def test_scenario_silence_reaches_wave_three_and_alerts_coordinator(c):
    req = await open_request(c, "PIMS mein kal subah tak 2 bag O+ chahiye, surgery hai")
    for minutes in (16, 40, 41):
        clock.set_now(NOW + timedelta(minutes=minutes))
        await c.post(f"{API}/admin/requests/{req['id']}/tick")
    detail = (await c.get(f"{API}/admin/requests/{req['id']}")).json()
    assert detail["wave"] == 3 and detail["alerted"] is True
    waves = [e for e in detail["timeline"] if e["type"] == "wave_started"]
    assert len(waves) == 3 and all(e["rationale"] for e in waves)
    assert any(e["type"] == "coordinator_alert" and e["rationale"] for e in detail["timeline"])


async def test_scenario_duplicate_from_second_number_is_linked_and_flagged(c):
    first = await open_request(c)
    await say(c, "+923005558555", MSG)
    last = (await outs(c, "+923005558555"))[-1]
    await say(c, "+923005558555", button=button_id(last, "draft:confirm:"))
    rows = (await c.get(f"{API}/admin/requests")).json()["requests"]
    second = next(r for r in rows if r["id"] != first["id"] and "possible_duplicate" in r["flags"])
    detail = (await c.get(f"{API}/admin/requests/{second['id']}")).json()
    assert detail["duplicate_of"] == first["id"]  # linked, never merged
    assert any(f["type"] == "possible_duplicate" for f in detail["flag_items"])


async def test_scenario_missing_info_asks_at_most_two_questions_then_confirms_with_flags(c):
    p = "+923005558666"
    await say(c, p, "O+ chahiye PIMS")  # group and hospital known; amount and time missing
    for _ in range(3):
        if (await outs(c, p))[-1]["body"].get("buttons"):
            break
        await say(c, p, "pata nahi")
    outbox = await outs(c, p)
    assert any(b["id"].startswith("draft:confirm:") for b in outbox[-1]["body"].get("buttons", [])), "should end on a confirmation"
    assert len([m for m in outbox if not m["body"].get("buttons")]) <= get_rules().extraction.max_follow_ups
    await say(c, p, button=button_id(outbox[-1], "draft:confirm:"))
    await login(c)
    rows = [r for r in (await c.get(f"{API}/admin/requests")).json()["requests"] if r["source_channel"] == "simulated"]
    assert rows and rows[0]["units_needed"] >= 1  # proceeded on stated assumptions


async def test_blood_group_is_never_guessed_over_whatsapp(c):
    p = "+923005558667"
    await say(c, p, "blood chahiye PIMS")
    for _ in range(4):
        await say(c, p, "pata nahi")
    assert not any(b["id"].startswith("draft:confirm:") for m in await outs(c, p) for b in m["body"].get("buttons", []))
    await login(c)
    assert not [r for r in (await c.get(f"{API}/admin/requests")).json()["requests"] if r["source_channel"] == "simulated"]
