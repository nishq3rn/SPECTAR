"""
Tests for Persistence Monitor, Trend Analyzer, and Hysteresis Filters.
"""

import pytest
from diagnostics.temporal.persistence_monitor import PersistenceMonitor
from diagnostics.temporal.trend_analysis import TrendAnalyzer
from diagnostics.temporal.hysteresis import HysteresisFilter
from diagnostics.temporal.event_correlation import EventCorrelator, FlightRegime


def test_persistence_monitor():
    pm = PersistenceMonitor(min_frames=3, min_duration_s=1.0)

    # Frame 1: Not persistent yet
    assert pm.update("COOLANT_SPIKE", is_active=True, timestamp=10.0) is False
    # Frame 2: Not persistent yet
    assert pm.update("COOLANT_SPIKE", is_active=True, timestamp=10.5) is False
    # Frame 3: 3 frames and 1.2s duration -> Persistent!
    assert pm.update("COOLANT_SPIKE", is_active=True, timestamp=11.2) is True

    # Signal clears
    assert pm.update("COOLANT_SPIKE", is_active=False, timestamp=11.5) is False


def test_hysteresis_filter_upper_trip():
    hf = HysteresisFilter(hysteresis_ratio=0.85)
    key = "COOLANT_OVERHEAT"
    trig = 103.0
    clear = 103.0 * 0.85  # 87.55

    # 1. Below trigger
    assert hf.evaluate_upper_trip(key, value=100.0, trigger_threshold=trig) is False
    # 2. Reaches trigger -> Trips!
    assert hf.evaluate_upper_trip(key, value=103.5, trigger_threshold=trig) is True
    # 3. Drops to 95.0 -> Still tripped (above clear threshold 87.55)!
    assert hf.evaluate_upper_trip(key, value=95.0, trigger_threshold=trig) is True
    # 4. Drops below clear threshold -> Clears!
    assert hf.evaluate_upper_trip(key, value=85.0, trigger_threshold=trig) is False


def test_trend_analyzer_linear_slope():
    ta = TrendAnalyzer()
    # Push linearly dropping EHI points: -10 points over 60 seconds -> -10 pts/min
    for i in range(7):
        t = i * 10.0
        val = 100.0 - (i * (10.0 / 6.0))
        ta.push("EHI_TEST", t, val)

    slope_per_sec = ta.compute_slope("EHI_TEST", window_seconds=60.0)
    slope_per_min = slope_per_sec * 60.0
    assert slope_per_min == pytest.approx(-10.0, abs=0.5)
    assert ta.is_degrading_rapidly("EHI_TEST", threshold_rate_per_min=-5.0) is True


def test_flight_regime_inference():
    ec = EventCorrelator()
    # Initialize baseline
    ec.infer_regime(engine_speed_rpm=2400.0, manifold_pressure_bar=1.5, timestamp=0.0)
    # Steady cruise past the 3-second settling window
    regime = ec.infer_regime(engine_speed_rpm=2400.0, manifold_pressure_bar=1.5, timestamp=4.0)
    assert regime == FlightRegime.CRUISE
    assert ec.should_suppress_thermal_alarm(regime) is False

    # Sharp throttle transient (RPM jump > 250)
    regime2 = ec.infer_regime(engine_speed_rpm=2800.0, manifold_pressure_bar=1.9, timestamp=5.0)
    assert regime2 == FlightRegime.TRANSIENT
    assert ec.should_suppress_thermal_alarm(regime2) is True
