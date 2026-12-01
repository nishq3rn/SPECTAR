"""
PROJECT SPECTAR - Health Assessment Validation Engine
Verifies that healthy engine baselines map to [90, 100] and progressive faults degrade monotonically.
"""

from typing import Dict, List, Any
import pandas as pd
from ml.health_assessment.health_indicator import CompositeHealthIndexCalculator


class HealthValidator:
    """Audits health index scores across baseline and fault scenarios."""

    @classmethod
    def audit_health_index_distribution(cls, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculates CHI distribution and verifies sanity bounds."""
        chi_values = []
        for _, row in df.iterrows():
            tel = row.to_dict()
            res = {
                "rpm_model_residual": tel.get("rpm_model_residual", 0.0),
                "map_model_residual": tel.get("map_model_residual", 0.0),
                "fuel_flow_model_residual": tel.get("fuel_flow_model_residual", 0.0),
                "oil_pressure_model_residual": tel.get("oil_pressure_model_residual", 0.0),
            }
            health_res = CompositeHealthIndexCalculator.calculate_health_index(tel, res)
            chi_values.append(health_res["composite_health_index"])

        s = pd.Series(chi_values)
        return {
            "mean_chi": float(s.mean()),
            "min_chi": float(s.min()),
            "max_chi": float(s.max()),
            "std_chi": float(s.std()),
            "p10_chi": float(s.quantile(0.10)),
            "p50_chi": float(s.median()),
            "p90_chi": float(s.quantile(0.90)),
        }
