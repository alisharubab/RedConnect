"""End-to-end API flow over an ASGI client and a temporary SQLite file: draft -> confirm -> track -> console."""

from __future__ import annotations

import json
import re
from datetime import datetime

import httpx
import pytest

from app import clock, db
from app.ai.llm import set_llm
from app.config import get_settings
from app.main import create_app
from app.seed import seed

NOW = datetime.fromisoformat("2026-12-06T14:00:00+05:00")
PHONE = re.compile(r"\+?92\s?3\d{2}\s?\d{7}|03\d{2}[\s-]?\d{7}")
API = "/api/v1"


@pytest.fixture
async def client(tmp_path):
    clock.set_now(NOW)
    set_llm(None)  # rules fallback: no network, deterministic
    db.init_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    await db.create_all()
    async with db.session_factory()() as s:
        await seed(s)
    from app import auth
    from app.services import reference

    async with db.session_factory()() as s:
        await reference.sync_hospitals(s)
        await auth.ensure_admin(s)
        await s.commit()
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    await db.get_engine().dispose()
    clock.set_now(None)


async def login(c: httpx.AsyncClient) -> None:
    s = get_settings()
    r = await c.post(f"{API}/admin/login", json={"email": s.admin_email, "password": s.admin_password})
    assert r.status_code == 200, r.text


async def test_health(client):
    r = await client.get(f"{API}/health")
    assert r.status_code == 200 and r.json()["db"] == "ok" and r.json()["hospitals"] > 50


async def test_hospital_lookup_both_cities(client):
    for text, city in [("PIMS", "Islamabad"), ("Holy Family hospital", "Rawalpindi"), ("پمز", "Islamabad")]:
        m = (await client.get(f"{API}/hospitals/lookup", params={"text": text})).json()["match"]
        assert m and m["hospital"]["city"] == city, text
        assert m["hospital"]["lat"] and m["hospital"]["lng"]


async def test_request_flow_roman_urdu_to_ranked_donors(client):
    r = await client.post(f"{API}/requests/draft", json={"text": "PIMS mein kal subah tak 2 bag O+ chahiye, surgery hai",
                                                          "contact_phone": "0312 1234567"})
    assert r.status_code == 200, r.text
    u = r.json()
    assert u["blood_group"]["value"] == "O+" and u["units"]["value"] == 2
    assert u["hospital"]["hospital"]["name"].startswith("Pakistan Institute") or "PIMS" in u["hospital"]["hospital"]["name"]
    assert u["can_confirm"] and u["blood_group"]["source"] == "O+"

    c = await client.post(f"{API}/requests/draft/{u['draft_id']}/confirm", json={"share_requester_phone": False})
    assert c.status_code == 200, c.text
    code = c.json()["code"]
    assert len(code) >= 8
    # confirming twice returns the same request
    again = await client.post(f"{API}/requests/draft/{u['draft_id']}/confirm", json={})
    assert again.json()["code"] == code

    t = (await client.get(f"{API}/requests/track/{code}")).json()
    assert t["blood_group"] == "O+" and t["units_needed"] == 2 and t["units_covered"] == 0
    assert not PHONE.search(json.dumps(t))

    await login(client)
    listing = (await client.get(f"{API}/admin/requests")).json()["requests"]
    mine = next(x for x in listing if x["code"] == code)
    detail = (await client.get(f"{API}/admin/requests/{mine['id']}")).json()
    assert detail["candidates"], "expected ranked donors near PIMS"
    scores = [c["score"] for c in detail["candidates"]]
    assert scores == sorted(scores, reverse=True)
    assert all(c["blood_group"] in {"O+", "O-"} for c in detail["candidates"])  # BR-01: O+ patient
    # FR-604: no raw phone anywhere in the console payloads
    assert not PHONE.search(json.dumps(listing)) and not PHONE.search(json.dumps(detail["candidates"]))
    assert all(c["phone"].startswith("+92 3**") for c in detail["candidates"])
    assert all(c["reason"] for c in detail["candidates"])


async def test_follow_up_then_confirm_blocked_until_group_known(client):
    u = (await client.post(f"{API}/requests/draft", json={"text": "blood chahiye PIMS mein"})).json()
    assert not u["can_confirm"] and "blood_group" in u["blocking"] and u["follow_up"]
    blocked = await client.post(f"{API}/requests/draft/{u['draft_id']}/confirm", json={})
    assert blocked.status_code == 422 and blocked.json()["detail"]["code"] == "missing_blood_group"
    u2 = (await client.post(f"{API}/requests/draft/{u['draft_id']}/answer", json={"text": "B+"})).json()
    assert u2["blood_group"]["value"] == "B+" and u2["can_confirm"]


