"""
PROJECT SPECTAR - Telemetry Unit Validator & Standardizer
Validates engineering units and applies explicit, certified SI conversions.
"""

from typing import Dict, Any, Tuple, Optional
import math


class UnitValidator:
    """Manages unit verification and dimensional conversion to SPECTAR canonical units."""

    CANONICAL_UNITS = {
        "engine_speed_rpm": "rpm",
        "manifold_pressure_bar": "bar",
        "fuel_flow_lph": "lph",
        "coolant_temperature_c": "celsius",
        "oil_temperature_c": "celsius",
        "cylinder_head_temperature_c": "celsius",
        "exhaust_gas_temperature_c": "celsius",
        "oil_pressure_bar": "bar",
        "throttle_pct": "pct",
        "ambient_pressure_bar": "bar",
        "ambient_temperature_c": "celsius",
        "indicated_airspeed_mps": "mps",
    }

    @classmethod
    def convert_to_canonical(
        cls,
        channel: str,
        value: float,
        unit: Optional[str] = None,
        fuel_density_kg_m3: float = 840.0,
    ) -> Tuple[float, str, bool]:
        """
        Converts measurement value to canon unit.
        Returns: (standardized_value, canonical_unit, was_converted)
        """
        canonical_unit = cls.CANONICAL_UNITS.get(channel, "raw")
        if unit is None or unit.strip().lower() == canonical_unit.lower():
            return float(value), canonical_unit, False

        u = unit.strip().lower()

        # 1. Pressure Conversions -> bar
        if canonical_unit == "bar":
            if u in ("psi", "lb/in2"):
                return round(float(value * 0.0689475729), 4), "bar", True
            elif u in ("kpa", "kilopascal"):
                return round(float(value * 0.01), 4), "bar", True
            elif u in ("pa", "pascal"):
                return round(float(value * 1e-5), 4), "bar", True
            elif u in ("inhg", "in_hg"):
                return round(float(value * 0.0338639), 4), "bar", True
            elif u in ("mbar", "hpa"):
                return round(float(value * 0.001), 4), "bar", True

        # 2. Temperature Conversions -> celsius
        elif canonical_unit == "celsius":
            if u in ("f", "fahrenheit", "deg_f"):
                return round(float((value - 32.0) * (5.0 / 9.0)), 2), "celsius", True
            elif u in ("k", "kelvin", "deg_k"):
                return round(float(value - 273.15), 2), "celsius", True

        # 3. Fuel Flow Conversions -> lph (liters per hour)
        elif canonical_unit == "lph":
            if u in ("gph", "gal/h", "us_gph"):
                return round(float(value * 3.78541), 2), "lph", True
            elif u in ("kg/s", "kgs"):
                # Volumetric flow = (m_dot / rho) * 3,600,000
                v_lph = (value / fuel_density_kg_m3) * 3600000.0
                return round(float(v_lph), 2), "lph", True
            elif u in ("gps", "g/s"):
                # g/s to kg/s is / 1000
                v_lph = ((value / 1000.0) / fuel_density_kg_m3) * 3600000.0
                return round(float(v_lph), 2), "lph", True

        # 4. Airspeed Conversions -> mps (meters per second)
        elif canonical_unit == "mps":
            if u in ("knots", "kts", "kt"):
                return round(float(value * 0.514444), 2), "mps", True
            elif u in ("km/h", "kmh"):
                return round(float(value / 3.6), 2), "mps", True
            elif u in ("mph", "mi/h"):
                return round(float(value * 0.44704), 2), "mps", True

        # 5. Rotational Speed Conversions -> rpm
        elif canonical_unit == "rpm":
            if u in ("rad/s", "rads", "rad_s"):
                return round(float((value * 60.0) / (2.0 * math.pi)), 1), "rpm", True
            elif u in ("hz", "1/s"):
                return round(float(value * 60.0), 1), "rpm", True

        # 6. Throttle Percentage -> pct (0 - 100)
        elif canonical_unit == "pct":
            if u in ("ratio", "norm", "0-1") and value <= 1.05:
                return round(float(value * 100.0), 1), "pct", True

        # Unknown or compatible unit
        return float(value), unit, False
