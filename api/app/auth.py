"""Coordinator login and donor sessions. httpOnly JWT cookies (TRD section 6 and 11)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Literal

import bcrypt
import jwt
from fastapi import Cookie, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import models
from app.config import get_settings
from app.db import get_session

ADMIN_COOKIE = "rc_admin"
DONOR_COOKIE = "rc_donor"
REQUESTER_COOKIE = "rc_req"
ALGO = "HS256"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


def make_token(subject: str, kind: Literal["admin", "donor", "requester"], hours: int) -> str:
    exp = datetime.now(UTC) + timedelta(hours=hours)  # real time: jwt checks expiry against it, not the app (demo or test) clock
    return jwt.encode({"sub": subject, "kind": kind, "exp": exp}, get_settings().secret_key, algorithm=ALGO)


def read_token(token: str | None, kind: str) -> str | None:
    if not token:
        return None
    try:
        data = jwt.decode(token, get_settings().secret_key, algorithms=[ALGO])
    except jwt.PyJWTError:
        return None
    return data["sub"] if data.get("kind") == kind else None


def set_cookie(response: Response, name: str, token: str, hours: int) -> None:
    s = get_settings()
    response.set_cookie(name, token, max_age=hours * 3600, httponly=True, samesite="lax", secure=s.app_env == "prod", path="/")


async def current_user(
    rc_admin: str | None = Cookie(default=None), session: AsyncSession = Depends(get_session)
) -> models.User:
    user_id = read_token(rc_admin, "admin")
    user = await session.get(models.User, user_id) if user_id else None
    if user is None:
        raise HTTPException(status_code=401, detail="Sign in required")
    return user


async def current_donor(
    rc_donor: str | None = Cookie(default=None), session: AsyncSession = Depends(get_session)
) -> models.Donor:
    donor_id = read_token(rc_donor, "donor")
    donor = await session.get(models.Donor, donor_id) if donor_id else None
    if donor is None or donor.deleted_at is not None:
        raise HTTPException(status_code=401, detail="Open your link again to see your profile")
    return donor


async def ensure_admin(session: AsyncSession) -> models.User:
    """Create the coordinator account from ADMIN_EMAIL / ADMIN_PASSWORD when it does not exist yet."""
    s = get_settings()
    user = await session.scalar(select(models.User).where(models.User.email == s.admin_email.lower()))
    if user is None:
        user = models.User(email=s.admin_email.lower(), password_hash=hash_password(s.admin_password), role="coordinator")
        session.add(user)
        await session.flush()
    return user


async def current_requester_id(rc_req: str | None = Cookie(default=None)) -> str | None:
    """The requester who confirmed a request from this browser (BR-08: lets them see accepted donors' numbers)."""
    return read_token(rc_req, "requester")
