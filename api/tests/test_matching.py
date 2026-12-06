from dataclasses import replace
from datetime import timedelta

from app.matching.engine import MatchContext, daily_limit, rank_candidates
from app.matching.explain import reason
from app.matching.score import score_donor
from tests.conftest import NOW, PIMS, TODAY, make_donor


def ctx(**kw) -> MatchContext:
    base = dict(
        patient_group="O+", component="whole_blood", target_lat=PIMS[0], target_lng=PIMS[1],
        radius_km=8, urgency="urgent", today=TODAY, now=NOW,
    )
    base.update(kw)
    return MatchContext(**base)


def near(km_north: float) -> dict:
    return dict(lat=PIMS[0] + km_north / 111.0, lng=PIMS[1])


def test_score_is_zero_to_one_hundred_and_bounded(rules):
    bd = score_donor(make_donor(), patient_group="O+", target_lat=PIMS[0], target_lng=PIMS[1],
                     radius_km=8, urgency="urgent", today=TODAY, rules=rules)
    assert 0 < bd.total <= 100
    assert set(bd.components) == {"dist", "rel", "exact", "rest", "speed"}
    assert all(0 <= v <= 1 for v in bd.components.values())


def test_closer_donor_ranks_higher_all_else_equal(rules):
    donors = [make_donor("far", **near(6)), make_donor("close", **near(1)), make_donor("mid", **near(3))]
    out = rank_candidates(donors, ctx(), rules)
    assert [r.donor.id for r in out] == ["close", "mid", "far"]


def test_ranking_is_deterministic_and_order_independent(rules):
    donors = [make_donor(f"d{i}", **near(i % 5 + 0.5)) for i in range(12)]
    a = [r.donor.id for r in rank_candidates(donors, ctx(), rules)]
    b = [r.donor.id for r in rank_candidates(list(reversed(donors)), ctx(), rules)]
    assert a == b


def test_fr304_exact_group_preferred_over_universal_donor(rules):
    """For an O+ patient, an O+ donor outranks an O- donor at the same distance with the same history."""
    donors = [make_donor("neg", blood_group="O-"), make_donor("pos", blood_group="O+")]
    out = rank_candidates(donors, ctx(), rules)
    assert [r.donor.id for r in out] == ["pos", "neg"]


def test_reliable_donor_beats_unreliable_at_same_distance(rules):
    good = make_donor("good", offers_received=5, offers_replied=5, offers_accepted=4, showed_up=4, avg_reply_seconds=60)
    bad = make_donor("bad", offers_received=5, offers_replied=1, offers_accepted=2, showed_up=0, avg_reply_seconds=1800)
    out = rank_candidates([bad, good], ctx(), rules)
    assert out[0].donor.id == "good"


def test_critical_weights_favour_distance_more(rules):
    near_unreliable = make_donor("n", **near(0.5), offers_received=4, offers_replied=0, offers_accepted=0, avg_reply_seconds=3000)
    far_reliable = make_donor("f", **near(4), offers_received=4, offers_replied=4, offers_accepted=4, showed_up=4, avg_reply_seconds=60)
    crit = rank_candidates([near_unreliable, far_reliable], ctx(urgency="critical", radius_km=5), rules)
    assert crit[0].donor.id == "n"


# ---- hard filters (FR-301) ----


def test_incompatible_group_filtered(rules):
    out = rank_candidates([make_donor(blood_group="A+"), make_donor("ok", blood_group="O-")], ctx(), rules)
    assert [r.donor.id for r in out] == ["ok"]


def test_outside_radius_filtered(rules):
    out = rank_candidates([make_donor("far", **near(9)), make_donor("in", **near(7))], ctx(radius_km=8), rules)
    assert [r.donor.id for r in out] == ["in"]


def test_ineligible_in_cooldown_never_matched(rules):
    """FRD scenario 7: a donor inside the cooldown is never contacted for any request."""
    recent = make_donor("recent", last_donation_date=TODAY - timedelta(days=30))
    for urgency in ("critical", "urgent", "planned"):
        assert rank_candidates([recent], ctx(urgency=urgency), rules) == []


def test_donor_eligible_by_needed_by_date_is_allowed_for_planned(rules):
    soon = make_donor("soon", last_donation_date=TODAY - timedelta(days=85))
    assert rank_candidates([soon], ctx(), rules) == []  # not eligible today
    later = ctx(urgency="planned", today=TODAY + timedelta(days=6))  # needed-by date is when eligibility counts
    assert [r.donor.id for r in rank_candidates([soon], later, rules)] == ["soon"]


def test_excluded_and_already_offered_filtered(rules):
    donors = [make_donor("a"), make_donor("b")]
    out = rank_candidates(donors, ctx(excluded_ids=frozenset({"a"})), rules)
    assert [r.donor.id for r in out] == ["b"]


def test_unavailable_and_snoozed_filtered(rules):
    donors = [make_donor("u", status="unavailable"),
              make_donor("s", status="snoozed", snooze_until=NOW + timedelta(days=7)),
              make_donor("ok")]
    assert [r.donor.id for r in rank_candidates(donors, ctx(), rules)] == ["ok"]


def test_daily_contact_limit_br09(rules):
    assert daily_limit("urgent", rules) == 2
    assert daily_limit("critical", rules) == 3
    donors = [make_donor("capped"), make_donor("free")]
    c = ctx(offers_today={"capped": 2, "free": 1})
    assert [r.donor.id for r in rank_candidates(donors, c, rules)] == ["free"]
    c = ctx(urgency="critical", offers_today={"capped": 2})
    assert {r.donor.id for r in rank_candidates(donors, c, rules)} == {"capped", "free"}


def test_limit_param(rules):
    donors = [make_donor(f"d{i}", **near(i * 0.5)) for i in range(8)]
    assert len(rank_candidates(donors, ctx(), rules, limit=5)) == 5


def test_every_one_of_eight_recipient_groups_gets_only_compatible_donors(rules):
    from app.matching.compat import GROUPS, compatible_donors

    donors = [make_donor(f"g{g}", blood_group=g) for g in GROUPS]
    for patient in GROUPS:
        got = {r.donor.blood_group for r in rank_candidates(donors, ctx(patient_group=patient), rules)}
        assert got == set(compatible_donors(patient))


# ---- explanations (FR-303) ----


def test_reason_is_built_from_score_components(rules):
    d = make_donor("r", **near(2.1), offers_received=5, offers_replied=4, last_donation_date=TODAY - timedelta(days=150))
    out = rank_candidates([d], ctx(), rules)[0]
    assert "2.1 km away" in out.reason
    assert out.reason.count(",") <= 2  # at most three phrases
    assert out.reason == out.reason.strip()


def test_reason_roman_urdu_and_new_donor(rules):
    d = make_donor("n")
    bd = score_donor(d, patient_group="O+", target_lat=PIMS[0], target_lng=PIMS[1], radius_km=8,
                     urgency="urgent", today=TODAY, rules=rules)
    assert "km door" in reason(d, bd, TODAY, "roman_ur") or "same group" in reason(d, bd, TODAY, "roman_ur")
    assert "no history" in reason(replace(d), replace(bd, weighted={"dist": 0, "rel": 99, "exact": 0, "rest": 0, "speed": 0}), TODAY)
