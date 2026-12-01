"""
Tests for Phase 9 Physics Observer Residual Evidence Generation.
"""

import pytest
from diagnostics.evidence.evidence_collector import EvidenceCollector
from diagnostics.evidence.evidence_schema import EvidenceSourceType, EvidencePolarity
from physics.engine.engine_state import EngineOutputs, EngineState


def test_physics_residual_supporting_and_conflicting_evidence():
    collector = EvidenceCollector()
    state = EngineState.create_ground_idle(timestamp_s=50.0)

    # Residuals: High coolant temperature (breach) and normal oil pressure (normal)
    residuals = {
        "coolant_temperature_c": 8.5,  # Threshold is 6.0 -> Supporting FAULT_RAD_FOULING
        "oil_pressure_bar": 0.05,       # Normal -> Conflicting FAULT_OIL_PRESS_LOSS
    }
    z_scores = {
        "coolant_temperature_c": 3.4,
        "oil_pressure_bar": 0.2,
    }

    twin_outputs = EngineOutputs(
        timestamp_s=50.0,
        state=state,
        residuals=residuals,
        normalized_z_residuals=z_scores,
    )

    items = collector.collect_from_physics_twin(twin_outputs, domain="AERO_PISTON")
    assert len(items) >= 2

    # Check supporting item
    rad_items = [i for i in items if i.target_fault == "FAULT_RAD_FOULING"]
    assert len(rad_items) == 1
    assert rad_items[0].polarity == EvidencePolarity.SUPPORTING
    assert rad_items[0].source_type == EvidenceSourceType.PHYSICS_RESIDUAL
    assert rad_items[0].confidence > 0.70

    # Check conflicting item
    oil_items = [i for i in items if i.target_fault == "FAULT_OIL_PRESS_LOSS"]
    assert len(oil_items) >= 1
    assert any(i.polarity == EvidencePolarity.CONFLICTING for i in oil_items)


def test_oil_delivery_index_collapse_detection():
    collector = EvidenceCollector()
    state = EngineState.create_ground_idle(timestamp_s=60.0)
    # Set engine to 2500 RPM with dangerously low oil pressure 1.5 bar (index = 0.6 bar/kRPM)
    state.engine_speed_rpm = 2500.0
    state.oil_pressure_bar = 1.50

    twin_outputs = EngineOutputs(
        timestamp_s=60.0,
        state=state,
        residuals={},
        normalized_z_residuals={},
    )

    items = collector.collect_from_physics_twin(twin_outputs, domain="AERO_PISTON")
    oil_press_faults = [i for i in items if i.target_fault == "FAULT_OIL_PRESS_LOSS"]
    assert len(oil_press_faults) == 1
    assert oil_press_faults[0].polarity == EvidencePolarity.SUPPORTING
    assert oil_press_faults[0].confidence >= 0.95
    assert "oil delivery index collapse" in oil_press_faults[0].description
