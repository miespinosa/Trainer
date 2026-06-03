"""Athlete physiological state domain model."""

from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field


class AthleteInputs(BaseModel):
    """Raw physiological inputs for state calculation."""

    ftp: float = Field(gt=0, description="Functional Threshold Power in watts")
    sleep_score: float = Field(ge=0, le=100, description="Sleep quality 0-100")
    hrv: float = Field(ge=0, description="Heart rate variability in ms")
    weight: float = Field(gt=0, description="Body weight in kg")


class Activity(BaseModel):
    """Single training activity contributing to load metrics."""

    athlete_id: UUID
    date: date
    tss: float = Field(ge=0, description="Training Stress Score")
    strava_activity_id: int | None = None
    name: str | None = None
    activity_type: str | None = None
    duration_seconds: int | None = None
    normalized_power: float | None = None
    average_power: float | None = None


CTL_DECAY_DAYS: int = 42
ATL_DECAY_DAYS: int = 7


class AthleteState(BaseModel):
    """Dynamic representation of athlete physiological state."""

    athlete_id: UUID
    date: date
    ctl: float = Field(default=0, ge=0, description="Chronic Training Load (42-day decay)")
    atl: float = Field(default=0, ge=0, description="Acute Training Load (7-day decay)")
    tsb: float = Field(default=0, description="Training Stress Balance (CTL - ATL)")
    readiness_score: float = Field(default=50, ge=0, le=100, description="Overall readiness 0-100")
    inputs: AthleteInputs | None = None
