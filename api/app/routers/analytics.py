"""Analytics routes (FR-1001 to 1004). Coordinator only. No donor phones or names appear in any payload."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import auth, models
from app.db import get_session
from app.matching.compat import GROUPS
from app.services import analytics as svc

router = APIRouter(prefix="/admin/analytics")


@router.get("/overview")
async def overview(_: models.User = Depends(auth.current_user), session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    return await svc.overview(session)


@router.get("/forecast")
async def forecast(
    group: str | None = Query(None), area: str | None = Query(None),
    _: models.User = Depends(auth.current_user), session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    if group is not None and group not in GROUPS:
        raise HTTPException(422, {"code": "bad_group", "message": "Blood group must be one of A+, A-, B+, B-, AB+, AB-, O+, O-."})
    return await svc.demand_forecast(session, group, area)
