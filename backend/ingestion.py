"""Activity ingestion pipeline: webhook → fetch → TSS → persist → update state."""

from datetime import timezone

from backend.domain.athlete_state import Activity, AthleteState
from backend.domain.ingestion import StravaActivityDetail, StravaTokens, StravaWebhookEvent
from backend.engine import update_state
from backend.repository import AthleteStateRepository
from backend.strava_client import StravaClient
from backend.tss import calculate_tss


class IngestionService:
    """Orchestrates the full activity ingestion pipeline."""

    def __init__(self, repo: AthleteStateRepository, strava: StravaClient) -> None:
        self._repo = repo
        self._strava = strava

    async def handle_webhook(self, event: StravaWebhookEvent) -> AthleteState | None:
        """Process a Strava webhook event. Returns new state or None if skipped."""
        if event.object_type != "activity" or event.aspect_type != "create":
            return None

        tokens = await self._repo.get_strava_tokens(event.owner_id)
        if tokens is None:
            return None

        # Refresh token if needed
        tokens = await self._strava.refresh_token_if_expired(tokens)
        await self._repo.save_strava_tokens(tokens)

        # Fetch activity detail
        detail = await self._strava.get_activity(tokens.access_token, event.object_id)

        # Fetch power stream if power meter present
        power_stream = None
        if detail.device_watts:
            power_stream = await self._strava.get_power_stream(tokens.access_token, event.object_id)

        # Get athlete FTP
        ftp = await self._repo.get_athlete_ftp(tokens.athlete_id)

        # Calculate TSS
        tss = calculate_tss(
            duration_seconds=detail.moving_time,
            ftp=ftp,
            weighted_average_watts=detail.weighted_average_watts,
            power_stream=power_stream,
        )

        # Build activity
        activity = Activity(
            athlete_id=tokens.athlete_id,
            date=detail.start_date.astimezone(timezone.utc).date(),
            tss=round(tss, 2),
            strava_activity_id=detail.id,
            name=detail.name,
            activity_type=detail.type,
            duration_seconds=detail.moving_time,
            normalized_power=detail.weighted_average_watts,
            average_power=detail.average_watts,
        )

        # Persist (idempotent)
        await self._repo.save_activity(activity)

        # Update athlete state
        current = await self._repo.get_latest_state(tokens.athlete_id)
        if not current:
            current = AthleteState(athlete_id=tokens.athlete_id, date=activity.date)

        new_state = update_state(current, activity)
        await self._repo.save_state(new_state)
        return new_state
