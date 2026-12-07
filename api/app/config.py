"""Environment settings and the rules.yaml loader (CLAUDE.md rule 8: no magic numbers in code)."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    app_env: str = "dev"
    web_origin: str = "http://localhost:3000"
    api_base_url: str = "http://localhost:8000"
    database_url: str = f"sqlite+aiosqlite:///{(ROOT / 'redconnect.db').as_posix()}"
    secret_key: str = "change-me"
    timezone: str = "Asia/Karachi"
    demo_mode: bool = False
    agent_enabled: bool = True  # tests turn the background loop off and call tick() themselves

    admin_email: str = "coordinator@redconnect.local"
    admin_password: str = "change-me-too"

    llm_provider: Literal["anthropic", "openai", "mock"] = "mock"
    llm_api_key: str = ""
    llm_model_fast: str = ""
    llm_model_smart: str = ""
    llm_timeout_s: float = 6.0

    channel: Literal["simulated", "whatsapp", "agent"] = "simulated"
    wa_api_version: str = ""
    wa_phone_number_id: str = ""
    wa_business_account_id: str = ""
    wa_access_token: str = ""
    wa_app_secret: str = ""
    wa_verify_token: str = ""
    wa_public_number: str = ""
    # WhatsApp "Agents" (personal agent chats, testing only). One agent per demo person. Unofficial API, see channels/agent_platform.py
    wa_agent_base_url: str = "https://api.whatsapp.com/agent/v1"
    wa_agent_requester_key: str = ""
    wa_agent_donor_key: str = ""
    wa_agent_requester_phone: str = "+923005559001"   # the simulator persona each agent chat plays
    wa_agent_donor_phone: str = "+923005559002"

    map_style_url: str = ""

    rules_path: str = str(ROOT / "config" / "rules.yaml")
    hospitals_path: str = str(DATA_DIR / "hospitals.json")


@lru_cache
def get_settings() -> Settings:
    return Settings()


# ---------------------------------------------------------------- rules.yaml


class EligibilityRules(BaseModel):
    min_age: int
    max_age: int
    min_weight_kg: int
    interval_days: dict[str, int]


class UrgencyRules(BaseModel):
    critical_hours: float
    urgent_hours: float
    urgent_includes_tomorrow: bool = True
    day_parts: dict[str, int]


class QuietHours(BaseModel):
    start: str
    end: str
    only_critical: bool


class OfferRules(BaseModel):
    expiry_minutes: dict[str, int]
    max_per_donor_per_day: int
    critical_extra_per_day: int
    max_donors_per_request: int
    quiet_hours: QuietHours


class WaveStep(BaseModel):
    n: int
    radius_km: float
    wait_min: int


class ScoreWeights(BaseModel):
    dist: float
    rel: float
    exact: float
    rest: float
    speed: float


class ScoringRules(BaseModel):
    normal: ScoreWeights
    critical: ScoreWeights
    exact_same_abo_other_rh: float
    exact_other_compatible: float
    no_history_neutral: float


class BufferRules(BaseModel):
    critical: int
    urgent: int
    planned: int
    max_total: int


class ExtractionRules(BaseModel):
    max_units: int
    max_follow_ups: int
    hospital_match_threshold: float
    hospital_ambiguity_margin: float


class RiskRules(BaseModel):
    review_threshold: float
    flag_threshold: float
    weights: dict[str, float]
    frequent_requester_count: int
    frequent_window_hours: int


class AgentRules(BaseModel):
    judgment_timeout_s: float
    alert_at_wave: int
    max_sends_per_tick: int
    reply_average_weight: float
    tick_seconds: int


class ChannelRules(BaseModel):
    inbound_per_minute: int
    agent_sends_per_minute: int
    agent_poll_timeout_s: int
    agent_poll_limit: int
    agent_backoff_s: int
    agent_text_limit: int


class DemoRules(BaseModel):
    time_compression: int
    agent_tick_seconds: int


class ForecastRules(BaseModel):
    horizon_days: int
    history_days: int
    level_days: int
    season_weeks: int
    band_z: float


class SampleRules(BaseModel):
    seed: int
    units_per_day: float
    trend_per_day: float
    weekday: list[float]
    hospitals: dict[str, float]
    groups: dict[str, float]


class AnalyticsRules(BaseModel):
    window_days: int
    min_bench: int
    donors_per_unit: int
    recommendations: int
    forecast: ForecastRules
    sample: SampleRules


class Rules(BaseModel):
    eligibility: EligibilityRules
    urgency: UrgencyRules
    offers: OfferRules
    waves: dict[str, list[WaveStep]]
    buffer: BufferRules
    scoring: ScoringRules
    extraction: ExtractionRules
    risk: RiskRules
    agent: AgentRules
    channels: ChannelRules
    demo: DemoRules
    analytics: AnalyticsRules


def load_rules(path: str | os.PathLike[str]) -> Rules:
    with open(path, encoding="utf-8") as f:
        return Rules.model_validate(yaml.safe_load(f))


@lru_cache
def get_rules() -> Rules:
    return load_rules(get_settings().rules_path)
