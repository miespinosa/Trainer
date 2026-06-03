"""Tests for coaching insights generation engine."""

from datetime import date
from uuid import uuid4

from backend.coaching import generate_insights
from backend.domain.athlete_state import AthleteState
from backend.domain.coaching import InsightCategory, InsightPriority
from backend.domain.fatigue import (
    FatigueAssessment,
    FatigueLevel,
    FatigueSignal,
    Recommendation,
    Severity,
)
from backend.domain.patterns import (
    DetectedPattern,
    PatternAssessment,
    PatternType,
    TrainingPhase,
)


def _state(readiness=50):
    return AthleteState(
        athlete_id=uuid4(), date=date(2025, 3, 15),
        ctl=40, atl=50, tsb=-10, readiness_score=readiness,
    )


def _low_fatigue():
    return FatigueAssessment(
        fatigue_level=FatigueLevel.LOW, signals=[], recommendation=Recommendation.PROCEED
    )


def _high_fatigue():
    return FatigueAssessment(
        fatigue_level=FatigueLevel.HIGH,
        signals=[FatigueSignal(name="deep_negative_tsb", severity=Severity.HIGH, detail="TSB=-35")],
        recommendation=Recommendation.REST,
    )


def _building_pattern():
    return PatternAssessment(
        patterns=[DetectedPattern(pattern=PatternType.FITNESS_BUILDING, confidence=0.9, detail="CTL +10")],
        training_phase=TrainingPhase.BUILDING,
    )


def _empty_pattern():
    return PatternAssessment(patterns=[], training_phase=TrainingPhase.UNKNOWN)


class TestLowFatigueBuilding:
    def test_positive_encouraging(self):
        result = generate_insights(_low_fatigue(), _building_pattern(), _state())
        assert "recovering well" in result.summary.lower() or "good to train" in result.summary.lower()
        assert "Continue current training" in result.suggested_action
        pattern_insights = [i for i in result.insights if i.category == InsightCategory.PATTERN]
        assert any("trending upward" in i.message for i in pattern_insights)


class TestHighFatigue:
    def test_alert_priority_rest(self):
        result = generate_insights(_high_fatigue(), _empty_pattern(), _state())
        assert "rest" in result.summary.lower() or "High fatigue" in result.summary
        assert result.suggested_action == "Take a rest day or very easy recovery spin."
        fatigue_insights = [i for i in result.insights if i.category == InsightCategory.FATIGUE]
        assert all(i.priority == InsightPriority.ALERT for i in fatigue_insights)


class TestSignalMapping:
    def test_each_signal_produces_insight(self):
        signals = [
            FatigueSignal(name="deep_negative_tsb", severity=Severity.HIGH, detail="TSB=-30"),
            FatigueSignal(name="acute_load_spike", severity=Severity.MODERATE, detail="ratio=1.8"),
        ]
        fatigue = FatigueAssessment(
            fatigue_level=FatigueLevel.HIGH, signals=signals, recommendation=Recommendation.REST
        )
        result = generate_insights(fatigue, _empty_pattern(), _state())
        sources = [i.source for i in result.insights]
        assert "deep_negative_tsb" in sources
        assert "acute_load_spike" in sources


class TestPatternMapping:
    def test_each_pattern_produces_insight(self):
        patterns = PatternAssessment(
            patterns=[
                DetectedPattern(pattern=PatternType.DETRAINING, confidence=0.8, detail="CTL -7"),
                DetectedPattern(pattern=PatternType.FRESHENING, confidence=0.6, detail="TSB rising"),
            ],
            training_phase=TrainingPhase.DETRAINING,
        )
        result = generate_insights(_low_fatigue(), patterns, _state())
        sources = [i.source for i in result.insights]
        assert "detraining" in sources
        assert "freshening" in sources


class TestSuggestedAction:
    def test_reduce_recommendation(self):
        fatigue = FatigueAssessment(
            fatigue_level=FatigueLevel.MODERATE,
            signals=[FatigueSignal(name="deep_negative_tsb", severity=Severity.MODERATE, detail="TSB=-22")],
            recommendation=Recommendation.REDUCE,
        )
        result = generate_insights(fatigue, _empty_pattern(), _state())
        assert "Reduce" in result.suggested_action

    def test_proceed_tapering(self):
        patterns = PatternAssessment(
            patterns=[DetectedPattern(pattern=PatternType.FRESHENING, confidence=0.8, detail="")],
            training_phase=TrainingPhase.TAPERING,
        )
        result = generate_insights(_low_fatigue(), patterns, _state())
        assert "form" in result.suggested_action.lower()


class TestDeterminism:
    def test_same_inputs_same_output(self):
        state = _state()
        r1 = generate_insights(_high_fatigue(), _building_pattern(), state)
        r2 = generate_insights(_high_fatigue(), _building_pattern(), state)
        assert r1 == r2


class TestEmptyInputs:
    def test_no_signals_no_patterns_minimal(self):
        result = generate_insights(_low_fatigue(), _empty_pattern(), _state())
        assert result.summary != ""
        assert result.suggested_action == "Train as planned."


class TestReadinessInsight:
    def test_high_readiness(self):
        result = generate_insights(_low_fatigue(), _empty_pattern(), _state(readiness=80))
        readiness_insights = [i for i in result.insights if i.category == InsightCategory.READINESS]
        assert len(readiness_insights) == 1
        assert readiness_insights[0].priority == InsightPriority.INFO

    def test_low_readiness(self):
        result = generate_insights(_low_fatigue(), _empty_pattern(), _state(readiness=20))
        readiness_insights = [i for i in result.insights if i.category == InsightCategory.READINESS]
        assert len(readiness_insights) == 1
        assert readiness_insights[0].priority == InsightPriority.ALERT
