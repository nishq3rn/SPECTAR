"""
PROJECT SPECTAR - Uncertainty Quantification and Validity Assessment Tests
Verifies sensor error propagation, 95% confidence intervals, and validity state transitions.
"""

import pytest
from physics.uncertainty.uncertainty_model import UncertaintyModel
from physics.uncertainty.validity_assessment import ValidityAssessment, ValidityState


def test_brake_power_uncertainty_propagation():
    # 350 Nm torque, 3880 RPM (~142 kW power)
    p_kw, sigma_kw, ci_95_kw = UncertaintyModel.calculate_power_uncertainty(
        torque_nm=350.0,
        rpm=3880.0,
        torque_std_nm=12.0,  # ~3.4% torque uncertainty
    )

    # Power ~ 142.2 kW
    assert p_kw > 130.0
    # Standard deviation ~ 5 kW
    assert 2.0 < sigma_kw < 10.0
    # Confidence interval bounds (95% CI is 1.96 * sigma)
    assert pytest.approx(ci_95_kw, rel=1e-2) == 1.96 * sigma_kw


def test_validity_state_machine_transitions():
    # 1. Normal baseline -> VALID_NOMINAL
    v1 = ValidityAssessment.assess_validity(
        has_critical_violations=False,
        has_warning_violations=False,
        altitude_m=2000.0,
        ambient_temp_c=10.0,
    )
    assert v1["validity_state"] == ValidityState.VALID_NOMINAL
    assert v1["is_trustworthy"] is True

    # 2. Warning violation -> ELEVATED_UNCERTAINTY
    v2 = ValidityAssessment.assess_validity(
        has_critical_violations=False,
        has_warning_violations=True,
        altitude_m=2000.0,
        ambient_temp_c=10.0,
    )
    assert v2["validity_state"] == ValidityState.ELEVATED_UNCERTAINTY
    assert v2["is_trustworthy"] is True

    # 3. Critical violation -> CRITICAL_FAULT
    v3 = ValidityAssessment.assess_validity(
        has_critical_violations=True,
        has_warning_violations=False,
        altitude_m=2000.0,
        ambient_temp_c=10.0,
    )
    assert v3["validity_state"] == ValidityState.CRITICAL_FAULT
    assert v3["is_trustworthy"] is False

    # 4. Out of envelope altitude (> 6500m) -> OUT_OF_ENVELOPE
    v4 = ValidityAssessment.assess_validity(
        has_critical_violations=False,
        has_warning_violations=False,
        altitude_m=7200.0,
        ambient_temp_c=-25.0,
    )
    assert v4["validity_state"] == ValidityState.OUT_OF_ENVELOPE
    assert v4["is_trustworthy"] is False
