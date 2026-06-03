"""Fatigue detection engine — evaluates athlete state for overtraining signals."""

from backend.domain.athlete_state import AthleteState
from backend.domain.fatigue import (
    FatigueAssessment,
    FatigueLevel,
    FatigueSignal,
    Recommendation,
    Severity,
)


def _check_deep_negative_tsb(current: AthleteState) -> FatigueSignal | None:
    if current.tsb < -30:
        return FatigueSignal(name="deep_negative_tsb", severity=Severity.HIGH, detail=f"TSB={current.tsb:.1f}")
    if current.tsb < -20:
        return FatigueSignal(name="deep_negative_tsb", severity=Severity.MODERATE, detail=f"TSB={current.tsb:.1f}")
    return None


def _check_acute_load_spike(activity_tss: float, atl_before: float) -> FatigueSignal | None:
    if atl_before <= 0:
        return None
    ratio = activity_tss / atl_before
    if ratio >= 2.0:
        return FatigueSignal(name="acute_load_spike", severity=Severity.HIGH, detail=f"TSS/ATL ratio={ratio:.1f}")
    if ratio >= 1.5:
        return FatigueSignal(name="acute_load_spike", severity=Severity.MODERATE, detail=f"TSS/ATL ratio={ratio:.1f}")
    return None


def _check_ramp_rate(current_ctl: float, ctl_7_days_ago: float) -> FatigueSignal | None:
    increase = current_ctl - ctl_7_days_ago
    if increase > 10:
        return FatigueSignal(name="chronic_ramp_rate", severity=Severity.HIGH, detail=f"CTL +{increase:.1f} in 7d")
    if increase > 7:
        return FatigueSignal(name="chronic_ramp_rate", severity=Severity.MODERATE, detail=f"CTL +{increase:.1f} in 7d")
    return None


def _check_low_readiness_trend(recent_states: list[AthleteState]) -> FatigueSignal | None:
    if len(recent_states) < 3:
        return None
    last_3 = recent_states[-3:]
    if all(s.readiness_score < 35 for s in last_3):
        return FatigueSignal(name="low_readiness_trend", severity=Severity.HIGH, detail="Readiness <35 for 3+ days")
    return None


def _check_poor_sleep(sleep_scores: list[float]) -> FatigueSignal | None:
    if len(sleep_scores) < 3:
        return None
    avg = sum(sleep_scores[-3:]) / 3
    if avg < 40:
        return FatigueSignal(name="poor_sleep_pattern", severity=Severity.MODERATE, detail=f"Avg sleep={avg:.0f}")
    return None


def _derive_level(signals: list[FatigueSignal]) -> FatigueLevel:
    if not signals:
        return FatigueLevel.LOW
    high_count = sum(1 for s in signals if s.severity == Severity.HIGH)
    if high_count >= 2:
        return FatigueLevel.CRITICAL
    if high_count == 1:
        return FatigueLevel.HIGH
    return FatigueLevel.MODERATE


def _derive_recommendation(level: FatigueLevel) -> Recommendation:
    if level == FatigueLevel.LOW:
        return Recommendation.PROCEED
    if level == FatigueLevel.MODERATE:
        return Recommendation.REDUCE
    return Recommendation.REST


def assess_fatigue(
    current: AthleteState,
    recent_states: list[AthleteState],
    activity_tss: float | None = None,
    atl_before_activity: float | None = None,
    ctl_7_days_ago: float | None = None,
    recent_sleep_scores: list[float] | None = None,
) -> FatigueAssessment:
    """Produce a deterministic fatigue assessment from current state and history."""
    signals: list[FatigueSignal] = []

    s = _check_deep_negative_tsb(current)
    if s:
        signals.append(s)

    if activity_tss is not None and atl_before_activity is not None:
        s = _check_acute_load_spike(activity_tss, atl_before_activity)
        if s:
            signals.append(s)

    if ctl_7_days_ago is not None:
        s = _check_ramp_rate(current.ctl, ctl_7_days_ago)
        if s:
            signals.append(s)

    s = _check_low_readiness_trend(recent_states)
    if s:
        signals.append(s)

    if recent_sleep_scores:
        s = _check_poor_sleep(recent_sleep_scores)
        if s:
            signals.append(s)

    level = _derive_level(signals)
    recommendation = _derive_recommendation(level)

    return FatigueAssessment(fatigue_level=level, signals=signals, recommendation=recommendation)
