"""Request and response models for the HTTP API. Every response that can carry a donor goes through privacy.mask_phone."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

BloodGroup = Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
RequestGroup = Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "Any"]  # a request may accept any group
DonorGroup = Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "Unknown"]  # a donor may not know theirs


class DraftIn(BaseModel):
    text: str = Field(min_length=3, max_length=2000)
    contact_phone: str | None = None
    channel: Literal["web"] = "web"
    language: Literal["en", "ur", "roman_ur"] = "en"  # the page language: replies follow it


class AnswerIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class FieldOut(BaseModel):
    value: Any = None
    source: str | None = None
    assumed: bool = False


class HospitalOut(BaseModel):
    id: str
    name: str
    short_name: str | None = None
    city: str
    area: str | None = None
    lat: float
    lng: float
    type: str = "private"


class HospitalMatchOut(BaseModel):
    hospital: HospitalOut
    matched_text: str
    method: str
    ambiguous: bool
    alternatives: list[HospitalOut] = []
    city_mismatch: bool = False


class UnderstandingOut(BaseModel):
    draft_id: str
    language: str
    intent: str
    blood_group: FieldOut
    component: FieldOut
    units: FieldOut
    hospital_text: FieldOut
    hospital: HospitalMatchOut | None = None
    hospital_listed: bool
    area_text: FieldOut
    needed_by: FieldOut
    urgency: Literal["critical", "urgent", "planned"]
    urgency_reason: str
    patient_label: FieldOut
    patient_name: FieldOut
    patient_age: FieldOut
    patient_condition: FieldOut
    attendant_phone: FieldOut
    mentions_payment: bool
    recurring: bool
    missing: list[str]
    follow_up: str | None
    can_confirm: bool
    blocking: list[str]
    used_fallback: bool
    note: str


class EditsIn(BaseModel):
    blood_group: RequestGroup | None = None
    units: int | None = Field(default=None, ge=1, le=50)
    hospital_id: str | None = None
    component: Literal["whole_blood", "platelets"] | None = None


class ConfirmIn(BaseModel):
    edits: EditsIn | None = None
    share_requester_phone: bool = False


class ConfirmOut(BaseModel):
    code: str
    tracking_url: str
    status: str
    urgency: str


class TrackAction(BaseModel):
    action: Literal["cancel", "covered_elsewhere"]
    note: str | None = Field(default=None, max_length=300)


class DonorIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    phone: str
    blood_group: DonorGroup
    sex: Literal["male", "female", "other"]
    dob: date
    weight_band: Literal["under_50", "50_plus"]
    area_id: str | None = None
    lat: float | None = Field(default=None, ge=33.0, le=34.3)
    lng: float | None = Field(default=None, ge=72.4, le=73.7)
    last_donation_date: date | None = None
    consent: bool
    language: Literal["en", "ur", "roman_ur"] = "en"


class DonorPatch(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    area_id: str | None = None
    lat: float | None = Field(default=None, ge=33.0, le=34.3)
    lng: float | None = Field(default=None, ge=72.4, le=73.7)
    weight_band: Literal["under_50", "50_plus"] | None = None
    last_donation_date: date | None = None
    language: Literal["en", "ur", "roman_ur"] | None = None
    blood_group: BloodGroup | None = None  # only allowed while the stored group is "Unknown"


class AvailabilityIn(BaseModel):
    status: Literal["available", "unavailable", "snoozed"]
    snooze_days: Literal[7, 30] | None = None


class OfferResponseIn(BaseModel):
    action: Literal["accept", "decline"]
    eta_minutes: int | None = Field(default=None, ge=0, le=600)
    reason: Literal["busy", "unwell", "too_far", "recently_donated", "other"] | None = None


class DonorRef(BaseModel):
    donor_id: str


class UrgencyIn(BaseModel):
    urgency: Literal["critical", "urgent", "planned"]
    note: str | None = Field(default=None, max_length=200)


class NoteIn(BaseModel):
    note: str | None = Field(default=None, max_length=300)


class LoginIn(BaseModel):
    email: str
    password: str


class ErrorOut(BaseModel):
    code: str
    message: str
    detail: datetime | None = None
