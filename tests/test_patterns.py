"""Tests for physiological pattern detection engine."""

from datetime import date, timedelta
from uuid import uuid4

from backend.domain.athlete_state import AthleteState
from backend.domain.patterns import PatternType, TrainingPhase
from backend.patterns import detect_patterns


def _states(ctl_values: list[float], tsb_values: list[float] | None = None):
    """Build state history from CTL values."""
    aid = uuid4()
    if tsb_values is None:
        tsb_values = [0.0] * len(ctl_values)
    return [
        AthleteState(
            athlete_id=aid,
            date=date(2025, 1, 1) + timedelta(days=i),
            ctl=ctl, atl=ctl + 10, tsb=tsb,
            readiness_score=50,
        )
        for i, (ctl, tsb) in enumerate(zip(ctl_values, tsb_values))
    ]


class TestFitnessBuilding:
    def test_steady_increase_14_days(self):
        # Linear increase from 30 to 44 over 14 days
        ctls = [30 + i for i in range(14)]
        result = detect_patterns(_states(ctls))
        types = [p.pattern for p in result.patterns]
        assert PatternType.FITNESS_BUILDING in types
        assert result.training_phase == TrainingPhase.BUILDING


class TestFitnessPlateau:
    def test_flat_ctl_14_days(self):
        ctls = [50.0] * 14
        result = detect_patterns(_states(ctls))
        types = [p.pattern for p in result.patterns]
        assert PatternType.FITNESS_PLATEAU in types
        assert result.training_phase == TrainingPhase.MAINTAINING


class TestDetraining:
    def test_ctl_drop_over_14_days(self):
        ctls = [60 - i * 0.5 for i in range(14)]  # 60 → 53.5, drop=6.5
        result = detect_patterns(_states(ctls))
        types = [p.pattern for p in result.patterns]
        assert PatternType.DETRAINING in types
        assert result.training_phase == TrainingPhase.DETRAINING


class TestOverreaching:
    def test_rising_ctl_with_negative_tsb(self):
        ctls = [40 + i * 0.5 for i in range(14)]
        tsbs = [-25.0] * 14
        result = detect_patterns(_states(ctls, tsbs))
        types = [p.pattern for p in result.patterns]
        assert PatternType.OVERREACHING in types


class TestFreshening:
    def test_tsb_rising_from_negative(self):
        ctls = [50.0] * 14
        tsbs = [-20 + i * 2 for i in range(14)]  # -20 → +6
        result = detect_patterns(_states(ctls, tsbs))
        types = [p.pattern for p in result.patterns]
        assert PatternType.FRESHENING in types


class TestTrainingPhase:
    def test_dominant_pattern_determines_phase(self):
        # Strong building signal
        ctls = [30 + i * 1.5 for i in range(14)]
        result = detect_patterns(_states(ctls))
        assert result.training_phase == TrainingPhase.BUILDING


class TestInsufficientData:
    def test_less_than_7_days_unknown(self):
        ctls = [40, 41, 42, 43, 44, 45]
        result = detect_patterns(_states(ctls))
        assert result.patterns == []
        assert result.training_phase == TrainingPhase.UNKNOWN


class TestDeterminism:
    def test_same_inputs_same_output(self):
        ctls = [30 + i for i in range(14)]
        states = _states(ctls)
        r1 = detect_patterns(states)
        r2 = detect_patterns(states)
        assert r1 == r2
