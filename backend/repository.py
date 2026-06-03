"""Async PostgreSQL repository for athlete state persistence."""

from datetime import date
from uuid import UUID

import asyncpg

from backend.domain.athlete_state import Activity, AthleteState
from backend.domain.ingestion import StravaTokens


class AthleteStateRepository:
    """Handles persistence of athlete state and activities."""

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def get_latest_state(self, athlete_id: UUID) -> AthleteState | None:
        """Fetch the most recent state for an athlete."""
        row = await self._pool.fetchrow(
            "SELECT athlete_id, date, ctl, atl, tsb, readiness_score "
            "FROM athlete_states WHERE athlete_id = $1 ORDER BY date DESC LIMIT 1",
            athlete_id,
        )
        if not row:
            return None
        return AthleteState(**dict(row))

    async def save_state(self, state: AthleteState) -> None:
        """Upsert athlete state for a given date."""
        await self._pool.execute(
            "INSERT INTO athlete_states (athlete_id, date, ctl, atl, tsb, readiness_score) "
            "VALUES ($1, $2, $3, $4, $5, $6) "
            "ON CONFLICT (athlete_id, date) DO UPDATE SET "
            "ctl = EXCLUDED.ctl, atl = EXCLUDED.atl, tsb = EXCLUDED.tsb, "
            "readiness_score = EXCLUDED.readiness_score",
            state.athlete_id,
            state.date,
            state.ctl,
            state.atl,
            state.tsb,
            state.readiness_score,
        )

    async def save_activity(self, activity: Activity) -> None:
        """Persist a training activity. Idempotent on strava_activity_id."""
        await self._pool.execute(
            "INSERT INTO activities (athlete_id, date, tss, strava_activity_id, name, "
            "activity_type, duration_seconds, normalized_power, average_power) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9) "
            "ON CONFLICT (strava_activity_id) DO NOTHING",
            activity.athlete_id,
            activity.date,
            activity.tss,
            activity.strava_activity_id,
            activity.name,
            activity.activity_type,
            activity.duration_seconds,
            activity.normalized_power,
            activity.average_power,
        )

    async def get_state_by_date(self, athlete_id: UUID, target_date: date) -> AthleteState | None:
        """Fetch state for a specific date."""
        row = await self._pool.fetchrow(
            "SELECT athlete_id, date, ctl, atl, tsb, readiness_score "
            "FROM athlete_states WHERE athlete_id = $1 AND date = $2",
            athlete_id,
            target_date,
        )
        if not row:
            return None
        return AthleteState(**dict(row))

    async def get_strava_tokens(self, strava_athlete_id: int) -> StravaTokens | None:
        """Look up tokens by Strava athlete ID."""
        row = await self._pool.fetchrow(
            "SELECT athlete_id, strava_athlete_id, access_token, refresh_token, expires_at "
            "FROM strava_tokens WHERE strava_athlete_id = $1",
            strava_athlete_id,
        )
        if not row:
            return None
        return StravaTokens(**dict(row))

    async def save_strava_tokens(self, tokens: StravaTokens) -> None:
        """Upsert Strava tokens."""
        await self._pool.execute(
            "INSERT INTO strava_tokens (athlete_id, strava_athlete_id, access_token, "
            "refresh_token, expires_at) VALUES ($1, $2, $3, $4, $5) "
            "ON CONFLICT (athlete_id) DO UPDATE SET "
            "access_token = EXCLUDED.access_token, refresh_token = EXCLUDED.refresh_token, "
            "expires_at = EXCLUDED.expires_at",
            tokens.athlete_id,
            tokens.strava_athlete_id,
            tokens.access_token,
            tokens.refresh_token,
            tokens.expires_at,
        )

    async def get_athlete_ftp(self, athlete_id: UUID) -> float | None:
        """Get latest FTP for an athlete."""
        row = await self._pool.fetchrow(
            "SELECT ftp FROM athlete_inputs WHERE athlete_id = $1 ORDER BY date DESC LIMIT 1",
            athlete_id,
        )
        return float(row["ftp"]) if row else None

    async def get_recent_states(self, athlete_id: UUID, days: int = 14) -> list[AthleteState]:
        """Fetch recent state history ordered by date ascending."""
        rows = await self._pool.fetch(
            "SELECT athlete_id, date, ctl, atl, tsb, readiness_score "
            "FROM athlete_states WHERE athlete_id = $1 "
            "AND date >= CURRENT_DATE - $2::int ORDER BY date ASC",
            athlete_id,
            days,
        )
        return [AthleteState(**dict(r)) for r in rows]

    async def get_recent_sleep_scores(self, athlete_id: UUID, days: int = 3) -> list[float]:
        """Fetch recent sleep scores."""
        rows = await self._pool.fetch(
            "SELECT sleep_score FROM athlete_inputs WHERE athlete_id = $1 "
            "AND date >= CURRENT_DATE - $2::int ORDER BY date DESC",
            athlete_id,
            days,
        )
        return [float(r["sleep_score"]) for r in rows]

    async def create_athlete(self) -> UUID:
        """Create a new athlete and return their ID."""
        row = await self._pool.fetchrow("INSERT INTO athletes DEFAULT VALUES RETURNING id")
        return row["id"]