async def test_never_more_than_two_follow_ups(client):
    u = (await client.post(f"{API}/requests/draft", json={"text": "blood chahiye"})).json()
    for text in ("nahi pata", "pata nahi"):
        u = (await client.post(f"{API}/requests/draft/{u['draft_id']}/answer", json={"text": text})).json()
    assert u["follow_up"] is None  # FR-204


async def test_unlisted_hospital_is_accepted_and_flagged(client):
    u = (await client.post(f"{API}/requests/draft", json={"text": "A+ 1 bag Thalassemia Centre Rawalpindi chahiye"})).json()
    assert u["can_confirm"] and not u["hospital_listed"]
    code = (await client.post(f"{API}/requests/draft/{u['draft_id']}/confirm", json={})).json()["code"]
    await login(client)
    row = next(x for x in (await client.get(f"{API}/admin/requests")).json()["requests"] if x["code"] == code)
    assert "unknown_hospital" in row["flags"] and not row["hospital_listed"]


async def test_payment_mention_is_held_for_review(client):
    u = (await client.post(f"{API}/requests/draft", json={"text": "O+ chahiye PIMS, will pay Rs 5000"})).json()
    code = (await client.post(f"{API}/requests/draft/{u['draft_id']}/confirm", json={})).json()["code"]
    t = (await client.get(f"{API}/requests/track/{code}")).json()
    assert t["status"] == "pending_review"


async def test_admin_routes_need_login(client):
    assert (await client.get(f"{API}/admin/requests")).status_code == 401
    bad = await client.post(f"{API}/admin/login", json={"email": "x@y.z", "password": "nope"})
    assert bad.status_code == 401


async def test_board_is_anonymous(client):
    board = (await client.get(f"{API}/board")).json()["requests"]
    assert board
    blob = json.dumps(board)
    assert not PHONE.search(blob)
    for item in board:
        assert set(item) == {"blood_group", "component", "units_needed", "units_covered", "urgency", "area", "city",
                             "age_minutes", "sample"}


def donor_payload(**kw):
    base = {"name": "Test Donor", "phone": "0321 5550199", "blood_group": "O+", "sex": "male", "dob": "1994-03-02",
            "weight_band": "50_plus", "area_id": "islamabad-g-8", "consent": True}
    base.update(kw)
    return base


async def test_donor_registration_and_profile(client):
    r = await client.post(f"{API}/donors", json=donor_payload())
    assert r.status_code == 201, r.text
    me = (await client.get(f"{API}/donors/me")).json()
    assert me["blood_group"] == "O+" and me["eligibility"]["eligible"] and "pre-check" in me["eligibility"]["note"]
    dup = await client.post(f"{API}/donors", json=donor_payload())
    assert dup.status_code == 409


async def test_registration_blocks_with_a_clear_reason(client):
    under_age = await client.post(f"{API}/donors", json=donor_payload(dob="2012-01-01", phone="0321 5550111"))
    assert under_age.status_code == 422 and "18" in under_age.json()["detail"]["message"]
    light = await client.post(f"{API}/donors", json=donor_payload(weight_band="under_50", phone="0321 5550112"))
    assert light.status_code == 422 and "50 kg" in light.json()["detail"]["message"]
    no_consent = await client.post(f"{API}/donors", json=donor_payload(consent=False, phone="0321 5550113"))
    assert no_consent.status_code == 422


async def test_recent_donation_sets_next_eligible_and_pauses_matching(client):
    r = await client.post(f"{API}/donors", json=donor_payload(last_donation_date="2026-11-20", phone="0321 5550114"))
    me = r.json()
    assert not me["eligibility"]["eligible"] and me["eligibility"]["eligible_on"] == "2027-02-18"  # male: +90 days


async def test_donor_delete_removes_personal_fields(client):
    await client.post(f"{API}/donors", json=donor_payload(phone="0321 5550115"))
    assert (await client.delete(f"{API}/donors/me")).status_code == 204
    assert (await client.get(f"{API}/donors/me")).status_code == 401
