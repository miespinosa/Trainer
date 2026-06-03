"""Strava API client for activity fetching and token management."""

import os
from datetime import datetime, timezone

import httpx

from backend.domain.ingestion import StravaActivityDetail, StravaTokens

STRAVA_API_BASE = "https://api.strava.com/api/v3"
STRAVA_TOKEN_URL = "https://www.strava.com/oauth/token"


class StravaClient:
    """Handles Strava API interactions."""

    def __init__(self) -> None:
        self._client_id = os.environ.get("STRAVA_CLIENT_ID", "")
        self._client_secret = os.environ.get("STRAVA_CLIENT_SECRET", "")

    async def refresh_token_if_expired(self, tokens: StravaTokens) -> StravaTokens:
        """Refresh access token if expired. Returns updated tokens."""
        if tokens.expires_at > datetime.now(timezone.utc):
            return tokens

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                STRAVA_TOKEN_URL,
                data={
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                    "grant_type": "refresh_token",
                    "refresh_token": tokens.refresh_token,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        return StravaTokens(
            athlete_id=tokens.athlete_id,
            strava_athlete_id=tokens.strava_athlete_id,
            access_token=data["access_token"],
            refresh_token=data["refresh_token"],
            expires_at=datetime.fromtimestamp(data["expires_at"], tz=timezone.utc),
        )

    async def get_activity(self, access_token: str, activity_id: int) -> StravaActivityDetail:
        """Fetch activity detail from Strava."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{STRAVA_API_BASE}/activities/{activity_id}",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            resp.raise_for_status()
            return StravaActivityDetail.model_validate(resp.json())

    async def get_power_stream(self, access_token: str, activity_id: int) -> list[int] | None:
        """Fetch power stream for an activity. Returns None if unavailable."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{STRAVA_API_BASE}/activities/{activity_id}/streams",
                params={"keys": "watts", "key_by_type": "true"},
                headers={"Authorization": f"Bearer {access_token}"},
            )
            if resp.status_code != 200:
                return None
            data = resp.json()
            watts = data.get("watts")
            if watts and "data" in watts:
                return watts["data"]
            return None
