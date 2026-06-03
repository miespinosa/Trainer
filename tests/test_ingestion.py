"""Tests for the activity ingestion pipeline."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from backend.domain.athlete_state import AthleteState
from backend.domain.ingestion import StravaActivityDetail, StravaTokens, StravaWebhookEvent
from backend.ingestion import IngestionService


@pytest.fixture
def tokens():
    return StravaTokens(
        athlete_id=uuid4(),
        strava_athlete_id=12345,
        access_token="tok",
        refresh_token="ref",
        expires_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
    )


@pytest.fixture
def activity_detail():
    return StravaActivityDetail(
        id=99999,
        name="Morning Ride",
        type="Ride",
        start_date=datetime(2025, 3, 15, 8, 0, tzinfo=timezone.utc),
        moving_time=3600,
        elapsed_time=3900,
        distance=30000,
        weighted_average_watts=220.0,
        device_watts=True,
    )


@pytest.fixture
def create_event():
    return StravaWebhookEvent(
        object_type="activity",
        object_id=99999,
        aspect_type="create",
        owner_id=12345,
        subscription_id=1,
        event_time=1700000000,
    )


class TestIngestionService:
    @pytest.mark.asyncio
    async def test_skips_non_activity_events(self, tokens):
        repo = AsyncMock()
        strava = AsyncMock()
        service = IngestionService(repo, strava)

        event = StravaWebhookEvent(
            object_type="athlete", object_id=1, aspect_type="update",
            owner_id=12345, subscription_id=1, event_time=1700000000,
        )
        result = await service.handle_webhook(event)
        assert result is None
        repo.get_strava_tokens.assert_not_called()

    @pytest.mark.asyncio
    async def test_skips_unknown_athlete(self, create_event):
        repo = AsyncMock()
        repo.get_strava_tokens.return_value = None
        strava = AsyncMock()
        service = IngestionService(repo, strava)

        result = await service.handle_webhook(create_event)
        assert result is None

    @pytest.mark.asyncio
    async def test_full_pipeline_with_power(self, create_event, tokens, activity_detail):
        repo = AsyncMock()
        repo.get_strava_tokens.return_value = tokens
        repo.get_athlete_ftp.return_value = 250.0
        repo.get_latest_state.return_value = None
        strava = AsyncMock()
        strava.refresh_token_if_expired.return_value = tokens
        strava.get_activity.return_value = activity_detail
        strava.get_power_stream.return_value = [220] * 3600

        service = IngestionService(repo, strava)
        result = await service.handle_webhook(create_event)

        assert result is not None
        assert result.athlete_id == tokens.athlete_id
        assert result.ctl > 0
        assert result.atl > 0
        repo.save_activity.assert_called_once()
        repo.save_state.assert_called_once()

    @pytest.mark.asyncio
    async def test_fallback_tss_no_power(self, create_event, tokens):
        detail = StravaActivityDetail(
            id=99999, name="Easy Ride", type="Ride",
            start_date=datetime(2025, 3, 15, 8, 0, tzinfo=timezone.utc),
            moving_time=7200, elapsed_time=7500, distance=50000,
            device_watts=False,
        )
        repo = AsyncMock()
        repo.get_strava_tokens.return_value = tokens
        repo.get_athlete_ftp.return_value = None
        repo.get_latest_state.return_value = None
        strava = AsyncMock()
        strava.refresh_token_if_expired.return_value = tokens
        strava.get_activity.return_value = detail

        service = IngestionService(repo, strava)
        result = await service.handle_webhook(create_event)

        assert result is not None
        # 2 hours × 50 TSS/hour = 100 TSS heuristic
        saved_activity = repo.save_activity.call_args[0][0]
        assert abs(saved_activity.tss - 100.0) < 0.01

    @pytest.mark.asyncio
    async def test_updates_existing_state(self, create_event, tokens, activity_detail):
        existing = AthleteState(
            athlete_id=tokens.athlete_id,
            date=activity_detail.start_date.date(),
            ctl=30.0, atl=50.0, tsb=-20.0, readiness_score=40.0,
        )
        repo = AsyncMock()
        repo.get_strava_tokens.return_value = tokens
        repo.get_athlete_ftp.return_value = 250.0
        repo.get_latest_state.return_value = existing
        strava = AsyncMock()
        strava.refresh_token_if_expired.return_value = tokens
        strava.get_activity.return_value = activity_detail
        strava.get_power_stream.return_value = None

        service = IngestionService(repo, strava)
        result = await service.handle_webhook(create_event)

        assert result is not None
        assert result.ctl > existing.ctl  # load added
