"""Athlete state API router."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from backend.domain.athlete_state import Activity, AthleteInputs, AthleteState
from backend.engine import update_state
from backend.repository import AthleteStateRepository

router = APIRouter(prefix="/api/v1/athletes", tags=["Athlete State"])


async def get_repository() -> AthleteStateRepository:
    """Dependency placeholder — overridden at app startup."""
    raise NotImplementedError


@router.post("/{athlete_id}/activities", response_model=AthleteState, status_code=201)
async def ingest_activity(
    athlete_id: UUID,
    activity: Activity,
    inputs: AthleteInputs | None = None,
    repo: AthleteStateRepository = Depends(get_repository),
) -> AthleteState:
    """Ingest a training activity and recalculate athlete state."""
    if activity.athlete_id != athlete_id:
        raise HTTPException(status_code=400, detail="athlete_id mismatch")

    current = await repo.get_latest_state(athlete_id)
    if not current:
        current = AthleteState(athlete_id=athlete_id, date=activity.date)

    new_state = update_state(current, activity, inputs)
    await repo.save_activity(activity)
    await repo.save_state(new_state)
    return new_state


@router.get("/{athlete_id}/state", response_model=AthleteState)
async def get_current_state(
    athlete_id: UUID,
    repo: AthleteStateRepository = Depends(get_repository),
) -> AthleteState:
    """Get the latest athlete state."""
    state = await repo.get_latest_state(athlete_id)
    if not state:
        raise HTTPException(status_code=404, detail="No state found for athlete")
    return state


@router.get("/{athlete_id}/state/{target_date}", response_model=AthleteState)
async def get_state_by_date(
    athlete_id: UUID,
    target_date: date,
    repo: AthleteStateRepository = Depends(get_repository),
) -> AthleteState:
    """Get athlete state for a specific date."""
    state = await repo.get_state_by_date(athlete_id, target_date)
    if not state:
        raise HTTPException(status_code=404, detail="No state found for date")
    return state
