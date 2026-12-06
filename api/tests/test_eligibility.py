from datetime import UTC, date, datetime, timedelta

from app.matching import eligibility as el
from tests.conftest import NOW, TODAY, make_donor


def test_age_boundaries(rules):
    # born so that on TODAY the donor is exactly 17, 18, 60, 61
    def dob(years):
        return date(TODAY.year - years, TODAY.month, TODAY.day)

    assert el.check(make_donor(dob=dob(17)), TODAY, rules).reason == "too_young"
    assert el.check(make_donor(dob=dob(18)), TODAY, rules).ok
    assert el.check(make_donor(dob=dob(60)), TODAY, rules).ok
    assert el.check(make_donor(dob=dob(61)), TODAY, rules).reason == "too_old"


def test_one_day_before_18th_birthday_is_still_too_young(rules):
    dob = date(TODAY.year - 18, TODAY.month, TODAY.day) + timedelta(days=1)
    r = el.check(make_donor(dob=dob), TODAY, rules)
    assert r.reason == "too_young"
    assert r.eligible_on == date(dob.year + 18, dob.month, dob.day)


def test_weight_band(rules):
    assert el.check(make_donor(weight_band="under_50"), TODAY, rules).reason == "underweight"
    assert el.check(make_donor(weight_band="50_plus"), TODAY, rules).ok


def test_interval_by_sex(rules):
    assert el.interval_days("male", rules) == 90
    assert el.interval_days("female", rules) == 120
    assert el.interval_days(None, rules) == 120


def test_interval_boundary_days_male(rules):
    last = TODAY - timedelta(days=90)
    assert el.check(make_donor(sex="male", last_donation_date=last), TODAY, rules).ok  # day 90: eligible
    last = TODAY - timedelta(days=89)
    r = el.check(make_donor(sex="male", last_donation_date=last), TODAY, rules)
    assert r.reason == "cooldown" and r.eligible_on == TODAY + timedelta(days=1)


def test_interval_boundary_days_female(rules):
    assert el.check(make_donor(sex="female", last_donation_date=TODAY - timedelta(days=120)), TODAY, rules).ok
    r = el.check(make_donor(sex="female", last_donation_date=TODAY - timedelta(days=119)), TODAY, rules)
    assert r.reason == "cooldown"


def test_never_donated_has_no_cooldown(rules):
    assert el.next_eligible_date(None, "male", rules) is None
    assert el.check(make_donor(last_donation_date=None), TODAY, rules).ok


def test_stored_next_eligible_date_is_respected(rules):
    d = make_donor(next_eligible_date=TODAY + timedelta(days=3))
    assert el.check(d, TODAY, rules).reason == "cooldown"
    assert el.check(d, TODAY + timedelta(days=3), rules).ok  # eligible by a later needed-by date


def test_unavailable_and_snooze(rules):
    assert el.check(make_donor(status="unavailable"), TODAY, rules).reason == "unavailable"
    snoozed = make_donor(status="snoozed", snooze_until=NOW + timedelta(days=7))
    assert el.check(snoozed, TODAY, rules, now=NOW).reason == "snoozed"
    ended = make_donor(status="snoozed", snooze_until=NOW - timedelta(minutes=1))
    assert el.check(ended, TODAY, rules, now=NOW).ok  # snooze ends automatically (FR-103)


def test_coordinator_deferral(rules):
    d = make_donor(deferred_until=TODAY + timedelta(days=10))
    r = el.check(d, TODAY, rules)
    assert r.reason == "deferred" and r.eligible_on == TODAY + timedelta(days=10)
    assert el.check(d, TODAY + timedelta(days=10), rules).ok


def test_registration_check_blocks_with_reason(rules):
    assert el.check_registration(date(2012, 1, 1), "50_plus", TODAY, rules).reason == "too_young"
    assert el.check_registration(date(1950, 1, 1), "50_plus", TODAY, rules).reason == "too_old"
    assert el.check_registration(date(1990, 1, 1), "under_50", TODAY, rules).reason == "underweight"
    assert el.check_registration(date(1990, 1, 1), "50_plus", TODAY, rules).ok


def test_messages_are_plain_and_never_diagnose(rules):
    msg = el.message(el.EligibilityResult(False, "cooldown", date(2027, 1, 14)), rules)
    assert msg == "You can donate again from 14 Jan."
    assert "blood bank" in el.message(el.EligibilityResult(True), rules)
    assert "turn 18" in el.message(el.EligibilityResult(False, "too_young", date(2030, 1, 1)), rules)


def test_naive_timezone_snooze_does_not_crash(rules):
    d = make_donor(status="snoozed", snooze_until=datetime(2026, 12, 20, tzinfo=UTC))
    assert el.check(d, TODAY, rules).reason == "snoozed"
