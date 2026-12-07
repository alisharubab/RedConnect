"""FastAPI app factory."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import auth, db, models
from app.agent.executor import tick_all, tick_interval
from app.ai.llm import TraceRecord, get_llm
from app.channels import agent_platform
from app.config import get_rules, get_settings
from app.privacy import redact_phones
from app.routers import admin, analytics, channels, donors, public
from app.services import reference

log = logging.getLogger("redconnect")


_trace_tasks: set[asyncio.Task[None]] = set()


async def _write_trace(rec: TraceRecord) -> None:
    try:
        async with db.session_factory()() as s:
            s.add(models.AiTrace(purpose=rec.purpose, model=rec.model, input_excerpt=redact_phones(rec.input_excerpt),
                                 output=rec.output, latency_ms=rec.latency_ms, fallback=rec.fallback, request_id=rec.request_id))
            await s.commit()
    except Exception:  # noqa: BLE001 - tracing must never break a request
        log.warning("could not write AI trace")


async def _trace_sink(rec: TraceRecord) -> None:
    """Write in the background: the caller's transaction may hold the SQLite write lock, so waiting here would deadlock."""
    task = asyncio.create_task(_write_trace(rec))
    _trace_tasks.add(task)
    task.add_done_callback(_trace_tasks.discard)


async def _agent_loop() -> None:
    """The coordinator agent: one pass over live requests every few seconds (TRD section 9)."""
    rules = get_rules()
    while True:
        try:
            await tick_all(db.session_factory(), rules)
        except Exception:  # noqa: BLE001 - the loop must survive any single failure
            log.exception("agent pass failed")
        await asyncio.sleep(tick_interval(rules, get_settings().demo_mode))


@asynccontextmanager
async def lifespan(_: FastAPI):  # noqa: ANN201
    cfg = get_settings()
    if cfg.app_env == "prod" and (cfg.secret_key == "change-me" or cfg.admin_password == "change-me-too"):
        raise RuntimeError("Set SECRET_KEY and ADMIN_PASSWORD before running with APP_ENV=prod")
    await db.create_all()
    async with db.session_factory()() as s:
        await reference.sync_hospitals(s)
        await auth.ensure_admin(s)
        await s.commit()
    get_llm().trace_sink = _trace_sink
    log.info("Red Connect API ready (channel=%s)", get_settings().channel)
    loop = asyncio.create_task(_agent_loop()) if cfg.agent_enabled else None
    pollers: list[asyncio.Task[None]] = []
    if cfg.channel == "agent" and cfg.agent_enabled:
        async with db.session_factory()() as s:
            await channels.ensure_personas(s)
        pollers = [asyncio.create_task(agent_platform.poll_forever(link, db.session_factory()))
                   for link in agent_platform.links_from(cfg)]
        log.info("WhatsApp Agents: polling %d agent chat(s)", len(pollers))
    yield
    for t in pollers:
        t.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await t
    if loop is not None:
        loop.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await loop
    await db.get_engine().dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Red Connect API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware, allow_origins=[settings.web_origin], allow_credentials=True,
        allow_methods=["*"], allow_headers=["*"],
    )
    for r in (public.router, donors.router, admin.router, analytics.router, channels.router):
        app.include_router(r, prefix="/api/v1")
    return app


app = create_app()
