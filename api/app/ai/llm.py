"""The one LLM wrapper (CLAUDE.md: LLM through one provider wrapper, model names from env).

Contract (TRD 7.1): structured output validated by Pydantic, one retry on validation failure,
`None` on timeout or any error so callers fall back to rules (CLAUDE.md rule 5). Every call produces
a trace record (purpose, redacted excerpt, output, latency, fallback flag).

The LLM reads and writes. It never decides eligibility, compatibility or ranking.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from app.config import Settings, get_settings
from app.privacy import redact_phones

log = logging.getLogger("redconnect.llm")
M = TypeVar("M", bound=BaseModel)
Tier = Literal["fast", "smart"]
EXCERPT_CHARS = 400


@dataclass
class TraceRecord:
    purpose: str
    model: str
    input_excerpt: str
    output: dict[str, Any] | None
    latency_ms: int
    fallback: bool
    request_id: str | None = None
    error: str | None = None


TraceSink = Callable[[TraceRecord], Awaitable[None]]


class Provider(Protocol):
    name: str

    async def complete(self, *, model: str, system: str, user: str, schema: dict[str, Any], timeout_s: float) -> str:
        """Return the raw JSON text. Raise on failure."""


class MockProvider:
    """Canned outputs keyed by a hash of (purpose, user text) for tests and offline demos.

    With nothing registered it raises, which makes callers use their rules fallback. That is the
    intended default when no API key is configured.
    """

    name = "mock"

    def __init__(self) -> None:
        self.canned: dict[str, str] = {}

    @staticmethod
    def key(purpose: str, user: str) -> str:
        return hashlib.sha256(f"{purpose}\n{user}".encode()).hexdigest()

    def register(self, purpose: str, user: str, output: dict[str, Any] | BaseModel) -> None:
        payload = output.model_dump(mode="json") if isinstance(output, BaseModel) else output
        self.canned[self.key(purpose, user)] = json.dumps(payload)

    async def complete(self, *, model: str, system: str, user: str, schema: dict[str, Any], timeout_s: float) -> str:
        # purpose is smuggled in the system prompt's first line by the wrapper
        purpose = system.split("\n", 1)[0].removeprefix("# purpose: ")
        hit = self.canned.get(self.key(purpose, user))
        if hit is None:
            raise LookupError("no canned output for this input")
        return hit


class AnthropicProvider:
    """Anthropic Messages API with structured output (`output_config.format`).

    Current models reject forced tool_choice, so JSON is requested through structured outputs and then
    validated again with Pydantic. Not exercised in CI (needs a key): it is the only untested provider.
    """

    name = "anthropic"

    def __init__(self, api_key: str) -> None:
        import anthropic

        self._client = anthropic.AsyncAnthropic(api_key=api_key, max_retries=0)

    async def complete(self, *, model: str, system: str, user: str, schema: dict[str, Any], timeout_s: float) -> str:
        resp = await self._client.messages.create(
            model=model,
            max_tokens=1500,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
            timeout=timeout_s,
        )
        if resp.stop_reason == "refusal":
            raise RuntimeError("model refused")
        text = "".join(b.text for b in resp.content if b.type == "text")
        if not text:
            raise RuntimeError("empty response")
        return text


def _strict_schema(model: type[BaseModel]) -> dict[str, Any]:
    """Pydantic JSON schema with additionalProperties=false on every object (structured outputs)."""
    schema = model.model_json_schema()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("type") == "object" or "properties" in node:
                node.setdefault("additionalProperties", False)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(schema)
    return schema


@dataclass
class LLM:
    settings: Settings = field(default_factory=get_settings)
    provider: Provider | None = None
    trace_sink: TraceSink | None = None

    def __post_init__(self) -> None:
        if self.provider is None:
            self.provider = self._build_provider()

    def _build_provider(self) -> Provider | None:
        s = self.settings
        if s.llm_provider == "anthropic" and s.llm_api_key and s.llm_model_fast:
            return AnthropicProvider(s.llm_api_key)
        if s.llm_provider == "mock":
            return MockProvider()
        log.warning("LLM provider %r not usable (missing key or model); using rules fallback", s.llm_provider)
        return None

    @property
    def available(self) -> bool:
        return self.provider is not None

    def model_for(self, tier: Tier) -> str:
        return self.settings.llm_model_smart if tier == "smart" else self.settings.llm_model_fast

    async def complete_json(
        self,
        *,
        purpose: str,
        system: str,
        user: str,
        schema: type[M],
        tier: Tier = "fast",
        timeout_s: float | None = None,
        request_id: str | None = None,
    ) -> M | None:
        timeout = timeout_s or self.settings.llm_timeout_s
        started = time.perf_counter()
        model = self.model_for(tier) or "mock"
        out: M | None = None
        err: str | None = None

        if self.provider is not None:
            full_system = f"# purpose: {purpose}\n{system}"
            for _ in range(2):  # retry once on validation failure only
                try:
                    raw = await asyncio.wait_for(
                        self.provider.complete(
                            model=model, system=full_system, user=user, schema=_strict_schema(schema), timeout_s=timeout
                        ),
                        timeout=timeout + 1,
                    )
                    out = schema.model_validate_json(raw)
                    err = None
                    break
                except ValidationError as exc:
                    err = f"validation: {exc.error_count()} errors"
                    continue
                except Exception as exc:  # noqa: BLE001 - timeouts, network, refusals, canned misses
                    err = f"{type(exc).__name__}"
                    break
        else:
            err = "no provider"

        latency_ms = int((time.perf_counter() - started) * 1000)
        if self.trace_sink is not None:
            try:
                await self.trace_sink(
                    TraceRecord(
                        purpose=purpose,
                        model=model,
                        input_excerpt=redact_phones(user)[:EXCERPT_CHARS],
                        output=out.model_dump(mode="json") if out else None,
                        latency_ms=latency_ms,
                        fallback=out is None,
                        request_id=request_id,
                        error=err,
                    )
                )
            except Exception:  # noqa: BLE001 - tracing must never break a request
                log.exception("trace sink failed")
        return out


_llm: LLM | None = None


def get_llm() -> LLM:
    global _llm
    if _llm is None:
        _llm = LLM()
    return _llm


def set_llm(llm: LLM | None) -> None:
    """Tests and the app factory replace the singleton."""
    global _llm
    _llm = llm
