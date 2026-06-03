"""Tests for fatigue detection engine."""

from datetime import date, timedelta
from uuid import uuid4

from backend.domain.athlete_state import AthleteState
from backend.domain.fatigue import FatigueLevel, Recommendation
from backend.fatigue import assess_fatigue


def _state(ctl=40, atl=50, tsb=-10, readiness=50, day_offset=0):
    return AthleteState(
        athlete_id=uuid4(),
        date=date(2025, 3, 15) + timedelta(days=day_offset),
        ctl=ctl, atl=atl, tsb=tsb, readiness_score=readiness,
    )


class TestDeepNegativeTSB:
    def test_tsb_minus_25_moderate(self):
        current = _state(tsb=-25)
        result = assess_fatigue(current, [current])
        assert result.fatigue_level >= FatigueLevel.MODERATE

    def test_tsb_minus_35_high(self):
        current = _state(tsb=-35)
        result = assess_fatigue(current, [current])
        assert result.fatigue_level >= FatigueLevel.HIGH


class TestAcuteLoadSpike:
    def test_tss_1_6x_atl_moderate(self):
        current = _state(atl=50, tsb=0)
        result = assess_fatigue(current, [current], activity_tss=80, atl_before_activity=50)
        assert result.fatigue_level >= FatigueLevel.MODERATE

    def test_tss_3x_atl_high(self):
        current = _state(tsb=0)
        result = assess_fatigue(current, [current], activity_tss=150, atl_before_activity=50)
        assert result.fatigue_level >= FatigueLevel.HIGH


class TestRampRate:
    def test_ctl_increase_8_moderate(self):
        current = _state(ctl=48, tsb=0)
        result = assess_fatigue(current, [current], ctl_7_days_ago=40)
        assert result.fatigue_level >= FatigueLevel.MODERATE

    def test_ctl_increase_12_high(self):
        current = _state(ctl=52, tsb=0)
        result = assess_fatigue(current, [current], ctl_7_days_ago=40)
        assert result.fatigue_level >= FatigueLevel.HIGH


class TestLowReadinessTrend:
    def test_3_days_below_35_high(self):
        aid = uuid4()
        states = [
            AthleteState(athlete_id=aid, date=date(2025, 3, i), ctl=40, atl=60, tsb=-20, readiness_score=30)
            for i in range(13, 16)
        ]
        current = states[-1]
        result = assess_fatigue(current, states)
        assert result.fatigue_level >= FatigueLevel.HIGH


class TestCritical:
    def test_multiple_high_signals_critical(self):
        # TSB < -30 (high) + readiness < 35 for 3 days (high) → critical
        aid = uuid4()
        states = [
            AthleteState(athlete_id=aid, date=date(2025, 3, i), ctl=60, atl=95, tsb=-35, readiness_score=25)
            for i in range(13, 16)
        ]
        current = states[-1]
        result = assess_fatigue(current, states)
        assert result.fatigue_level == FatigueLevel.CRITICAL


class TestHealthyAthlete:
    def test_positive_tsb_normal_readiness_low(self):
        current = _state(ctl=50, atl=40, tsb=10, readiness=65)
        result = assess_fatigue(current, [current])
        assert result.fatigue_level == FatigueLevel.LOW
        assert result.recommendation == Recommendation.PROCEED


class TestRecommendation:
    def test_low_proceed(self):
        current = _state(tsb=5)
        result = assess_fatigue(current, [current])
        assert result.recommendation == Recommendation.PROCEED

    def test_moderate_reduce(self):
        current = _state(tsb=-25)
        result = assess_fatigue(current, [current])
        assert result.recommendation == Recommendation.REDUCE

    def test_high_rest(self):
        current = _state(tsb=-35)
        result = assess_fatigue(current, [current])
        assert result.recommendation == Recommendation.REST


class TestDeterminism:
    def test_same_inputs_same_output(self):
        current = _state(tsb=-25, readiness=40)
        r1 = assess_fatigue(current, [current], activity_tss=80, atl_before_activity=50)
        r2 = assess_fatigue(current, [current], activity_tss=80, atl_before_activity=50)
        assert r1 == r2


class TestPoorSleep:
    def test_avg_below_40_moderate(self):
        current = _state(tsb=0)
        result = assess_fatigue(current, [current], recent_sleep_scores=[30, 35, 38])
        assert result.fatigue_level >= FatigueLevel.MODERATE
