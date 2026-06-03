"""Coaching insights generation — transforms assessments into actionable guidance."""

from backend.domain.athlete_state import AthleteState
from backend.domain.coaching import CoachingInsights, Insight, InsightCategory, InsightPriority
from backend.domain.fatigue import FatigueAssessment, FatigueLevel, Recommendation
from backend.domain.patterns import PatternAssessment, PatternType, TrainingPhase

_FATIGUE_SUMMARY: dict[FatigueLevel, str] = {
    FatigueLevel.LOW: "You're recovering well. Good to train.",
    FatigueLevel.MODERATE: "Fatigue is building. Consider an easier session.",
    FatigueLevel.HIGH: "High fatigue detected. Rest recommended.",
    FatigueLevel.CRITICAL: "Critical fatigue — take a rest day.",
}

_FATIGUE_PRIORITY: dict[FatigueLevel, InsightPriority] = {
    FatigueLevel.LOW: InsightPriority.INFO,
    FatigueLevel.MODERATE: InsightPriority.WARNING,
    FatigueLevel.HIGH: InsightPriority.ALERT,
    FatigueLevel.CRITICAL: InsightPriority.ALERT,
}

_SIGNAL_MESSAGES: dict[str, str] = {
    "deep_negative_tsb": "Your fatigue balance is deeply negative ({detail}). Accumulated stress is high.",
    "acute_load_spike": "Today's session was significantly harder than your recent average.",
    "chronic_ramp_rate": "Training load is ramping faster than recommended ({detail}).",
    "low_readiness_trend": "Your readiness has been low for multiple days. Recovery is lagging.",
    "poor_sleep_pattern": "Sleep quality has been poor recently, impairing recovery.",
}

_PATTERN_MESSAGES: dict[PatternType, tuple[InsightPriority, str]] = {
    PatternType.FITNESS_BUILDING: (InsightPriority.INFO, "Fitness is trending upward. Consistent work is paying off."),
    PatternType.FITNESS_PLATEAU: (InsightPriority.INFO, "Fitness has plateaued. Consider progressive overload."),
    PatternType.DETRAINING: (InsightPriority.WARNING, "Fitness is declining. Increase training stimulus."),
    PatternType.OVERREACHING: (InsightPriority.WARNING, "You're in an overreaching phase. Monitor closely."),
    PatternType.FRESHENING: (InsightPriority.INFO, "You're freshening up — form is building."),
}


def _derive_suggested_action(recommendation: Recommendation, phase: TrainingPhase) -> str:
    if recommendation == Recommendation.REST:
        return "Take a rest day or very easy recovery spin."
    if recommendation == Recommendation.REDUCE:
        return "Reduce intensity or volume today."
    # proceed
    if phase == TrainingPhase.BUILDING:
        return "Continue current training progression."
    if phase == TrainingPhase.TAPERING:
        return "Maintain easy volume. You're building form."
    return "Train as planned."


def generate_insights(
    fatigue: FatigueAssessment,
    patterns: PatternAssessment,
    state: AthleteState,
) -> CoachingInsights:
    """Generate coaching insights from fatigue and pattern assessments."""
    insights: list[Insight] = []

    # Fatigue signal insights
    for signal in fatigue.signals:
        msg_template = _SIGNAL_MESSAGES.get(signal.name, signal.detail)
        msg = msg_template.format(detail=signal.detail)
        insights.append(Insight(
            category=InsightCategory.FATIGUE,
            priority=_FATIGUE_PRIORITY[fatigue.fatigue_level],
            message=msg,
            source=signal.name,
        ))

    # Pattern insights
    for p in patterns.patterns:
        priority, msg = _PATTERN_MESSAGES[p.pattern]
        insights.append(Insight(
            category=InsightCategory.PATTERN,
            priority=priority,
            message=msg,
            source=p.pattern.value,
        ))

    # Readiness insight
    if state.readiness_score > 70:
        insights.append(Insight(
            category=InsightCategory.READINESS,
            priority=InsightPriority.INFO,
            message="High readiness. Good day for a hard session.",
            source="readiness_score",
        ))
    elif state.readiness_score < 30:
        insights.append(Insight(
            category=InsightCategory.READINESS,
            priority=InsightPriority.ALERT,
            message="Low readiness. Prioritize recovery.",
            source="readiness_score",
        ))

    summary = _FATIGUE_SUMMARY[fatigue.fatigue_level]
    action = _derive_suggested_action(fatigue.recommendation, patterns.training_phase)

    return CoachingInsights(summary=summary, insights=insights, suggested_action=action)
