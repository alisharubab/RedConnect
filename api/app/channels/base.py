"""Channel adapter (CLAUDE.md rule 2): every outside channel sits behind this interface.

The app runs end to end with CHANNEL=simulated and no WhatsApp credentials. WhatsApp is a second
implementation of the same interface, wrapped so that a failure falls back to the simulated phone.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Protocol

Kind = Literal["text", "buttons", "location_request", "location"]


@dataclass
class Button:
    id: str
    title: str  # WhatsApp allows at most 20 characters


@dataclass
class Outbound:
    kind: Kind = "text"
    text: str = ""
    buttons: list[Button] = field(default_factory=list)  # at most three
    lat: float | None = None
    lng: float | None = None
    name: str | None = None  # label for a location pin
    purpose: str = ""  # e.g. "offer", "requester_update" (for tests and the console)
    request_id: str | None = None
    donor_id: str | None = None

    def body(self) -> dict[str, object]:
        out: dict[str, object] = {"text": self.text, "purpose": self.purpose}
        if self.buttons:
            out["buttons"] = [{"id": b.id, "title": b.title} for b in self.buttons]
        if self.kind in ("location", "location_request"):
            out.update(lat=self.lat, lng=self.lng, name=self.name)
        return out


@dataclass
class SendResult:
    ok: bool
    channel: str
    error: str | None = None
    wa_message_id: str | None = None


class ChannelAdapter(Protocol):
    name: str

    async def send(self, session, phone: str, msg: Outbound) -> SendResult:  # noqa: ANN001
        """Deliver one message. Must not raise: return SendResult(ok=False, error=...)."""
        ...
