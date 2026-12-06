"""One place for "now", so tests and the demo can pin the clock."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.config import get_settings

_override: datetime | None = None


def set_now(value: datetime | None) -> None:
    global _override
    _override = value


def tz() -> ZoneInfo:
    return ZoneInfo(get_settings().timezone)


def now() -> datetime:
    """Timezone-aware, in the app timezone (Asia/Karachi by default)."""
    return _override.astimezone(tz()) if _override else datetime.now(tz())


def today() -> date:
    return now().date()
