"""SimulatedChannel (FR-508, TRD 10.6): messages are stored in `messages` and shown on the /sim phone page."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app import models
from app.channels.base import Outbound, SendResult


class SimulatedChannel:
    name = "simulated"

    async def send(self, session: AsyncSession, phone: str, msg: Outbound) -> SendResult:
        session.add(models.Message(
            channel=self.name, direction="out", phone=phone, donor_id=msg.donor_id, request_id=msg.request_id,
            kind=msg.kind, body=msg.body(), status="delivered",
        ))
        await session.flush()
        return SendResult(ok=True, channel=self.name)
