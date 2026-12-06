"""Request risk score (FR-602, BR-10). Additive weights from rules.yaml, capped at 1.0. Code decides, never the LLM.

Above `review_threshold` a request waits in the review queue before any donor is asked; above `flag_threshold`
it is flagged for the coordinator but proceeds.
"""

from __future__ import annotations

from typing import Literal

from app.config import Rules

Band = Literal["review", "flag", "ok"]

FLAG_LABELS = {
    "payment_mention": "The message mentions money for blood",
    "unknown_hospital": "Hospital not in our list",
    "unrealistic_units": "More bags than usual",
    "possible_duplicate": "Looks like another open request",
    "new_requester": "First request from this number",
    "frequent_requester": "Many requests from this number today",
}


def score(signals: list[str], rules: Rules) -> float:
    return round(min(1.0, sum(rules.risk.weights.get(s, 0.0) for s in set(signals))), 2)


def band(value: float, rules: Rules) -> Band:
    if value >= rules.risk.review_threshold:
        return "review"
    if value >= rules.risk.flag_threshold:
        return "flag"
    return "ok"


def explain(signals: list[str]) -> str:
    return "; ".join(FLAG_LABELS.get(s, s) for s in signals if s != "new_requester") or "no specific flag"
