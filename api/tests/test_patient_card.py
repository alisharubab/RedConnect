"""Patient card: parsed from labelled lines, stored, and shown to a donor only after that donor accepts (BR-08)."""

from __future__ import annotations

from sqlalchemy import select

from app import models
from app.ai.patient import parse_card
from tests.test_phase2 import API, DA, DB_, REQ, button_id, c, login, outs, say  # noqa: F401

TEAM_MESSAGE = """Name: Ambreen Ahmad
Age: 60
Case: ITP
Blood Group Required: O+
Bags Required: 1
Needed By: tonight 9 pm
Hospital: PIMS
Attendant Contact: 0313 5037478"""


def test_parses_the_teams_format():
    card = parse_card(TEAM_MESSAGE)
    assert (card.name, card.age, card.condition, card.attendant_phone) == ("Ambreen Ahmad", 60, "ITP", "+923135037478")
    assert card.any


def test_labels_on_one_line_and_odd_values():
    card = parse_card("Patient name: Ali Raza, Age: 7 Case: thalassemia Blood Group Required: Any Hospital: Shifa H-8")
    assert (card.name, card.age, card.condition) == ("Ali Raza", 7, "thalassemia") and card.attendant_phone is None
    assert parse_card("Age: 400").age is None and parse_card("Age: abc").age is None
    assert parse_card("Attendant Contact: 12345").attendant_phone is None  # not a Pakistani mobile number
    assert not parse_card("PIMS mein 2 bag O+ chahiye").any
    assert parse_card("Name: " + "x" * 300).name == "x" * 80


async def test_the_card_reaches_the_donor_only_after_accepting(c):  # noqa: F811
    await say(c, REQ, TEAM_MESSAGE.replace("Blood Group Required: O+", "Blood Group Required: O+, 1 bag, accident"))
    last = (await outs(c, REQ))[-1]
    await say(c, REQ, button=button_id(last, "draft:confirm:"))
    donor_texts = [m["body"].get("text", "") for m in await outs(c, DA)]
    offer = next(t for t in donor_texts if "Can you donate" in t)
    assert "Ambreen" not in offer and "ITP" not in offer and "0313" not in offer  # nothing before accepting
    await say(c, DA, "haan, 20 minute mein")
    after = [m["body"].get("text", "") for m in await outs(c, DA)]
    assert any("Patient: Ambreen Ahmad, age 60." in t and "Case: ITP." in t for t in after)
    assert any("+923135037478" in t for t in after)  # the attendant number, not the chat number
    assert not any("+923005559001" in t for t in after)
    # the other donor, who never accepted, gets none of it
    assert not any("Ambreen" in m["body"].get("text", "") or "ITP" in m["body"].get("text", "") for m in await outs(c, DB_))


async def test_public_pages_never_carry_the_card(c):  # noqa: F811
    await say(c, REQ, TEAM_MESSAGE)
    await say(c, REQ, button=button_id((await outs(c, REQ))[-1], "draft:confirm:"))
    await login(c)
    row = max((await c.get(f"{API}/admin/requests")).json()["requests"], key=lambda r: r["created_at"])  # the newest, not a seeded sample
    pub = (await c.get(f"{API}/requests/track/{row['code']}")).text
    assert "Ambreen" not in pub and "ITP" not in pub and "5037478" not in pub
    detail = (await c.get(f"{API}/admin/requests/{row['id']}")).json()
    assert detail["patient"]["name"] == "Ambreen Ahmad" and detail["patient"]["age"] == 60


async def test_web_donor_view_hides_the_card_until_accepted(c):  # noqa: F811
    from app import db
    await say(c, REQ, TEAM_MESSAGE)
    await say(c, REQ, button=button_id((await outs(c, REQ))[-1], "draft:confirm:"))
    async with db.session_factory()() as s:
        donor = await s.scalar(select(models.Donor).where(models.Donor.phone == DA))
        offer = await s.scalar(select(models.Offer).where(models.Offer.donor_id == donor.id).order_by(models.Offer.sent_at.desc()))
        from app.routers.donors import _offer_view
        before = await _offer_view(s, offer)
    assert before["patient"] is None and before["requester_phone"] is None
    await say(c, DA, "haan")
    async with db.session_factory()() as s:
        offer = await s.get(models.Offer, offer.id)
        after = await _offer_view(s, offer)
    assert after["patient"] == {"name": "Ambreen Ahmad", "age": 60, "condition": "ITP"}
    assert after["requester_phone"] == "+923135037478"


