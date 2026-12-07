"""All tables from TRD section 5. Portable types only (String ids, JSON), so SQLite and Postgres both work."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Date, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, UTCDateTime


def new_id() -> str:
    return uuid.uuid4().hex


def utcnow() -> datetime:
    return datetime.now(UTC)


class IdMixin:
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class Hospital(IdMixin, Base):
    __tablename__ = "hospitals"

    slug: Mapped[str] = mapped_column(String(80), unique=True)  # stable id from data/hospitals.json
    name: Mapped[str] = mapped_column(String(200))
    short_name: Mapped[str | None] = mapped_column(String(60))
    aliases: Mapped[list[str]] = mapped_column(JSON, default=list)
    area: Mapped[str | None] = mapped_column(String(120))
    city: Mapped[str] = mapped_column(String(40))
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    type: Mapped[str] = mapped_column(String(20), default="private")
    tier: Mapped[str] = mapped_column(String(10), default="minor")
    replacement_policy: Mapped[str] = mapped_column(String(20), default="any_donor")
    verified: Mapped[bool] = mapped_column(Boolean, default=False)


class Donor(IdMixin, Base):
    __tablename__ = "donors"
    __table_args__ = (
        Index("ix_donors_match", "blood_group", "status", "next_eligible_date"),
        Index("ix_donors_geo", "lat", "lng"),
    )

    name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(20), unique=True)
    sex: Mapped[str | None] = mapped_column(String(10))
    dob: Mapped[date] = mapped_column(Date)
    weight_band: Mapped[str] = mapped_column(String(10), default="50_plus")
    blood_group: Mapped[str] = mapped_column(String(8))  # a group, or "Unknown" (never asked until it is set)
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    area_label: Mapped[str | None] = mapped_column(String(120))
    city: Mapped[str | None] = mapped_column(String(40))
    last_donation_date: Mapped[date | None] = mapped_column(Date)
    next_eligible_date: Mapped[date | None] = mapped_column(Date)
    deferred_until: Mapped[date | None] = mapped_column(Date)  # set by the blood bank, never by the donor
    status: Mapped[str] = mapped_column(String(12), default="available")  # available|unavailable|snoozed
    snooze_until: Mapped[datetime | None] = mapped_column(UTCDateTime)
    language: Mapped[str] = mapped_column(String(10), default="en")
    consent_share_phone: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    offers_received: Mapped[int] = mapped_column(Integer, default=0)
    offers_replied: Mapped[int] = mapped_column(Integer, default=0)
    offers_accepted: Mapped[int] = mapped_column(Integer, default=0)
    showed_up: Mapped[int] = mapped_column(Integer, default=0)
    no_shows: Mapped[int] = mapped_column(Integer, default=0)
    avg_reply_seconds: Mapped[int | None] = mapped_column(Integer)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)  # CLAUDE.md rule 4
    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class Requester(IdMixin, Base):
    __tablename__ = "requesters"

    phone: Mapped[str] = mapped_column(String(20), unique=True)
    first_seen_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    request_count: Mapped[int] = mapped_column(Integer, default=0)


class Request(IdMixin, Base):
    __tablename__ = "requests"
    __table_args__ = (Index("ix_requests_status", "status", "urgency"),)

    code: Mapped[str] = mapped_column(String(16), unique=True)
    requester_id: Mapped[str | None] = mapped_column(ForeignKey("requesters.id"))
    source_channel: Mapped[str] = mapped_column(String(12), default="web")
    raw_text: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String(10), default="en")
    blood_group: Mapped[str] = mapped_column(String(3))
    component: Mapped[str] = mapped_column(String(12), default="whole_blood")
    units_needed: Mapped[int] = mapped_column(Integer, default=1)
    units_covered: Mapped[int] = mapped_column(Integer, default=0)
    hospital_id: Mapped[str | None] = mapped_column(ForeignKey("hospitals.id"))
    hospital_text: Mapped[str | None] = mapped_column(String(200))
    area_text: Mapped[str | None] = mapped_column(String(120))
    lat: Mapped[float | None] = mapped_column(Float)
    lng: Mapped[float | None] = mapped_column(Float)
    needed_by: Mapped[datetime | None] = mapped_column(UTCDateTime)
    urgency: Mapped[str] = mapped_column(String(10), default="urgent")
    urgency_reason: Mapped[str | None] = mapped_column(String(240))
    patient_label: Mapped[str | None] = mapped_column(String(60))
    # patient card (optional). Never in public or pre-accept views: a donor sees it only after accepting (BR-08).
    patient_name: Mapped[str | None] = mapped_column(String(80))
    patient_age: Mapped[int | None] = mapped_column(Integer)
    patient_condition: Mapped[str | None] = mapped_column(String(120))
    attendant_phone: Mapped[str | None] = mapped_column(String(20))
    replacement_required: Mapped[bool] = mapped_column(Boolean, default=False)
    recurring: Mapped[bool] = mapped_column(Boolean, default=False)
    # pending_review -> open -> covered (enough accepted) -> fulfilled (donations confirmed); or cancelled | closed | expired
    status: Mapped[str] = mapped_column(String(16), default="open")
    wave: Mapped[int] = mapped_column(Integer, default=0)
    radius_km: Mapped[float] = mapped_column(Float, default=5.0)
    wave_started_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    alerted_at: Mapped[datetime | None] = mapped_column(UTCDateTime)  # coordinator alert sent (once)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    risk_flags: Mapped[list[str]] = mapped_column(JSON, default=list)
    duplicate_of: Mapped[str | None] = mapped_column(ForeignKey("requests.id"))
    extraction: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    share_requester_phone: Mapped[bool] = mapped_column(Boolean, default=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    closed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class Draft(IdMixin, Base):
    """A request being understood: the sender has typed a message but not confirmed yet (FR-205)."""

    __tablename__ = "request_drafts"

    contact_phone: Mapped[str | None] = mapped_column(String(20))
    channel: Mapped[str] = mapped_column(String(12), default="web")
    texts: Mapped[list[str]] = mapped_column(JSON, default=list)  # the first message plus answers to follow-ups
    follow_ups_asked: Mapped[int] = mapped_column(Integer, default=0)
    extraction: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    used_fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    confirmed_request_id: Mapped[str | None] = mapped_column(String(32))


class Offer(IdMixin, Base):
    __tablename__ = "offers"
    __table_args__ = (Index("ix_offers_request", "request_id", "status"),)

    request_id: Mapped[str] = mapped_column(ForeignKey("requests.id"))
    donor_id: Mapped[str] = mapped_column(ForeignKey("donors.id"))
    wave: Mapped[int] = mapped_column(Integer, default=1)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    score_breakdown: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    reason: Mapped[str | None] = mapped_column(String(240))
    status: Mapped[str] = mapped_column(String(12), default="candidate")  # sent|accepted|declined|expired|cancelled|donated|no_show|undeliverable|excluded
    sent_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    responded_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    eta_minutes: Mapped[int | None] = mapped_column(Integer)
    decline_reason: Mapped[str | None] = mapped_column(String(40))
    phone_revealed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    donated_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class RequestEvent(IdMixin, Base):
    """Append-only timeline. Nothing updates or deletes these rows."""

    __tablename__ = "request_events"

    request_id: Mapped[str] = mapped_column(ForeignKey("requests.id"), index=True)
    ts: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    actor: Mapped[str] = mapped_column(String(12))  # agent|coordinator|requester|donor|system
    type: Mapped[str] = mapped_column(String(40))
    message: Mapped[str] = mapped_column(Text, default="")
    rationale: Mapped[str | None] = mapped_column(Text)
    data: Mapped[dict[str, Any] | None] = mapped_column(JSON)


class Message(IdMixin, Base):
    __tablename__ = "messages"

    channel: Mapped[str] = mapped_column(String(12))
    direction: Mapped[str] = mapped_column(String(3))
    wa_message_id: Mapped[str | None] = mapped_column(String(120), unique=True)
    phone: Mapped[str] = mapped_column(String(20), index=True)
    donor_id: Mapped[str | None] = mapped_column(ForeignKey("donors.id"))
    request_id: Mapped[str | None] = mapped_column(ForeignKey("requests.id"))
    kind: Mapped[str] = mapped_column(String(30), default="text")
    body: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(12), default="sent")
    error: Mapped[str | None] = mapped_column(Text)


class Conversation(Base):
    __tablename__ = "conversations"

    phone: Mapped[str] = mapped_column(String(20), primary_key=True)
    state: Mapped[str] = mapped_column(String(30), default="idle")
    context: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    language: Mapped[str] = mapped_column(String(10), default="en")
    last_inbound_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class Slip(IdMixin, Base):
    __tablename__ = "slips"

    code: Mapped[str] = mapped_column(String(16), unique=True)
    request_id: Mapped[str] = mapped_column(ForeignKey("requests.id"))
    donor_id: Mapped[str] = mapped_column(ForeignKey("donors.id"))
    bag_no: Mapped[str | None] = mapped_column(String(40))
    blood_bank: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(12), default="issued")
    issued_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    valid_until: Mapped[datetime | None] = mapped_column(UTCDateTime)
    received_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    received_by: Mapped[str | None] = mapped_column(String(80))


class Circle(IdMixin, Base):
    __tablename__ = "circles"

    name: Mapped[str] = mapped_column(String(120))
    patient_label: Mapped[str | None] = mapped_column(String(60))
    blood_group: Mapped[str] = mapped_column(String(3))
    hospital_id: Mapped[str | None] = mapped_column(ForeignKey("hospitals.id"))
    interval_days: Mapped[int] = mapped_column(Integer, default=21)
    next_due: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(12), default="active")


class CircleMember(IdMixin, Base):
    __tablename__ = "circle_members"

    circle_id: Mapped[str] = mapped_column(ForeignKey("circles.id"))
    donor_id: Mapped[str] = mapped_column(ForeignKey("donors.id"))
    last_served_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class CircleCycle(IdMixin, Base):
    __tablename__ = "circle_cycles"

    circle_id: Mapped[str] = mapped_column(ForeignKey("circles.id"))
    due_date: Mapped[date] = mapped_column(Date)
    donor_id: Mapped[str | None] = mapped_column(ForeignKey("donors.id"))
    status: Mapped[str] = mapped_column(String(12), default="planned")
    request_id: Mapped[str | None] = mapped_column(ForeignKey("requests.id"))


class Flag(IdMixin, Base):
    __tablename__ = "flags"

    request_id: Mapped[str] = mapped_column(ForeignKey("requests.id"), index=True)
    type: Mapped[str] = mapped_column(String(30))  # payment_mention|unknown_hospital|duplicate|unrealistic_units|...
    severity: Mapped[str] = mapped_column(String(8), default="medium")
    detail: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    resolved_by: Mapped[str | None] = mapped_column(String(80))
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class User(IdMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(200), unique=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    role: Mapped[str] = mapped_column(String(12), default="coordinator")


class MagicLink(IdMixin, Base):
    __tablename__ = "magic_links"

    donor_id: Mapped[str] = mapped_column(ForeignKey("donors.id"))
    token_hash: Mapped[str] = mapped_column(String(80), index=True)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime)
    used_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class AiTrace(IdMixin, Base):
    __tablename__ = "ai_traces"

    ts: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    purpose: Mapped[str] = mapped_column(String(40))
    model: Mapped[str] = mapped_column(String(80), default="")
    input_excerpt: Mapped[str] = mapped_column(Text, default="")  # phone numbers redacted before this is written
    output: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    request_id: Mapped[str | None] = mapped_column(String(32))


class DemandHistory(IdMixin, Base):
    """Synthetic. Anything drawn from this table is labelled as sample data in the UI (CLAUDE.md rule 4)."""

    __tablename__ = "demand_history"

    date: Mapped[date] = mapped_column(Date)
    area: Mapped[str] = mapped_column(String(120))
    blood_group: Mapped[str] = mapped_column(String(3))
    units: Mapped[int] = mapped_column(Integer)
