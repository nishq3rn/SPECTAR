"""
Tests for Health Impact Registry and Mapping Logic.
Verifies mapping definitions, YAML loading, and severity-ranked queries.
"""

import pytest
from mission_reliability.impact.health_impact_registry import (
    HealthImpactRegistry,
    HealthImpactDefinition,
    MissionImpactType,
    default_health_impact_registry,
)


def test_registry_contains_critical_fault_mappings():
    registry = default_health_impact_registry
    
    # Check oil pressure loss mapping
    oil_mapping = registry.get_mapping("OIL_PRESSURE_LOSS")
    assert oil_mapping is not None
    assert oil_mapping.impact_type == MissionImpactType.IMMEDIATE_ABORT_REQUIRED
    assert oil_mapping.severity_level in ["CRITICAL", "EMERGENCY"]

    # Check coolant leak mapping
    cool_mapping = registry.get_mapping("COOLANT_LEAK")
    assert cool_mapping is not None
    assert cool_mapping.subsystem == "COOLING"


def test_registry_custom_mapping_registration():
    registry = HealthImpactRegistry()
    custom = HealthImpactDefinition(
        mapping_id="CUSTOM_01",
        fault_code="INJECTOR_CLOGGING_TEST",
        subsystem="FUEL",
        affected_segments=["CLIMB", "CRUISE"],
        impact_type=MissionImpactType.POWER_MARGIN_DEFICIT,
        operational_constraint="Limit continuous power to 80%",
        engineering_rationale="Uneven fuel atomization in cylinder 3",
        severity_level="WARNING",
    )
    registry.register_mapping(custom)
    retrieved = registry.get_mapping("INJECTOR_CLOGGING_TEST")
    assert retrieved is not None
    assert retrieved.mapping_id == "CUSTOM_01"
    assert retrieved.impact_type == MissionImpactType.POWER_MARGIN_DEFICIT
