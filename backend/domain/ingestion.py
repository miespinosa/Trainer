"""Domain models for Strava activity ingestion."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class StravaWebhookEvent(BaseModel):
    """Incoming Strava webhook event."""

    object_type: str
    object_id: int
    aspect_type: str
    owner_id: int
    subscription_id: int
    event_time: int


class StravaTokens(BaseModel):
    """Strava OAuth tokens for an athlete."""

    athlete_id: UUID
    strava_athlete_id: int
    access_token: str
    refresh_token: str
    expires_at: datetime


class StravaActivityDetail(BaseModel):
    """Relevant fields from Strava activity detail response."""

    id: int
    name: str
    type: str
    start_date: datetime
    moving_time: int
    elapsed_time: int
    distance: float
    average_watts: float | None = None
    weighted_average_watts: float | None = None
    device_watts: bool = Field(default=False, description="True if power meter present")
