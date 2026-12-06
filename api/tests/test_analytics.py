"""Analytics (M10): forecast maths, shortage grid, recommendations, and the API."""

from __future__ import annotations

from datetime import date, timedelta

import httpx
import pytest

from app import auth, clock, db
from app.analytics import sample, shortage
from app.analytics.forecast import forecast, weekday_factors
from app.config import get_rules
from app.main import create_app
from app.seed import seed
from app.services import reference
from tests.test_phase2 import API, NOW

LAST = date(2026, 12, 5)  # a Saturday


def test_flat_history_forecasts_the_same_level():
    out = forecast([4.0] * 60, LAST, horizon=14, level_days=28, season_weeks=8, z=1.28)
    assert len(out) == 14 and out[0].day == LAST + timedelta(days=1)
    assert all(d.expected == 4.0 for d in out)
    assert all(d.low < d.expected < d.high for d in out)


def test_weekday_pattern_is_learned():
    # every Monday is 10, other days 2: Mondays in the forecast should be well above the rest
    hist = [10.0 if (LAST - timedelta(days=59 - i)).weekday() == 0 else 2.0 for i in range(60)]
    f = weekday_factors(hist, LAST, 8)
    assert f[0] > 3 * f[1]
    out = forecast(hist, LAST, horizon=14, level_days=28, season_weeks=8, z=1.28)
    mondays = [d.expected for d in out if d.day.weekday() == 0]
    others = [d.expected for d in out if d.day.weekday() != 0]
    assert min(mondays) > 2 * max(others)


def test_band_never_below_zero_and_zero_history_is_zero():
    out = forecast([0.0] * 30, LAST, horizon=14, level_days=28, season_weeks=8, z=1.28)
    assert all(d.expected == d.low == d.high == 0 for d in out)
    out = forecast([1.0, 0.0, 0.0, 1.0] * 15, LAST, horizon=14, level_days=28, season_weeks=8, z=3.0)
    assert all(d.low >= 0 for d in out)
    assert forecast([], LAST, horizon=3, level_days=28, season_weeks=8, z=1.28)[0].expected == 0


def test_synthetic_history_is_deterministic_and_covers_every_group():
    a = sample.make_history(LAST + timedelta(days=1))
    b = sample.make_history(LAST + timedelta(days=1))
    assert [(r.date, r.area, r.blood_group, r.units) for r in a] == [(r.date, r.area, r.blood_group, r.units) for r in b]
    assert {r.blood_group for r in a} == set(get_rules().analytics.sample.groups)
    assert max(r.date for r in a) == LAST


def test_zones_fold_sectors_and_rawalpindi():
    assert shortage.zone_of("F-10", "Islamabad") == "F sectors"
    assert shortage.zone_of("G-9/3", "Islamabad") == "G sectors"
    assert shortage.zone_of("Bahria Town", "Islamabad") == "Islamabad, other"
    assert shortage.zone_of("Saddar", "Rawalpindi") == "Rawalpindi"


def test_target_and_scarcity():
    assert shortage.target_for(0, 2, 3) == 2 and shortage.target_for(4, 2, 3) == 12
    c = shortage.Cell("G sectors", "Islamabad", "O-", 1, 0, 4)
    assert c.scarcity == 0.75 and c.shortfall == 3
    assert shortage.Cell("a", "b", "O-", 5, 0, 4).scarcity == 0 and shortage.Cell("a", "b", "O-", 0, 0, 4).scarcity == 1
    assert [shortage.scarcity_level(x) for x in (0, 0.1, 0.5, 0.75, 1)] == [0, 1, 2, 3, 4]


def test_recommendations_come_from_the_grid():
    cells = [
        shortage.Cell("Rawalpindi", "Rawalpindi", "O-", 0, 6, 18),
        shortage.Cell("G sectors", "Islamabad", "O-", 1, 0, 2),
        shortage.Cell("F sectors", "Islamabad", "B+", 9, 0, 2),
    ]
    assert shortage.recommendations(cells, 3) == [
        "O- donors are scarce in Rawalpindi: invite 18 more.",
        "O- donors are scarce in Islamabad: invite 1 more.",
    ]
    assert shortage.recommendations(cells, 1) == ["O- donors are scarce in Rawalpindi: invite 18 more."]


@pytest.fixture
async def c(tmp_path):
    clock.set_now(NOW)
    db.init_engine(f"sqlite+aiosqlite:///{tmp_path / 'an.db'}")
    await db.create_all()
    async with db.session_factory()() as s:
        await seed(s)
        await reference.sync_hospitals(s)
        await auth.ensure_admin(s)
        await s.commit()
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    await db.get_engine().dispose()
    clock.set_now(None)


async def login(c):
    s = __import__("app.config", fromlist=["get_settings"]).get_settings()
    r = await c.post(f"{API}/admin/login", json={"email": s.admin_email, "password": s.admin_password})
    assert r.status_code == 200


async def test_analytics_needs_the_coordinator(c):
    assert (await c.get(f"{API}/admin/analytics/overview")).status_code == 401
    assert (await c.get(f"{API}/admin/analytics/forecast")).status_code == 401


async def test_overview_numbers_add_up_and_are_labelled_sample(c):
    await login(c)
    o = (await c.get(f"{API}/admin/analytics/overview")).json()
    assert o["sample"] is True  # the seeded donors are synthetic
    h = o["headline"]
    assert h["donors"] == sum(g["total"] for g in o["donors_by_group"]) == sum(a["total"] for a in o["donors_by_area"])
    assert h["donors_available"] == sum(g["available"] for g in o["donors_by_group"]) <= h["donors"]
    assert [g["group"] for g in o["supply_demand"]] == [g["group"] for g in o["donors_by_group"]] and len(o["supply_demand"]) == 8
    cells = o["grid"]["cells"]
    assert len(cells) == len(o["grid"]["areas"]) * 8
    assert sum(x["donors"] for x in cells) == h["donors_available"]
    assert all(0 <= x["scarcity"] <= 1 and x["target"] >= get_rules().analytics.min_bench for x in cells)
    assert o["recommendations"] and all("invite" in r for r in o["recommendations"])
    # the 4 seeded sample requests (2 + 1 + 3 + 1 bags) are inside the window and count as demand
    assert sum(x["units_requested"] for x in o["supply_demand"]) == 7


async def test_overview_carries_no_phone_numbers(c):
    await login(c)
    text = (await c.get(f"{API}/admin/analytics/overview")).text
    assert "+92" not in text and "0300" not in text


async def test_forecast_endpoint(c):
    await login(c)
    r = (await c.get(f"{API}/admin/analytics/forecast", params={"group": "O+"})).json()
    assert r["sample"] is True and "Sample data" in r["label"]
    assert len(r["forecast"]) == 14 and len(r["history"]) == get_rules().analytics.forecast.level_days
    assert all(d["low"] <= d["expected"] <= d["high"] for d in r["forecast"])
    assert len(r["per_group"]) == 8 and "PIMS" in r["hospitals"]
    allg = (await c.get(f"{API}/admin/analytics/forecast")).json()
    assert allg["expected_total"] > r["expected_total"]  # all groups together exceed one group
    pims = (await c.get(f"{API}/admin/analytics/forecast", params={"area": "PIMS"})).json()
    assert 0 < pims["expected_total"] < allg["expected_total"]
    assert (await c.get(f"{API}/admin/analytics/forecast", params={"group": "Z+"})).status_code == 422
