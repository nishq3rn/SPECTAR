"""
PROJECT SPECTAR - Test Telemetry Stream Quality Validator
Verifies range check enforcement, spike/rate-of-change detection, and stuck sensor detection.
"""

import pytest
from telemetry.quality.stream_validator import StreamValidator
from telemetry.quality.sensor_quality import QualityStatus


def test_healthy_stream_audit():
    validator = StreamValidator()
    payload = {
        "engine_speed_rpm": 2100.0,
        "manifold_pressure_bar": 1.25,
        "oil_pressure_bar": 4.5,
        "oil_temperature_c": 85.0,
    }
    reports = validator.audit_frame(timestamp=10.0, payload=payload)

    for ch, rep in reports.items():
        assert rep.status == QualityStatus.HEALTHY
        assert rep.confidence_score == 1.0


def test_out_of_bounds_sensor_value():
    validator = StreamValidator()
    # Engine speed RPM > 3500 physical max limit
    payload = {"engine_speed_rpm": 12000.0}
    reports = validator.audit_frame(timestamp=10.0, payload=payload)

    assert "engine_speed_rpm" in reports
    assert reports["engine_speed_rpm"].status == QualityStatus.OUT_OF_BOUNDS
    assert reports["engine_speed_rpm"].confidence_score == 0.0


def test_rate_of_change_spike_detection():
    validator = StreamValidator()
    # Step 1: Normal RPM
    validator.audit_frame(timestamp=1.0, payload={"engine_speed_rpm": 2000.0})

    # Step 2: Jump by 1500 RPM in 0.05 seconds (30,000 RPM/s > max 2,500 RPM/s)
    reports = validator.audit_frame(timestamp=1.05, payload={"engine_speed_rpm": 3500.0})
    assert reports["engine_speed_rpm"].status == QualityStatus.SUSPECT_SPIKE
    assert reports["engine_speed_rpm"].confidence_score < 0.5


def test_stuck_sensor_detection():
    validator = StreamValidator(stuck_window_size=5)

    # Ingest exactly same non-zero active RPM 5 times
    for i in range(5):
        validator.audit_frame(timestamp=1.0 + i * 0.1, payload={"engine_speed_rpm": 2200.0})

    # 6th frame with same value triggers STUCK_VALUE
    reports = validator.audit_frame(timestamp=1.6, payload={"engine_speed_rpm": 2200.0})
    assert reports["engine_speed_rpm"].status == QualityStatus.STUCK_VALUE
    assert reports["engine_speed_rpm"].confidence_score < 0.5
