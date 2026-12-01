"""
PROJECT SPECTAR - Physics-Based Expected Behaviour Baseline Generator
Computes reference baseline expectations under live flight and throttle conditions.
"""

from typing import Dict, Any, Optional
import numpy as np
from physics.engine.engine_parameters import EngineParameters
from physics.intake.pressure_model import ManifoldPressureModel
from physics.fuel.fuel_model import FuelSystemModel


class ExpectedBehaviourModel:
    """Generates baseline expected values for telemetry residual calculations."""

    def __init__(self, params: Optional[EngineParameters] = None):
        self.params = params or EngineParameters()
        self.map_model = ManifoldPressureModel(self.params)
        self.fuel_model = FuelSystemModel(self.params)

    def calculate_expected_state(
        self,
        throttle_pct: float,
        ambient_pressure_bar: float = 1.01325,
        ambient_temperature_c: float = 15.0,
        current_rpm: Optional[float] = None,
    ) -> Dict[str, float]:
        """
        Computes expected operational targets for an un-degraded engine:
        - Target RPM
        - Expected MAP
        - Expected Fuel Flow
        - Expected CHT, Coolant Temp, Oil Temp, Oil Pressure, and EGT
        """
        th = max(0.0, min(100.0, throttle_pct))
        th_ratio = th / 100.0

        # 1. Target Engine Speed: Idle (890 RPM) to Max Takeoff (3880 RPM)
        if current_rpm is not None:
            effective_rpm = max(self.params.idle_rpm, min(3920.0, current_rpm))
        else:
            effective_rpm = self.params.idle_rpm + (self.params.takeoff_rpm - self.params.idle_rpm) * (th_ratio ** 1.1)

        # 2. Expected MAP
        exp_map = self.map_model.calculate_steady_state_map(th, effective_rpm, ambient_pressure_bar)

        # 3. Expected Fuel Flow
        exp_fuel_lph = self.fuel_model.calculate_expected_fuel_flow(th, effective_rpm, exp_map)

        # 4. Expected Temperatures
        # Base coolant regulation point is 88 °C
        exp_coolant_c = 80.0 + 10.0 * (th_ratio ** 1.2) + 0.15 * (ambient_temperature_c - 15.0)
        # Oil runs slightly warmer than coolant (85 °C to 105 °C)
        exp_oil_c = 82.0 + 18.0 * (th_ratio ** 1.1) + 0.10 * (ambient_temperature_c - 15.0)
        # CHT tracks combustion heat (85 °C at idle to 175 °C at full power)
        exp_cht_c = 85.0 + 90.0 * (th_ratio ** 1.3) + 0.20 * (ambient_temperature_c - 15.0)
        # EGT (490 °C at idle to 740 °C at cruise/climb)
        exp_egt_c = 490.0 + 250.0 * (th_ratio ** 1.1)

        # 5. Expected Oil Pressure
        exp_oil_press_bar = 1.8 + 3.7 * (effective_rpm / 3880.0)
        exp_oil_press_bar = min(self.params.max_oil_pressure_normal_bar, exp_oil_press_bar)

        return {
            "expected_engine_speed_rpm": round(float(effective_rpm), 1),
            "expected_manifold_pressure_bar": round(float(exp_map), 3),
            "expected_fuel_flow_lph": round(float(exp_fuel_lph), 2),
            "expected_coolant_temperature_c": round(float(exp_coolant_c), 1),
            "expected_oil_temperature_c": round(float(exp_oil_c), 1),
            "expected_cylinder_head_temperature_c": round(float(exp_cht_c), 1),
            "expected_exhaust_gas_temperature_c": round(float(exp_egt_c), 1),
            "expected_oil_pressure_bar": round(float(exp_oil_press_bar), 2),
        }
