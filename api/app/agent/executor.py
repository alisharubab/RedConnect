"""Agent executor: the per-request tick (TRD section 9).

Mandatory actions run in code every tick: expire offers, reconcile coverage, replace dropouts, enforce limits.
Judgment actions (widen, wave, alert, card, wait) run when a wave is complete and the request is still short;
the chooser may pick among planner-approved options, and the default is used when it cannot.

A tick is idempotent: running it twice back to back sends nothing new the second time.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, time

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import clock, models
from app.agent import planner
from app.agent.chooser import choose
from app.agent.planner import ActionId, Snapshot
from app.ai.llm import LLM, get_llm
from app.config import Rules, get_rules
from app.services import matching, notify, offers
from app.services import requests as req_svc

log = logging.getLogger("redconnect.agent")
LIVE = ("open", "covered")


@dataclass
class TickResult:
    request_id: str
    sent: int = 0
    actions: list[str] = field(default_factory=list)


def _parse_hhmm(value: str) -> time:
    h, m = value.split(":")
    return time(int(h), int(m))


def in_quiet_hours(now: datetime, rules: Rules) -> bool:
    """BR-09: no offers overnight except Critical ones. The window may wrap past midnight."""
    q = rules.offers.quiet_hours
    start, end, t = _parse_hhmm(q.start), _parse_hhmm(q.end), now.timetz().replace(tzinfo=None)
    return (start <= t or t < end) if start > end else (start <= t < end)


def may_send(request: models.Request, now: datetime, rules: Rules) -> bool:
    q = rules.offers.quiet_hours
    return not (in_quiet_hours(now, rules) and (request.urgency != "critical" or not q.only_critical))


def buffer_for(urgency: str, rules: Rules) -> int:
    return min(getattr(rules.buffer, urgency), rules.buffer.max_total)


async def _count(session: AsyncSession, request_id: str, *statuses: str) -> int:
    return int(await session.scalar(select(func.count()).select_from(models.Offer).where(
        models.Offer.request_id == request_id, models.Offer.status.in_(statuses))) or 0)


async def committed_count(session: AsyncSession, request: models.Request) -> int:
    """Bags promised: confirmed donations plus donors who said yes and have not yet been confirmed."""
    return request.units_covered + await _count(session, request.id, "accepted")


async def _contacted_total(session: AsyncSession, request_id: str) -> int:
    return await _count(session, request_id, "sent", "accepted", "declined", "expired", "donated", "no_show")


async def send_batch(
    session: AsyncSession, request: models.Request, n: int, radius_km: float, wave: int, rules: Rules,
) -> int:
    """Ask up to `n` of the best eligible donors inside the radius. All FR-408 limits are enforced here."""
    now = clock.now()
    if not may_send(request, now, rules):
        return 0
    room = rules.offers.max_donors_per_request - await _contacted_total(session, request.id)
    n = min(n, room, rules.agent.max_sends_per_tick)
    if n <= 0:
        return 0
    ranked = await matching.rank_for_request(session, request, rules=rules, radius_km=radius_km)
    sent = attempts = 0
    for r, donor in ranked:
        if sent >= n or attempts >= n * 3:
            break
        attempts += 1
        if await offers.send_offer(session, request, donor, r, wave, rules):
            sent += 1
    return sent


def _wave_step(request: models.Request, rules: Rules) -> tuple[int, int, float, int]:
    """(wave index 1-based, n, radius, wait minutes) for the request's current wave."""
    steps = rules.waves[request.urgency]
    i = min(max(request.wave, 1), len(steps))
    s = steps[i - 1]
    return i, s.n, s.radius_km, s.wait_min


