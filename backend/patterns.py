"""Physiological pattern detection engine — identifies longitudinal trends."""

from backend.domain.athlete_state import AthleteState
from backend.domain.patterns import (
    DetectedPattern,
    PatternAssessment,
    PatternType,
    TrainingPhase,
)

_PATTERN_TO_PHASE: dict[PatternType, TrainingPhase] = {
    PatternType.FITNESS_BUILDING: TrainingPhase.BUILDING,
    PatternType.FITNESS_PLATEAU: TrainingPhase.MAINTAINING,
    PatternType.DETRAINING: TrainingPhase.DETRAINING,
    PatternType.OVERREACHING: TrainingPhase.OVERREACHING,
    PatternType.FRESHENING: TrainingPhase.TAPERING,
}


def _linear_regression(values: list[float]) -> tuple[float, float]:
    """Return (slope, r_squared) for values indexed 0..n-1."""
    n = len(values)
    if n < 2:
        return 0.0, 0.0
    x_mean = (n - 1) / 2
    y_mean = sum(values) / n
    ss_xy = sum((i - x_mean) * (v - y_mean) for i, v in enumerate(values))
    ss_xx = sum((i - x_mean) ** 2 for i in range(n))
    ss_yy = sum((v - y_mean) ** 2 for v in values)
    if ss_xx == 0 or ss_yy == 0:
        return 0.0, 1.0 if ss_yy == 0 else 0.0
    slope = ss_xy / ss_xx
    r_squared = (ss_xy**2) / (ss_xx * ss_yy)
    return slope, r_squared


def _check_fitness_building(ctl_values: list[float]) -> DetectedPattern | None:
    if len(ctl_values) < 14:
        return None
    slope, r2 = _linear_regression(ctl_values)
    total_change = ctl_values[-1] - ctl_values[0]
    if slope > 0 and total_change >= 2 and r2 > 0.7:
        return DetectedPattern(
            pattern=PatternType.FITNESS_BUILDING,
            confidence=r2,
            detail=f"CTL +{total_change:.1f} over {len(ctl_values)}d (R²={r2:.2f})",
        )
    return None


def _check_fitness_plateau(ctl_values: list[float]) -> DetectedPattern | None:
    if len(ctl_values) < 14:
        return None
    total_change = abs(ctl_values[-1] - ctl_values[0])
    if total_change < 2:
        variance = sum((v - ctl_values[0]) ** 2 for v in ctl_values) / len(ctl_values)
        confidence = max(0.5, 1.0 - variance / 10)
        return DetectedPattern(
            pattern=PatternType.FITNESS_PLATEAU,
            confidence=min(confidence, 1.0),
            detail=f"CTL change={total_change:.1f} over {len(ctl_values)}d",
        )
    return None


def _check_detraining(ctl_values: list[float]) -> DetectedPattern | None:
    if len(ctl_values) < 14:
        return None
    drop = ctl_values[0] - ctl_values[-1]
    if drop > 5:
        confidence = min(1.0, drop / 15)
        return DetectedPattern(
            pattern=PatternType.DETRAINING,
            confidence=confidence,
            detail=f"CTL -{drop:.1f} over {len(ctl_values)}d",
        )
    return None


def _check_overreaching(states: list[AthleteState]) -> DetectedPattern | None:
    if len(states) < 7:
        return None
    last_7 = states[-7:]
    ctl_rising = last_7[-1].ctl > last_7[0].ctl
    tsb_negative = all(s.tsb < -20 for s in last_7)
    if ctl_rising and tsb_negative:
        days_negative = sum(1 for s in states if s.tsb < -20)
        confidence = min(1.0, days_negative / 14)
        return DetectedPattern(
            pattern=PatternType.OVERREACHING,
            confidence=confidence,
            detail=f"CTL rising with TSB<-20 for {days_negative}d",
        )
    return None


def _check_freshening(tsb_values: list[float]) -> DetectedPattern | None:
    if len(tsb_values) < 7:
        return None
    last_7 = tsb_values[-7:]
    slope, _ = _linear_regression(last_7)
    if slope > 0 and last_7[0] < 0:
        confidence = min(1.0, slope * 3)
        return DetectedPattern(
            pattern=PatternType.FRESHENING,
            confidence=max(0.3, confidence),
            detail=f"TSB rising from {last_7[0]:.1f} to {last_7[-1]:.1f}",
        )
    return None


def detect_patterns(states: list[AthleteState]) -> PatternAssessment:
    """Analyze athlete state history and detect physiological patterns."""
    if len(states) < 7:
        return PatternAssessment(patterns=[], training_phase=TrainingPhase.UNKNOWN)

    ctl_values = [s.ctl for s in states]
    tsb_values = [s.tsb for s in states]

    patterns: list[DetectedPattern] = []

    p = _check_fitness_building(ctl_values)
    if p:
        patterns.append(p)

    p = _check_fitness_plateau(ctl_values)
    if p:
        patterns.append(p)

    p = _check_detraining(ctl_values)
    if p:
        patterns.append(p)

    p = _check_overreaching(states)
    if p:
        patterns.append(p)

    p = _check_freshening(tsb_values)
    if p:
        patterns.append(p)

    # Phase from highest confidence pattern
    if patterns:
        dominant = max(patterns, key=lambda x: x.confidence)
        phase = _PATTERN_TO_PHASE[dominant.pattern]
    else:
        phase = TrainingPhase.UNKNOWN

    return PatternAssessment(patterns=patterns, training_phase=phase)
