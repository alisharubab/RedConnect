import pytest

from app.matching.compat import GROUPS, compatible_donors, is_compatible, match_kind

# The FRD BR-01 table, written out independently of the implementation.
EXPECTED = {
    "O-": ["O-"],
    "O+": ["O+", "O-"],
    "A-": ["A-", "O-"],
    "A+": ["A+", "A-", "O+", "O-"],
    "B-": ["B-", "O-"],
    "B+": ["B+", "B-", "O+", "O-"],
    "AB-": ["AB-", "A-", "B-", "O-"],
    "AB+": ["AB+", "AB-", "A+", "A-", "B+", "B-", "O+", "O-"],
}


@pytest.mark.parametrize("patient", GROUPS)
def test_whole_blood_table_matches_brd01(patient):
    assert list(compatible_donors(patient)) == EXPECTED[patient]


def test_all_eight_groups_covered():
    assert set(EXPECTED) == set(GROUPS) and len(GROUPS) == 8


def test_exact_group_is_always_first_so_scarce_groups_are_conserved():
    for patient in GROUPS:
        assert compatible_donors(patient)[0] == patient


def test_negative_patient_never_gets_positive_donor_for_whole_blood():
    for patient in ("O-", "A-", "B-", "AB-"):
        assert all(d.endswith("-") for d in compatible_donors(patient))


def test_platelets_exact_abo_only():
    assert compatible_donors("A+", "platelets") == ("A+", "A-")
    assert compatible_donors("O-", "platelets") == ("O-", "O+")
    assert not is_compatible("A+", "O+", "platelets")
    assert not is_compatible("AB+", "A+", "platelets")


def test_unknown_group_raises():
    with pytest.raises(ValueError):
        compatible_donors("C+")


def test_match_kind():
    assert match_kind("O+", "O+") == "exact"
    assert match_kind("O+", "O-") == "same_abo"
    assert match_kind("A+", "O-") == "other"
