"""
PROJECT SPECTAR - Engine Available Power Estimator
Estimates maximum available engine brake power considering altitude density lapse
and active diagnostic health degradation deratings.
"""

from typing import Dict, List, Optional, Any
import numpy as np

from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from physics.engine.engine_state import EngineState, EngineOutputs


class EnginePerformanceEstimator:
    """Estimates real-time available engine power for MALE UAV flight conditions."""

    def __init__(
        self,
        rated_takeoff_kw: float = 132.0,
        rated_continuous_kw: float = 126.0,
        critical_altitude_m: float = 3000.0,
    ):
        self.rated_takeoff_kw = rated_takeoff_kw
        self.rated_continuous_kw = rated_continuous_kw
        self.critical_altitude_m = critical_altitude_m

    def estimate_available_power(
        self,
        altitude_m: float,
        ambient_temp_c: float = 15.0,
        is_takeoff: bool = False,
        active_hypotheses: Optional[List[FaultHypothesis]] = None,
        twin_outputs: Optional[EngineOutputs] = None,
    ) -> Dict[str, Any]:
        """
        Calculates estimated available brake power under altitude and health constraints.
        """
        base_rated = self.rated_takeoff_kw if is_takeoff else self.rated_continuous_kw

        # 1. Turbocharger Altitude Lapse Model
        # Austro AE330 maintains rated boost up to critical altitude (approx 3,000m / 10,000ft).
        # Above critical altitude, wastegate is fully shut, and boost falls with ambient density.
        if altitude_m <= self.critical_altitude_m:
            altitude_factor = 1.0
        else:
            excess_alt = altitude_m - self.critical_altitude_m
            # Standard atmosphere density lapse approx ~ 8% per 1,000m above critical altitude
            altitude_factor = max(0.40, 1.0 - (excess_alt / 1000.0) * 0.08)

        # 2. Ambient Temperature Lapse
        # International Standard Atmosphere (ISA) temperature at sea level: 15 C
        isa_temp_at_alt = 15.0 - (0.0065 * altitude_m)
        temp_delta = ambient_temp_c - isa_temp_at_alt
        temp_factor = 1.0
        if temp_delta > 0:
            # Hot day intercooler penalty: approx 1% loss per 5 C above ISA
            temp_factor = max(0.85, 1.0 - (temp_delta / 5.0) * 0.01)

        environmental_power = base_rated * altitude_factor * temp_factor

        # 3. Health Degradation Derating
        health_derate = 1.0
        derating_reasons = []

        hyps = active_hypotheses or []
        for h in hyps:
            if h.state == HypothesisState.DISMISSED:
                continue

            if h.fault_code == "FAULT_INTAKE_RESTRICTION":
                derate = 0.85 * h.confidence + 1.0 * (1.0 - h.confidence)
                health_derate = min(health_derate, derate)
                derating_reasons.append(f"Intake restriction derating ({derate:.1%})")
            elif h.fault_code == "FAULT_INJECTOR_COKING":
                derate = 0.90 * h.confidence + 1.0 * (1.0 - h.confidence)
                health_derate = min(health_derate, derate)
                derating_reasons.append(f"Injector coking flow deficit derating ({derate:.1%})")
            elif h.fault_code == "FAULT_CYLINDER_MISFIRE":
                # Single cylinder misfire on a 4-cylinder engine drops power by ~25%
                derate = 0.72
                health_derate = min(health_derate, derate)
                derating_reasons.append("Single cylinder misfire loss (-28%)")
            elif h.fault_code == "FAULT_OIL_PRESS_LOSS":
                # Emergency limit: operator MUST reduce power
                derate = 0.40
                health_derate = min(health_derate, derate)
                derating_reasons.append("Emergency power reduction commanded due to oil loss")

        final_available_power = environmental_power * health_derate

        return {
            "base_rated_kw": base_rated,
            "altitude_m": altitude_m,
            "altitude_lapse_factor": round(altitude_factor, 3),
            "altitude_factor": round(altitude_factor, 3),
            "temperature_lapse_factor": round(temp_factor, 3),
            "health_derating_factor": round(health_derate, 3),
            "estimated_available_power_kw": round(final_available_power, 2),
            "available_power_kw": round(final_available_power, 2),
            "is_derated_by_health": health_derate < 0.99,
            "derating_reasons": derating_reasons,
        }


default_performance_estimator = EnginePerformanceEstimator()