async def test_blood_group_any_is_accepted_and_matches_every_group(c):  # noqa: F811
    from app.matching.compat import GROUPS, compatible_donors

    await say(c, REQ, "Name: A B\nAge: 30\nCase: ITP\nBlood Group Required: Any\nBags Required: 1\nNeeded By: tonight 9 pm\nHospital: PIMS")
    reply = (await outs(c, REQ))[-1]["body"]
    assert any(b["id"].startswith("draft:confirm:") for b in reply.get("buttons", []))
    assert set(compatible_donors("Any")) == set(GROUPS)
    assert "Unknown" not in compatible_donors("Any")


async def test_english_is_the_default_and_a_person_can_switch(c):  # noqa: F811
    from app.channels.router import requested_language

    p = "+923005558010"
    await say(c, p, "hello")
    assert "Name:" in (await outs(c, p))[-1]["body"]["text"]  # English format example, not Roman Urdu
    assert requested_language("roman urdu") == "roman_ur" and requested_language("English") == "en"
    assert requested_language("PIMS mein 2 bag chahiye") is None
    await say(c, p, "roman urdu")
    await say(c, p, "hello")
    assert "Name:" in (await outs(c, p))[-1]["body"]["text"]
    await say(c, p, "english")
    assert "English" in (await outs(c, p))[-1]["body"]["text"]


async def test_donor_who_does_not_know_their_group_is_registered_but_never_matched(c):  # noqa: F811
    from app import db
    from app.matching.compat import compatible_donors

    p = "+923005558011"
    await say(c, p, "JOIN")
    for text in ["Hira Khan", "DONT KNOW", "F", "14-03-1994", "yes", "NEVER"]:
        await say(c, p, text)
    await say(c, p, lat=33.68123, lng=73.01234)
    async with db.session_factory()() as s:
        d = await s.scalar(select(models.Donor).where(models.Donor.phone == p))
    assert d is not None and d.blood_group == "Unknown"
    for g in ("O+", "A-", "AB+", "Any"):
        assert "Unknown" not in compatible_donors(g)


async def test_missing_bags_and_time_are_asked_by_name_then_skippable(c):  # noqa: F811
    await say(c, REQ, "Name: A B\nAge: 30\nCase: ITP\nBlood Group Required: O+\nHospital: PIMS")
    ask = (await outs(c, REQ))[-1]["body"]["text"]
    assert ask.startswith("Blood request:") and "number of bags" in ask and "date and time" in ask and "SKIP" in ask
    await say(c, REQ, "2 bags, tonight 9 pm")
    last = (await outs(c, REQ))[-1]["body"]
    assert "2 bag(s)" in last["text"] and any(b["id"].startswith("draft:confirm:") for b in last.get("buttons", []))


async def test_skip_continues_with_flagged_assumptions(c):  # noqa: F811
    await say(c, REQ, "Name: A B\nAge: 30\nCase: ITP\nBlood Group Required: O+\nHospital: PIMS")
    await say(c, REQ, "skip")
    last = (await outs(c, REQ))[-1]["body"]
    assert "1 bag(s)" in last["text"] and any(b["id"].startswith("draft:confirm:") for b in last.get("buttons", []))


async def test_test_chats_say_which_role_they_are(c, monkeypatch):  # noqa: F811
    from app import config

    monkeypatch.setattr(config.get_settings(), "channel", "agent")
    await say(c, REQ, "hi")
    assert "RECEIVER test chat" in (await outs(c, REQ))[-1]["body"]["text"]
    await say(c, DA, "hi")
    assert "DONOR test chat" in (await outs(c, DA))[-1]["body"]["text"]
