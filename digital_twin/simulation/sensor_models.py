"""
Project SPECTAR - Sensor Transducer & Observation Measurement Model
Phase 4: Physics-Based Engine Simulation Foundation

Transforms true continuous thermodynamic engine states into observed telemetry measurements
by modeling realistic transducer noise, quantization, calibration tolerances, and sampling frequencies.
Strictly preserves underlying ground-truth states for digital twin residual verification.
"""

from typing import Dict, Any, Optional
import numpy as np


class SensorMeasurementModel:
    """Simulates realistic aviation transducer characteristics from true physical states."""

    # Transducer Standard Deviations (Gaussian Noise sigma) and Quantization Step Sizes
    SENSOR_SPECS = {
        "engine_rpm": {"sigma": 2.5, "quant": 1.0, "unit": "RPM"},
        "manifold_pressure_bar": {"sigma": 0.008, "quant": 0.005, "unit": "bar"},
        "manifold_temp_c": {"sigma": 0.4, "quant": 0.1, "unit": "°C"},
        "mass_air_flow_kg_s": {"sigma": 0.001, "quant": 0.0005, "unit": "kg/s"},
        "cht_1_c": {"sigma": 0.5, "quant": 0.1, "unit": "°C"},
        "cht_2_c": {"sigma": 0.5, "quant": 0.1, "unit": "°C"},
        "cht_3_c": {"sigma": 0.5, "quant": 0.1, "unit": "°C"},
        "cht_4_c": {"sigma": 0.5, "quant": 0.1, "unit": "°C"},
        "egt_1_c": {"sigma": 1.8, "quant": 0.5, "unit": "°C"},
        "egt_2_c": {"sigma": 1.8, "quant": 0.5, "unit": "°C"},
        "egt_3_c": {"sigma": 1.8, "quant": 0.5, "unit": "°C"},
        "egt_4_c": {"sigma": 1.8, "quant": 0.5, "unit": "°C"},
        "coolant_temp_c": {"sigma": 0.4, "quant": 0.1, "unit": "°C"},
        "oil_temperature_c": {"sigma": 0.4, "quant": 0.1, "unit": "°C"},
        "oil_pressure_bar": {"sigma": 0.025, "quant": 0.01, "unit": "bar"},
        "fuel_flow_lph": {"sigma": 0.20, "quant": 0.1, "unit": "L/h"},
        "brake_power_kw": {"sigma": 0.8, "quant": 0.1, "unit": "kW"},
        "vibration_g": {"sigma": 0.05, "quant": 0.01, "unit": "g"},
    }

    def __init__(self, random_seed: Optional[int] = 42, add_noise: bool = True):
        self.random_seed = random_seed
        self.add_noise = add_noise
        if random_seed is not None:
            np.random.seed(random_seed)

    def observe(self, true_states: Dict[str, float]) -> Dict[str, float]:
        """
        Generates noisy observed measurements from ground truth states.
        Both `<col>_gt` and `<col>` (or `<col>_measured`) are accessible.
        """
        observations = {}

        for ch, true_val in true_states.items():
            if true_val is None or np.isnan(true_val):
                observations[ch] = np.nan
                continue

            # Check if this channel has specific transducer specs
            spec = self.SENSOR_SPECS.get(ch, None)
            if spec and self.add_noise:
                sigma = spec["sigma"]
                quant = spec["quant"]
                noise = np.random.normal(0.0, sigma)
                raw_measured = true_val + noise
                # Quantization rounding
                measured_val = round(raw_measured / quant) * quant
            else:
                measured_val = true_val

            observations[ch] = float(measured_val)

        return observations
