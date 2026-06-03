"""Strava OAuth flow for athlete onboarding."""

import os
from datetime import datetime, timezone
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse

from backend.domain.ingestion import StravaTokens
from backend.repository import AthleteStateRepository

auth_router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])

STRAVA_AUTH_URL = "https://www.strava.com/oauth/authorize"
STRAVA_TOKEN_URL = "https://www.strava.com/oauth/token"


async def get_repository() -> AthleteStateRepository:
    raise NotImplementedError


@auth_router.get("/strava")
async def strava_login() -> RedirectResponse:
    """Redirect user to Strava authorization page."""
    client_id = os.environ.get("STRAVA_CLIENT_ID", "")
    redirect_uri = os.environ.get("STRAVA_REDIRECT_URI", "http://localhost:8000/api/v1/auth/strava/callback")
    url = (
        f"{STRAVA_AUTH_URL}?client_id={client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&response_type=code&approval_prompt=auto"
        f"&scope=read,activity:read_all"
    )
    return RedirectResponse(url)


@auth_router.get("/strava/callback")
async def strava_callback(
    code: str,
    repo: AthleteStateRepository = Depends(get_repository),
) -> RedirectResponse:
    """Exchange authorization code for tokens and create athlete."""
    client_id = os.environ.get("STRAVA_CLIENT_ID", "")
    client_secret = os.environ.get("STRAVA_CLIENT_SECRET", "")

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            STRAVA_TOKEN_URL,
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "grant_type": "authorization_code",
            },
        )
        if resp.status_code != 200:
            raise HTTPException(status_code=400, detail="Strava token exchange failed")
        data = resp.json()

    strava_athlete_id = data["athlete"]["id"]

    # Check if athlete already exists
    existing = await repo.get_strava_tokens(strava_athlete_id)
    if existing:
        athlete_id = existing.athlete_id
    else:
        athlete_id = await repo.create_athlete()

    tokens = StravaTokens(
        athlete_id=athlete_id,
        strava_athlete_id=strava_athlete_id,
        access_token=data["access_token"],
        refresh_token=data["refresh_token"],
        expires_at=datetime.fromtimestamp(data["expires_at"], tz=timezone.utc),
    )
    await repo.save_strava_tokens(tokens)

    return RedirectResponse(f"/?athlete_id={athlete_id}")
