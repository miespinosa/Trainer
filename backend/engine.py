"""Athlete state calculation engine using exponential decay."""

import math

from backend.domain.athlete_state import (
    ATL_DECAY_DAYS,
    CTL_DECAY_DAYS,
    Activity,
    AthleteInputs,
    AthleteState,
)


def _exponential_decay(previous: float, new_load: float, decay_days: int) -> float:
    """Apply exponential weighted moving average."""
    decay = math.exp(-1 / decay_days)
    return previous * decay + new_load * (1 - decay)


def calculate_readiness(tsb: float, sleep_score: float | None, hrv: float | None) -> float:
    """Derive readiness from TSB and optional biometrics."""
    base = 50 + tsb * 0.5
    if sleep_score is not None:
        base += (sleep_score - 50) * 0.3
    if hrv is not None:
        base += (hrv - 50) * 0.2
    return max(0.0, min(100.0, base))


def update_state(current: AthleteState, activity: Activity, inputs: AthleteInputs | None = None) -> AthleteState:
    """Recalculate athlete state after a new activity."""
    ctl = _exponential_decay(current.ctl, activity.tss, CTL_DECAY_DAYS)
    atl = _exponential_decay(current.atl, activity.tss, ATL_DECAY_DAYS)
    tsb = ctl - atl

    sleep = inputs.sleep_score if inputs else None
    hrv = inputs.hrv if inputs else None
    readiness = calculate_readiness(tsb, sleep, hrv)

    return AthleteState(
        athlete_id=activity.athlete_id,
        date=activity.date,
        ctl=round(ctl, 2),
        atl=round(atl, 2),
        tsb=round(tsb, 2),
        readiness_score=round(readiness, 2),
        inputs=inputs,
    )
