"""
PROJECT SPECTAR - Engine Output Summaries and Formatting
Generates structured diagnostic records from digital twin state trajectories.
"""

from typing import Dict, List, Any
import numpy as np
from .engine_state import EngineState, EngineOutputs


class EngineOutputSummary:
    """Utilities for summarizing digital twin trajectories."""

    @staticmethod
    def generate_trajectory_summary(states: List[EngineState]) -> Dict[str, Any]:
        """Calculates statistical performance bounds across a simulation window."""
        if not states:
            return {"status": "EMPTY_TRAJECTORY"}

        rpms = [s.engine_speed_rpm for s in states]
        maps = [s.manifold_pressure_bar for s in states]
        powers = [s.brake_power_kw for s in states]
        chts = [s.cylinder_head_temperature_c for s in states]
        coolants = [s.coolant_temperature_c for s in states]
        oils = [s.oil_temperature_c for s in states]

        return {
            "trajectory_duration_s": states[-1].timestamp_s - states[0].timestamp_s,
            "total_step_count": len(states),
            "engine_speed_rpm": {
                "mean": float(np.mean(rpms)),
                "min": float(np.min(rpms)),
                "max": float(np.max(rpms)),
                "final": float(rpms[-1]),
            },
            "manifold_pressure_bar": {
                "mean": float(np.mean(maps)),
                "max": float(np.max(maps)),
                "final": float(maps[-1]),
            },
            "brake_power_kw": {
                "mean": float(np.mean(powers)),
                "max": float(np.max(powers)),
                "final": float(powers[-1]),
            },
            "peak_temperatures_c": {
                "cht_max": float(np.max(chts)),
                "coolant_max": float(np.max(coolants)),
                "oil_max": float(np.max(oils)),
            },
            "overall_validity": all(s.is_valid for s in states),
        }
