"""Blood group compatibility (BR-01). Deterministic code; the LLM never decides this.

Donor-to-recipient table for whole blood / red cells, best match first (exact group, then
conserve scarce groups). Platelets in the MVP: exact ABO group only, the hospital confirms
suitability (BR-01, FR-306). The final decision is always the blood bank's.
"""

from __future__ import annotations

from typing import Literal

BloodGroup = Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
Component = Literal["whole_blood", "platelets"]
MatchKind = Literal["exact", "same_abo", "other", "any"]

GROUPS: tuple[str, ...] = ("O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+")
# A request may say "Any": every known donor group is acceptable and the blood bank decides.
# A donor may say "Unknown": we never guess it, so that donor is not asked until the group is set.
ANY = "Any"
UNKNOWN = "Unknown"

# patient group -> compatible donor groups, best first (FRD BR-01)
_WHOLE_BLOOD: dict[str, tuple[str, ...]] = {
    "O-": ("O-",),
    "O+": ("O+", "O-"),
    "A-": ("A-", "O-"),
    "A+": ("A+", "A-", "O+", "O-"),
    "B-": ("B-", "O-"),
    "B+": ("B+", "B-", "O+", "O-"),
    "AB-": ("AB-", "A-", "B-", "O-"),
    "AB+": ("AB+", "AB-", "A+", "A-", "B+", "B-", "O+", "O-"),
}


def abo(group: str) -> str:
    return group[:-1]


def rh(group: str) -> str:
    return group[-1]


def is_valid_group(group: str) -> bool:
    return group in GROUPS


def compatible_donors(patient_group: str, component: str = "whole_blood") -> tuple[str, ...]:
    """Donor groups allowed for this patient, best first. Raises ValueError on an unknown group."""
    if patient_group == ANY:
        return GROUPS
    if patient_group not in _WHOLE_BLOOD:
        raise ValueError(f"unknown blood group: {patient_group!r}")
    if component == "platelets":
        same_abo = (patient_group, f"{abo(patient_group)}{'-' if rh(patient_group) == '+' else '+'}")
        return same_abo
    return _WHOLE_BLOOD[patient_group]


def is_compatible(patient_group: str, donor_group: str, component: str = "whole_blood") -> bool:
    return donor_group in compatible_donors(patient_group, component)


def match_kind(patient_group: str, donor_group: str) -> MatchKind:
    """How close the donor's group is to the patient's, used by the score (S_exact) and the reason text."""
    if patient_group == ANY:
        return "any"
    if donor_group == patient_group:
        return "exact"
    if abo(donor_group) == abo(patient_group):
        return "same_abo"
    return "other"
