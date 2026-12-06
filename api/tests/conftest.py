from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from app.config import Rules, get_rules
from app.matching.score import DonorFacts

PIMS = (33.702206, 73.052638)  # PIMS, from data/hospitals.json
TODAY = date(2026, 12, 6)
NOW = datetime(2026, 12, 6, 9, 0, tzinfo=UTC)


@pytest.fixture(scope="session")
def rules() -> Rules:
    return get_rules()


def make_donor(id: str = "d1", **kw) -> DonorFacts:
    base = dict(
        id=id, blood_group="O+", lat=PIMS[0], lng=PIMS[1], dob=date(1995, 5, 5), sex="male",
        weight_band="50_plus", status="available",
    )
    base.update(kw)
    return DonorFacts(**base)
