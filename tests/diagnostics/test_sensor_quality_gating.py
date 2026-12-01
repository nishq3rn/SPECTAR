"""
Tests for Phase 9 Sensor Quality Gating and False-Positive Alarm Suppression.
"""

import pytest
from diagnostics.evidence.evidence_validator import EvidenceValidator
from diagnostics.evidence.evidence_schema import (
    DiagnosticEvidenceItem,
    EvidenceSourceType,
    EvidencePolarity,
    EvidenceProvenance,
)
from telemetry.quality.sensor_quality import ChannelQualityReport, QualityStatus


def test_sensor_quality_gate_suppresses_mechanical_fault_on_bad_channel():
    validator = EvidenceValidator()

    # Create evidence for an oil pressure loss fault based on a physics residual
    prov = EvidenceProvenance(
        source_identifier="PHYSICS_OBSERVER_OIL_PRESSURE",
        timestamp=100.0,
        feature_names=["oil_pressure_bar"],
        raw_values={"residual": -1.2},
    )
    item = DiagnosticEvidenceItem.create(
        target_fault="FAULT_OIL_PRESS_LOSS",
        source_type=EvidenceSourceType.PHYSICS_RESIDUAL,
        polarity=EvidencePolarity.SUPPORTING,
        confidence=0.90,
        weight=0.40,
        description="Severe negative oil pressure residual observed.",
        provenance=prov,
    )

    # Telemetry report indicates oil_pressure_bar sensor is stuck or out of bounds!
    quality_reports = {
        "oil_pressure_bar": ChannelQualityReport(
            channel="oil_pressure_bar",
            status=QualityStatus.STUCK_VALUE,
            observed_value=0.0,
            confidence_score=0.0,
            anomaly_reason="Sensor stuck at constant value for 10 consecutive frames.",
        )
    }

    valid_items, quarantined_items = validator.validate_evidence(
        evidence_items=[item],
        quality_reports=quality_reports,
        operational_domain="AERO_PISTON",
    )

    assert len(valid_items) == 0
    assert len(quarantined_items) == 1
    assert quarantined_items[0].is_valid is False
    assert "Sensor quality gate failure" in quarantined_items[0].invalidation_reason


def test_sensor_quality_gate_allows_healthy_channel():
    validator = EvidenceValidator()

    prov = EvidenceProvenance(
        source_identifier="PHYSICS_OBSERVER_COOLANT_TEMP",
        timestamp=100.0,
        feature_names=["coolant_temperature_c"],
        raw_values={"residual": 9.5},
    )
    item = DiagnosticEvidenceItem.create(
        target_fault="FAULT_RAD_FOULING",
        source_type=EvidenceSourceType.PHYSICS_RESIDUAL,
        polarity=EvidencePolarity.SUPPORTING,
        confidence=0.85,
        weight=0.40,
        description="Coolant temperature residual exceedance.",
        provenance=prov,
    )

    quality_reports = {
        "coolant_temperature_c": ChannelQualityReport(
            channel="coolant_temperature_c",
            status=QualityStatus.HEALTHY,
            observed_value=95.0,
            confidence_score=1.0,
        )
    }

    valid_items, quarantined_items = validator.validate_evidence(
        evidence_items=[item],
        quality_reports=quality_reports,
        operational_domain="AERO_PISTON",
    )

    assert len(valid_items) == 1
    assert len(quarantined_items) == 0
    assert valid_items[0].is_valid is True
