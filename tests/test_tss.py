"""Tests for TSS calculation logic."""

import pytest

from backend.tss import calculate_tss, normalized_power_from_stream


class TestNormalizedPower:
    def test_constant_power(self):
        # Constant 200W for 60s → NP should equal 200
        stream = [200] * 60
        np = normalized_power_from_stream(stream)
        assert abs(np - 200.0) < 0.01

    def test_variable_power_higher_than_average(self):
        # NP is always >= average power due to 4th power weighting
        # Use 60s blocks to avoid rolling average smoothing
        stream = [100] * 60 + [300] * 60
        np = normalized_power_from_stream(stream)
        avg = sum(stream) / len(stream)
        assert np > avg

    def test_short_stream_under_30s(self):
        stream = [250] * 20
        np = normalized_power_from_stream(stream)
        assert abs(np - 250.0) < 0.01

    def test_empty_stream(self):
        assert normalized_power_from_stream([]) == 0.0


class TestCalculateTSS:
    def test_with_np_and_ftp(self):
        # 1 hour at FTP → TSS = 100
        tss = calculate_tss(duration_seconds=3600, ftp=250, normalized_power=250)
        assert abs(tss - 100.0) < 0.01

    def test_half_ftp_one_hour(self):
        # 1 hour at 50% FTP → TSS = 25
        tss = calculate_tss(duration_seconds=3600, ftp=250, normalized_power=125)
        assert abs(tss - 25.0) < 0.01

    def test_uses_power_stream_over_weighted(self):
        stream = [200] * 3600
        tss_stream = calculate_tss(
            duration_seconds=3600, ftp=200, power_stream=stream, weighted_average_watts=150
        )
        # Stream says NP=200, so TSS=100 (not based on weighted=150)
        assert abs(tss_stream - 100.0) < 0.01

    def test_uses_weighted_when_no_stream(self):
        tss = calculate_tss(duration_seconds=3600, ftp=200, weighted_average_watts=200)
        assert abs(tss - 100.0) < 0.01

    def test_duration_heuristic_no_power(self):
        # 2 hours, no power → 100 TSS (50/hour)
        tss = calculate_tss(duration_seconds=7200, ftp=None)
        assert abs(tss - 100.0) < 0.01

    def test_duration_heuristic_no_ftp(self):
        # Has NP but no FTP → falls back to heuristic
        tss = calculate_tss(duration_seconds=3600, ftp=None, normalized_power=250)
        assert abs(tss - 50.0) < 0.01

    def test_tss_always_non_negative(self):
        tss = calculate_tss(duration_seconds=0, ftp=250, normalized_power=200)
        assert tss >= 0
