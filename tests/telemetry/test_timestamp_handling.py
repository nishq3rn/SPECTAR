"""
PROJECT SPECTAR - Test Timestamp Synchronization & Handling
Verifies UTC epoch parsing, interval calculation, jitter damping, and reversal detection.
"""

import pytest
from datetime import datetime, timezone
from telemetry.synchronisation.timestamp_manager import TimestampManager


def test_parse_to_utc_epoch():
    # Numeric float
    ts_float = 1700000000.123
    assert TimestampManager.parse_to_utc_epoch(ts_float) == ts_float

    # ISO-8601 string UTC
    iso_utc = "2023-11-14T22:13:20Z"
    epoch = TimestampManager.parse_to_utc_epoch(iso_utc)
    assert epoch > 1690000000.0

    # Datetime object
    dt = datetime(2023, 11, 14, 22, 13, 20, tzinfo=timezone.utc)
    assert TimestampManager.parse_to_utc_epoch(dt) == epoch


def test_dt_calculation_and_monotonicity():
    tm = TimestampManager()
    dt0, status0 = tm.validate_and_calculate_dt(10.0)
    assert status0 == "INITIAL_STEP"
    assert dt0 == 0.05

    dt1, status1 = tm.validate_and_calculate_dt(10.1)
    assert status1 == "NOMINAL_STEP"
    assert pytest.approx(dt1, 0.001) == 0.1

    dt2, status2 = tm.validate_and_calculate_dt(10.25)
    assert status2 == "NOMINAL_STEP"
    assert pytest.approx(dt2, 0.001) == 0.15


def test_time_reversal_detection():
    tm = TimestampManager(max_time_reversal_s=0.05)
    tm.validate_and_calculate_dt(10.0)
    tm.validate_and_calculate_dt(11.0)

    # Time jumps backwards by 1.0 second
    dt_rev, status_rev = tm.validate_and_calculate_dt(10.0)
    assert status_rev == "TIME_REVERSAL_REJECTED"
    assert dt_rev == 0.0


def test_large_gap_clamping():
    tm = TimestampManager(max_allowed_gap_s=10.0)
    tm.validate_and_calculate_dt(10.0)

    # Gap of 50 seconds > 10s threshold
    dt_gap, status_gap = tm.validate_and_calculate_dt(60.0)
    assert status_gap == "LARGE_TIME_GAP_CLAMPED"
    assert dt_gap <= 0.50