async def _snapshot(session: AsyncSession, request: models.Request, rules: Rules, in_flight: int, committed: int) -> Snapshot:
    now = clock.now()
    steps = rules.waves[request.urgency]
    i, n, radius, wait = _wave_step(request, rules)
    nxt = steps[i].radius_km if i < len(steps) else None
    here = await matching.rank_for_request(session, request, rules=rules, radius_km=radius)
    there = await matching.rank_for_request(session, request, rules=rules, radius_km=nxt) if nxt else []
    replies = await _count(session, request.id, "accepted", "declined", "donated", "no_show")
    card = bool(await session.scalar(select(func.count()).select_from(models.RequestEvent).where(
        models.RequestEvent.request_id == request.id, models.RequestEvent.type == "card_published")))
    started = request.wave_started_at or now
    return Snapshot(
        urgency=request.urgency,
        minutes_left=round((request.needed_by - now).total_seconds() / 60) if request.needed_by else None,
        needed=request.units_needed, committed=committed, in_flight=in_flight, wave=i, wave_count=len(steps), wave_n=n,
        wait_min=offers.effective_minutes(wait, rules), elapsed_min=(now - started).total_seconds() / 60, replies=replies,
        eligible_here=len(here), eligible_next=len(there), radius_km=radius, next_radius_km=nxt,
        alerted=request.alerted_at is not None, card_published=card,
    )


async def _tell_requester_wave(session: AsyncSession, request: models.Request, n: int, radius: float) -> None:
    await notify.to_requester(session, request, "wave", n=n, km=f"{radius:g}")


async def start_wave(session: AsyncSession, request: models.Request, wave: int, rules: Rules, why: str, actor: str = "agent") -> int:
    steps = rules.waves[request.urgency]
    step = steps[min(wave, len(steps)) - 1]
    request.wave, request.radius_km, request.wave_started_at = wave, step.radius_km, clock.now()
    sent = await send_batch(session, request, step.n, step.radius_km, wave, rules)
    quiet = sent == 0 and not may_send(request, clock.now(), rules)
    text = (f"Wave {wave}: asked {sent} donor{'s' if sent != 1 else ''} within {step.radius_km:g} km."
            if not quiet else f"Wave {wave} is waiting: it is quiet hours, so only Critical requests are sent overnight.")
    req_svc.add_event(session, request.id, actor, "wave_started", text, rationale=why,
                      data={"wave": wave, "radius_km": step.radius_km, "sent": sent})
    if sent:
        await _tell_requester_wave(session, request, sent, step.radius_km)
    return sent


async def _alert(session: AsyncSession, request: models.Request, why: str, actor: str = "agent") -> None:
    if request.alerted_at is not None:
        return
    request.alerted_at = clock.now()
    req_svc.add_event(session, request.id, actor, "coordinator_alert",
                      "A coordinator was alerted: this request needs a person's help.", rationale=why)


async def _reconcile(session: AsyncSession, request: models.Request, committed: int) -> bool:
    """Coverage rules (FR-410). Returns True when the request no longer needs donors."""
    if committed >= request.units_needed:
        if request.status == "open":
            request.status = "covered"
            await offers.cancel_pending(session, request)
            req_svc.add_event(session, request.id, "agent", "bags_covered",
                              f"All {request.units_needed} bags are covered. Other donors were thanked and released.")
            await notify.to_requester(session, request, "covered", n=request.units_needed)
        if request.units_covered >= request.units_needed:
            request.status, request.closed_at = "fulfilled", clock.now()
            req_svc.add_event(session, request.id, "agent", "request_closed", "All donations are confirmed. Request closed.")
            await notify.to_requester(session, request, "fulfilled")
        return True
    if request.status == "covered":  # a donor dropped out after the request was covered
        request.status = "open"
        req_svc.add_event(session, request.id, "agent", "request_reopened", "A donor dropped out, so the request is open again.")
    return False


