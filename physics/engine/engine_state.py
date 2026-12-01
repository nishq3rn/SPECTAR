"""
PROJECT SPECTAR - Engine State and Telemetry Dataclasses
Provides strongly-typed, serializable state vector containers for the digital twin.
"""

from dataclasses import dataclass, asdict, field
from typing import Dict, List, Optional, Any
import numpy as np


@dataclass
class EngineInputs:
    """External control commands and environmental disturbances."""
    throttle_pct: float = 0.0          # Power lever angle (0 - 100%)
    propeller_pitch_deg: float = 12.0  # Propeller blade pitch angle
    target_rpm: float = 890.0          # Target governor speed
    ambient_pressure_bar: float = 1.01325
    ambient_temperature_c: float = 15.0
    indicated_airspeed_mps: float = 0.0 # Airspeed for radiator ram airflow
    fuel_density_kg_m3: float = 840.0


@dataclass
class EngineState:
    """Complete dynamic and thermodynamic state vector of the aero-piston twin."""
    timestamp_s: float
    engine_speed_rpm: float
    engine_angular_velocity_rad_s: float
    manifold_pressure_bar: float
    cylinder_head_temperature_c: float
    coolant_temperature_c: float
    oil_temperature_c: float
    oil_pressure_bar: float
    turbo_spool_ratio: float           # Relative turbocharger spool speed (0.0 to 1.0)

    # Derived Performance States
    indicated_torque_nm: float = 0.0
    friction_torque_nm: float = 0.0
    brake_torque_nm: float = 0.0
    brake_power_kw: float = 0.0
    fuel_flow_lph: float = 0.0
    air_mass_flow_kg_s: float = 0.0
    bsfc_g_kwh: float = 0.0
    thermal_efficiency: float = 0.0
    exhaust_gas_temperature_c: float = 720.0

    # Twin Integrity & Validity Status
    is_valid: bool = True
    validity_status: str = "VALID_NOMINAL"
    uncertainty_score: float = 0.05
    constraint_flags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Serializes state to standard JSON-compatible dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EngineState":
        """Deserializes state from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})

    @classmethod
    def create_ground_idle(cls, timestamp_s: float = 0.0) -> "EngineState":
        """Factory for a warm stabilized ground idle baseline."""
        return cls(
            timestamp_s=timestamp_s,
            engine_speed_rpm=890.0,
            engine_angular_velocity_rad_s=(2.0 * np.pi * 890.0) / 60.0,
            manifold_pressure_bar=1.013,
            cylinder_head_temperature_c=85.0,
            coolant_temperature_c=80.0,
            oil_temperature_c=75.0,
            oil_pressure_bar=2.65,
            turbo_spool_ratio=0.15,
            indicated_torque_nm=95.0,
            friction_torque_nm=45.0,
            brake_torque_nm=50.0,
            brake_power_kw=4.66,
            fuel_flow_lph=2.80,
            air_mass_flow_kg_s=0.018,
            bsfc_g_kwh=502.0,
            thermal_efficiency=0.17,
            exhaust_gas_temperature_c=490.0,
            is_valid=True,
            validity_status="VALID_NOMINAL",
            uncertainty_score=0.03,
            constraint_flags=[],
        )

    @classmethod
    def create_cold_start(cls, ambient_temp_c: float = 15.0, ambient_press_bar: float = 1.01325, timestamp_s: float = 0.0) -> "EngineState":
        """Factory for cold static start prior to cranking."""
        return cls(
            timestamp_s=timestamp_s,
            engine_speed_rpm=0.0,
            engine_angular_velocity_rad_s=0.0,
            manifold_pressure_bar=ambient_press_bar,
            cylinder_head_temperature_c=ambient_temp_c,
            coolant_temperature_c=ambient_temp_c,
            oil_temperature_c=ambient_temp_c,
            oil_pressure_bar=0.0,
            turbo_spool_ratio=0.0,
            indicated_torque_nm=0.0,
            friction_torque_nm=0.0,
            brake_torque_nm=0.0,
            brake_power_kw=0.0,
            fuel_flow_lph=0.0,
            air_mass_flow_kg_s=0.0,
            bsfc_g_kwh=0.0,
            thermal_efficiency=0.0,
            exhaust_gas_temperature_c=ambient_temp_c,
            is_valid=True,
            validity_status="COLD_STATIC",
            uncertainty_score=0.01,
            constraint_flags=[],
        )


@dataclass
class EngineOutputs:
    """Complete output telemetry and residual vector for observer evaluation."""
    timestamp_s: float
    state: EngineState
    residuals: Dict[str, float] = field(default_factory=dict)
    normalized_z_residuals: Dict[str, float] = field(default_factory=dict)
    health_index: float = 100.0
    diagnostic_advisory: str = "Nominal operation within certified flight boundaries."

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp_s": self.timestamp_s,
            "state": self.state.to_dict(),
            "residuals": self.residuals,
            "normalized_z_residuals": self.normalized_z_residuals,
            "health_index": self.health_index,
            "diagnostic_advisory": self.diagnostic_advisory,
        }
