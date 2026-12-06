"""Planner: builds the list of actions the agent is *allowed* to take, with a deterministic default (TRD section 9).

The LLM may pick among these ids. It can never invent one, and every precondition is checked here, in code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from app.config import Rules


class ActionId(StrEnum):
    SEND_WAVE = "SEND_WAVE"
    WIDEN_RADIUS = "WIDEN_RADIUS"
    ALERT_COORDINATOR = "ALERT_COORDINATOR"
    PUBLISH_CARD = "PUBLISH_CARD"
    WAIT = "WAIT"


@dataclass(frozen=True)
class Snapshot:
    urgency: str
    minutes_left: float | None
    needed: int
    committed: int  # accepted plus donated
    in_flight: int  # offers sent and not yet answered
    wave: int  # 1-based step in rules.waves[urgency]
    wave_count: int
    wave_n: int
    wait_min: float
    elapsed_min: float  # since the current wave started
    replies: int
    eligible_here: int  # eligible donors not yet asked within the current radius
    eligible_next: int  # eligible donors not yet asked within the next radius (0 when none)
    radius_km: float
    next_radius_km: float | None
    alerted: bool
    card_published: bool

    def as_prompt(self) -> dict[str, object]:
        return {k: v for k, v in self.__dict__.items()}


@dataclass(frozen=True)
class Allowed:
    id: ActionId
    rationale: str  # the deterministic reason, used when the model is unavailable or answers badly
    params: dict[str, object] = field(default_factory=dict)


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def allowed_actions(s: Snapshot, rules: Rules) -> list[Allowed]:
    out: list[Allowed] = []
    short = f"{s.committed} of {_plural(s.needed, 'bag')} covered"
    if s.eligible_here > 0:
        out.append(Allowed(ActionId.SEND_WAVE, f"{short}. {_plural(s.eligible_here, 'eligible donor')} remain within {s.radius_km:g} km, so the next batch is asked.",
                           {"radius_km": s.radius_km, "n": s.wave_n}))
    if s.wave < s.wave_count and s.next_radius_km is not None:
        out.append(Allowed(ActionId.WIDEN_RADIUS,
                           f"{short} after {s.elapsed_min:.0f} minutes. {_plural(s.eligible_next, 'eligible donor')} remain within {s.next_radius_km:g} km, so the search is widened from {s.radius_km:g} km.",
                           {"radius_km": s.next_radius_km}))
    if s.urgency in ("critical", "urgent") and not s.card_published:
        out.append(Allowed(ActionId.PUBLISH_CARD, "Time is short, so a shareable request card is made for the requester to pass on.", {}))
    out.append(Allowed(ActionId.ALERT_COORDINATOR, f"{short}. A coordinator is told so a person can help.", {}))
    if s.in_flight > 0:
        out.append(Allowed(ActionId.WAIT, f"{_plural(s.in_flight, 'offer')} still open and within expiry, so we wait one more interval.", {}))
    return out


def default_action(allowed: list[Allowed], s: Snapshot) -> Allowed:
    """Deterministic default (also used on model timeout): widen if possible, else keep asking, else alert."""
    by_id = {a.id: a for a in allowed}
    for pick in (ActionId.WIDEN_RADIUS, ActionId.SEND_WAVE):
        if pick in by_id:
            return by_id[pick]
    if s.in_flight > 0 and ActionId.WAIT in by_id and (s.wave_n == 0):
        return by_id[ActionId.WAIT]
    return by_id[ActionId.ALERT_COORDINATOR]


def judgment_due(s: Snapshot) -> bool:
    """A wave is complete and the request is still short: the wait has passed, or nobody is left to answer."""
    return s.committed < s.needed and s.wave >= 1 and (s.elapsed_min >= s.wait_min or s.in_flight == 0)