async def tick_request(
    session: AsyncSession, request: models.Request, rules: Rules | None = None, llm: LLM | None = None,
) -> TickResult:
    rules = rules or get_rules()
    result = TickResult(request.id)
    if request.status not in LIVE:
        return result
    now = clock.now()
    # 1. expire stale offers
    await offers.expire_due(session, request)
    await session.flush()
    committed = await committed_count(session, request)
    if await _reconcile(session, request, committed):
        return result
    if request.lat is None or request.lng is None:
        return result

    in_flight = await _count(session, request.id, "sent")
    # 2. first wave
    if request.wave == 0:
        result.sent += await start_wave(session, request, 1, rules, "First wave: the nearest eligible donors are asked first.")
        result.actions.append("first_wave")
        return result

    # 3. replacement of dropouts: keep enough open asks to cover what is still missing, plus the buffer
    target = request.units_needed - committed + buffer_for(request.urgency, rules)
    if in_flight < target:
        _, _, radius, _ = _wave_step(request, rules)
        sent = await send_batch(session, request, target - in_flight, radius, request.wave, rules)
        if sent:
            req_svc.add_event(session, request.id, "agent", "replacement",
                              f"Asked {sent} more donor{'s' if sent != 1 else ''} to replace those who could not come.",
                              rationale=f"{committed} of {request.units_needed} bags promised and only {in_flight} open "
                                        f"offer{'s' if in_flight != 1 else ''}, so the next best eligible donors were asked.")
            result.sent += sent
            result.actions.append("replacement")
            in_flight += sent

    # 4. mandatory alert at the configured wave
    if request.wave >= rules.agent.alert_at_wave and request.alerted_at is None:
        await _alert(session, request, f"The search reached wave {request.wave} and the request is still short.")
        result.actions.append("alert")

    # 5. judgment, only once the wave has had its time (or nobody is left to answer)
    snap = await _snapshot(session, request, rules, in_flight, committed)
    if not planner.judgment_due(snap):
        return result
    allowed = planner.allowed_actions(snap, rules)
    default = planner.default_action(allowed, snap)
    chosen = await choose(allowed, default, snap, llm if llm is not None else get_llm(), rules.agent.judgment_timeout_s, request.id)
    act, why = chosen.action, chosen.rationale + (" (rules default)" if chosen.fallback else "")
    result.actions.append(act.id.value)

    if act.id is ActionId.WIDEN_RADIUS:
        result.sent += await start_wave(session, request, snap.wave + 1, rules, why)
        await notify.to_requester(session, request, "still_looking")
    elif act.id is ActionId.SEND_WAVE:
        sent = await send_batch(session, request, snap.wave_n, snap.radius_km, request.wave, rules)
        request.wave_started_at = now
        req_svc.add_event(session, request.id, "agent", "extra_wave",
                          f"Asked {sent} more donor{'s' if sent != 1 else ''} within {snap.radius_km:g} km.", rationale=why,
                          data={"sent": sent})
        result.sent += sent
    elif act.id is ActionId.ALERT_COORDINATOR:
        await _alert(session, request, why)
        request.wave_started_at = now
    elif act.id is ActionId.PUBLISH_CARD:
        req_svc.add_event(session, request.id, "agent", "card_published",
                          "A shareable request card is ready on the tracking page.", rationale=why,
                          data={"path": f"/r/{request.code}"})
        request.wave_started_at = now
    elif act.id is ActionId.WAIT:
        request.wave_started_at = now
        req_svc.add_event(session, request.id, "agent", "agent_wait", "Waiting one more interval for replies.", rationale=why)
    return result


async def tick_all(factory: async_sessionmaker[AsyncSession], rules: Rules | None = None, llm: LLM | None = None) -> list[TickResult]:
    """One pass over every live request. Each request has its own transaction, so one failure cannot block the rest."""
    rules = rules or get_rules()
    async with factory() as s:
        ids = list((await s.scalars(select(models.Request.id).where(models.Request.status.in_(LIVE)))).all())
    out: list[TickResult] = []
    for rid in ids:
        async with factory() as s:
            try:
                req = (await s.scalars(select(models.Request).where(models.Request.id == rid)
                                       .with_for_update(skip_locked=True))).first()
                if req is None:
                    continue
                out.append(await tick_request(s, req, rules, llm))
                await s.commit()
            except Exception:  # noqa: BLE001 - keep the loop alive
                log.exception("agent tick failed for request %s", rid)
                await s.rollback()
    return out


def tick_interval(rules: Rules, demo: bool) -> float:
    return float(rules.demo.agent_tick_seconds if demo else rules.agent.tick_seconds)

