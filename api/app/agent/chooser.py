"""Chooser: the LLM picks one of the planner-approved actions (TRD section 9). Never invents one.

On timeout, an error or an id outside the allowed list, the planner's default is used and the choice is flagged
`fallback`, so the timeline can say so.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass

from pydantic import BaseModel

from app.agent.planner import Allowed, Snapshot
from app.ai.llm import LLM


class Choice(BaseModel):
    action_id: str
    rationale: str


@dataclass(frozen=True)
class Chosen:
    action: Allowed
    rationale: str
    fallback: bool


_SYSTEM = """You help coordinate blood donation requests in Islamabad and Rawalpindi.
A wave of donors has been asked and the request is still short. Pick exactly one action from the allowed list.
Return action_id (copied exactly from the list) and a rationale of one plain sentence for a coordinator to read.
You only choose among the allowed actions. Eligibility and who may be contacted are already decided by code."""


async def choose(
    allowed: list[Allowed], default: Allowed, snap: Snapshot, llm: LLM | None, timeout_s: float, request_id: str | None = None,
) -> Chosen:
    if llm is None or not llm.available or len(allowed) == 1:
        return Chosen(default, default.rationale, fallback=True)
    user = json.dumps({"snapshot": snap.as_prompt(),
                       "allowed": [{"action_id": a.id.value, "params": a.params, "when": a.rationale} for a in allowed],
                       "default": default.id.value}, default=str)
    try:
        out = await asyncio.wait_for(
            llm.complete_json(purpose="agent_choice", system=_SYSTEM, user=user, schema=Choice, tier="fast",
                              timeout_s=timeout_s, request_id=request_id),
            timeout=timeout_s)
    except Exception:  # noqa: BLE001 - the loop must never stall on the model
        out = None
    if out is None:
        return Chosen(default, default.rationale, fallback=True)
    picked = next((a for a in allowed if a.id.value == out.action_id.strip()), None)
    if picked is None:
        return Chosen(default, default.rationale, fallback=True)
    return Chosen(picked, (out.rationale or picked.rationale).strip()[:240], fallback=False)
