"""
Project SPECTAR - Simulation Output Physical & Mathematical Validator
Phase 4: Physics-Based Engine Simulation Foundation

Validates simulation outputs against strict thermodynamic laws, mathematical consistency,
transient continuity, and fault response fidelity.
"""

from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd
import logging

logger = logging.getLogger("spectar.simulation.validator")


class SimulationValidator:
    """Executes automated physical consistency and mathematical verification on simulated runs."""

    def __init__(self):
        pass

    def validate_scenario_dataframe(self, df: pd.DataFrame, scenario_id: str) -> Dict[str, Any]:
        """
        Executes complete verification suite on generated scenario DataFrame.
        """
        checks = {}
        total_rows = len(df)

        # 1. Mathematical Consistency: Power = Torque * Angular Velocity
        # P = T * omega -> |P_brake_w - T_brake_nm * (engine_rpm * 2*pi / 60)| < 5.0 Watts
        omega = df["engine_rpm_gt"] * (2.0 * np.pi / 60.0)
        power_calc_w = df["brake_torque_nm_gt"] * omega
        power_err_w = (df["brake_power_kw_gt"] * 1000.0 - power_calc_w).abs().max()
        checks["power_torque_consistency"] = bool(power_err_w < 5.0)

        # 2. First Law of Thermodynamics: Brake Power <= Indicated Power
        checks["brake_less_than_indicated"] = bool(
            (df["brake_torque_nm_gt"] <= df["indicated_torque_nm_gt"] + 1e-4).all()
        )

        # 3. Finite Values & Continuity in Ground Truth
        # Ground-truth channels must have zero NaNs
        gt_cols = [c for c in df.columns if c.endswith("_gt")]
        gt_has_nan = df[gt_cols].isna().any().any()
        checks["ground_truth_no_nans"] = not gt_has_nan

        # 4. Thermodynamic Plausibility Bounds
        min_cht = float(df["cht_avg_c_gt"].min())
        max_cht = float(df["cht_avg_c_gt"].max())
        min_egt = float(df["egt_avg_c_gt"].min())
        max_egt = float(df["egt_avg_c_gt"].max())
        min_oil_p = float(df["oil_pressure_bar_gt"].min())
        max_oil_p = float(df["oil_pressure_bar_gt"].max())

        checks["cht_within_bounds"] = bool(50.0 <= min_cht and max_cht <= 300.0)
        checks["egt_within_bounds"] = bool(200.0 <= min_egt and max_egt <= 1100.0)
        checks["oil_pressure_positive"] = bool(min_oil_p >= 0.05 and max_oil_p <= 8.5)

        # 5. Excess Air Ratio (Diesel Lean Combustion: lambda >= 1.10)
        min_lambda = float(df["lambda_ratio_gt"].min())
        checks["lambda_diesel_lean"] = bool(min_lambda >= 1.10)

        # 6. Fault Mechanics Integrity
        if "MISFIRE" in scenario_id:
            # During cylinder misfire, EGT 3 should collapse significantly compared to nominal
            egt_3_min = float(df["egt_3_c_gt"].min())
            egt_1_avg = float(df["egt_1_c_gt"].mean())
            checks["misfire_egt_drop_detected"] = bool(egt_3_min < egt_1_avg - 100.0)
        elif "OIL_PRESSURE_LOSS" in scenario_id:
            # Oil pressure should drop below 2.0 bar
            checks["oil_pressure_drop_detected"] = bool(min_oil_p < 2.0)
        elif "RADIATOR_FOULING" in scenario_id:
            # Coolant temp should rise significantly due to heat rejection loss
            min_cool = float(df["coolant_temp_c_gt"].min())
            max_cool = float(df["coolant_temp_c_gt"].max())
            checks["coolant_temperature_rise_detected"] = bool(max_cool >= 90.0 and max_cool > min_cool + 10.0)
        elif "EGT_3_SENSOR_DRIFT" in scenario_id:
            # Sensor reading drifts while ground truth remains stable
            measured_drift = float(df["egt_3_c"].iloc[-1] - df["egt_3_c_gt"].iloc[-1])
            checks["sensor_drift_isolated_from_gt"] = bool(measured_drift > 20.0)

        all_passed = all(checks.values())
        status = "PASSED" if all_passed else "FAILED"

        return {
            "scenario_id": scenario_id,
            "status": status,
            "total_records": total_rows,
            "power_error_max_w": round(float(power_err_w), 4),
            "min_cht_c": round(min_cht, 2),
            "max_cht_c": round(max_cht, 2),
            "min_egt_c": round(min_egt, 2),
            "max_egt_c": round(max_egt, 2),
            "min_oil_pressure_bar": round(min_oil_p, 3),
            "max_oil_pressure_bar": round(max_oil_p, 3),
            "checks": checks,
        }
