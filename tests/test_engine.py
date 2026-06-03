"""Tests for the athlete state calculation engine."""

import math
from datetime import date
from uuid import uuid4

from backend.domain.athlete_state import Activity, AthleteInputs, AthleteState
from backend.engine import _exponential_decay, calculate_readiness, update_state


class TestExponentialDecay:
    def test_zero_previous_load(self):
        result = _exponential_decay(0, 100, 42)
        expected = 100 * (1 - math.exp(-1 / 42))
        assert result == expected

    def test_zero_new_load(self):
        result = _exponential_decay(50, 0, 42)
        expected = 50 * math.exp(-1 / 42)
        assert result == expected

    def test_both_zero(self):
        assert _exponential_decay(0, 0, 42) == 0

    def test_decay_7_day_faster_than_42(self):
        prev = 100.0
        r7 = _exponential_decay(prev, 0, 7)
        r42 = _exponential_decay(prev, 0, 42)
        assert r7 < r42  # 7-day decays faster


class TestCalculateReadiness:
    def test_neutral_state(self):
        # TSB=0, no inputs → base 50
        assert calculate_readiness(0, None, None) == 50.0

    def test_positive_tsb_increases_readiness(self):
        assert calculate_readiness(20, None, None) > 50.0

    def test_negative_tsb_decreases_readiness(self):
        assert calculate_readiness(-20, None, None) < 50.0

    def test_poor_sleep_decreases_readiness(self):
        base = calculate_readiness(0, None, None)
        with_poor_sleep = calculate_readiness(0, 20, None)
        assert with_poor_sleep < base

    def test_good_sleep_increases_readiness(self):
        base = calculate_readiness(0, None, None)
        with_good_sleep = calculate_readiness(0, 80, None)
        assert with_good_sleep > base

    def test_clamped_to_0_100(self):
        assert calculate_readiness(-200, 0, 0) == 0.0
        assert calculate_readiness(200, 100, 200) == 100.0


class TestUpdateState:
    def _make_state(self, ctl=0, atl=0):
        aid = uuid4()
        return AthleteState(athlete_id=aid, date=date(2025, 1, 1), ctl=ctl, atl=atl, tsb=ctl - atl)

    def _make_activity(self, athlete_id, tss, d=date(2025, 1, 2)):
        return Activity(athlete_id=athlete_id, date=d, tss=tss)

    def test_first_activity_from_zero(self):
        state = self._make_state()
        activity = self._make_activity(state.athlete_id, 80)
        new = update_state(state, activity)

        assert new.ctl > 0
        assert new.atl > 0
        assert new.atl > new.ctl  # ATL reacts faster
        assert new.tsb < 0  # freshly loaded

    def test_rest_day_tss_zero(self):
        state = self._make_state(ctl=50, atl=80)
        activity = self._make_activity(state.athlete_id, 0)
        new = update_state(state, activity)

        assert new.ctl < 50  # decays
        assert new.atl < 80  # decays
        assert new.tsb > state.tsb  # recovering

    def test_sequential_activities_accumulate_load(self):
        state = self._make_state()
        aid = state.athlete_id

        for day in range(1, 8):
            activity = self._make_activity(aid, 60, date(2025, 1, 1 + day))
            state = update_state(state, activity)

        assert state.ctl > 0
        assert state.atl > state.ctl  # week of load → ATL dominates

    def test_with_inputs(self):
        state = self._make_state()
        activity = self._make_activity(state.athlete_id, 50)
        inputs = AthleteInputs(ftp=250, sleep_score=90, hrv=65, weight=72)
        new = update_state(state, activity, inputs)

        assert new.inputs == inputs
        # Good sleep + decent HRV should boost readiness vs no inputs
        no_inputs = update_state(state, activity, None)
        assert new.readiness_score > no_inputs.readiness_score

    def test_state_preserves_athlete_id_and_date(self):
        state = self._make_state()
        activity = self._make_activity(state.athlete_id, 100, date(2025, 3, 15))
        new = update_state(state, activity)

        assert new.athlete_id == state.athlete_id
        assert new.date == date(2025, 3, 15)
