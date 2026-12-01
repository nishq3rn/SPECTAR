"""
PROJECT SPECTAR - Operating Condition Segmentation Module
Phase 3: Intelligent Data Preprocessing and Signal Quality Analysis

Identifies flight phases (TAXI, CLIMB, CRUISE, LOITER, DESCENT, APPROACH)
and engine load regimes (IDLE, LOW, CRUISE, HIGH, TAKEOFF/MAX) using physical
flight dynamics and propulsion state variables.
"""

from typing import Dict, Any, Optional
import numpy as np
import pandas as pd
import logging

logger = logging.getLogger("spectar.preprocessing.operating_condition")


class OperatingConditionClassifier:
    """Classifies operational phases and engine load regimes for aerospace and engine data."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}

    def classify_flight_phase(
        self,
        df: pd.DataFrame,
        altitude_col: Optional[str] = "altitude_m",
        vspd_col: Optional[str] = "vspd_mps",
        ias_col: Optional[str] = "ias_mps",
        rpm_col: Optional[str] = "rpm",
        target_col: str = "flight_phase",
    ) -> pd.DataFrame:
        """
        Classifies flight phase based on kinematic and engine parameters:
        - TAXI: Low speed (< 15 m/s or < 30 kts), near ground, idle/low RPM.
        - CLIMB: Positive vertical speed (> 1.5 m/s or > 300 fpm), high RPM.
        - CRUISE: Level flight (|vspd| <= 1.0 m/s), moderate-to-high speed & RPM.
        - LOITER / HOLD: Level flight, reduced throttle / lower cruise speed.
        - DESCENT: Negative vertical speed (< -1.5 m/s), reduced throttle.
        - APPROACH: Negative vertical speed, low speed, descending near ground.
        """
        df_out = df.copy()

        # If columns do not exist, assign UNKNOWN or GROUND
        has_vspd = vspd_col is not None and vspd_col in df_out.columns
        has_ias = ias_col is not None and ias_col in df_out.columns
        has_rpm = rpm_col is not None and rpm_col in df_out.columns
        has_alt = altitude_col is not None and altitude_col in df_out.columns

        if not (has_vspd or has_ias or has_rpm):
            df_out[target_col] = "STEADY_OPERATION"
            return df_out

        phases = pd.Series(index=df_out.index, dtype=str)

        vspd = df_out[vspd_col] if has_vspd else pd.Series(0.0, index=df_out.index)
        ias = df_out[ias_col] if has_ias else pd.Series(40.0, index=df_out.index)
        rpm = df_out[rpm_col] if has_rpm else pd.Series(2000.0, index=df_out.index)
        alt = df_out[altitude_col] if has_alt else pd.Series(1000.0, index=df_out.index)

        # Vectorized classification
        is_taxi = (ias < 15.0) & (rpm < 1400.0)
        is_climb = (vspd > 1.5) & (rpm > 1800.0)
        is_descent = (vspd < -1.5)
        is_cruise = (~is_taxi) & (~is_climb) & (~is_descent) & (ias >= 30.0)
        is_loiter = (~is_taxi) & (~is_climb) & (~is_descent) & (ias < 30.0)

        phases[is_taxi] = "TAXI"
        phases[is_climb] = "CLIMB"
        phases[is_descent] = "DESCENT"
        phases[is_cruise] = "CRUISE"
        phases[is_loiter] = "LOITER"

        # Refine descent into approach if near ground
        if has_alt:
            is_approach = is_descent & (alt < 300.0) & (ias < 35.0)
            phases[is_approach] = "APPROACH"

        df_out[target_col] = phases.fillna("CRUISE")
        return df_out

    def classify_load_regime(
        self,
        df: pd.DataFrame,
        rpm_col: Optional[str] = "rpm",
        map_col: Optional[str] = "manifold_pressure_bar",
        torque_col: Optional[str] = "torque_nm",
        target_col: str = "load_regime",
    ) -> pd.DataFrame:
        """
        Classifies engine operating regime:
        - IDLE: < 25% rated load or RPM < 1200
        - LOW_LOAD: 25-50% rated load
        - CRUISE_LOAD: 50-75% rated load
        - HIGH_LOAD: 75-90% rated load
        - MAX_TAKEOFF: > 90% rated load or RPM > 2500
        """
        df_out = df.copy()

        if rpm_col and rpm_col in df_out.columns:
            rpm = df_out[rpm_col]
            # Normalization based on general piston engine max ~2700 RPM
            max_rpm = self.config.get("max_rpm", 2700.0)
            pct = (rpm / max_rpm) * 100.0
        elif torque_col and torque_col in df_out.columns:
            torque = df_out[torque_col]
            max_t = self.config.get("max_torque", torque.max() if torque.max() > 0 else 1.0)
            pct = (torque / max_t) * 100.0
        elif map_col and map_col in df_out.columns:
            map_p = df_out[map_col]
            pct = (map_p / 1.5) * 100.0
        else:
            df_out[target_col] = "CRUISE_LOAD"
            return df_out

        regimes = pd.Series(index=df_out.index, dtype=str)
        regimes[pct < 25.0] = "IDLE"
        regimes[(pct >= 25.0) & (pct < 50.0)] = "LOW_LOAD"
        regimes[(pct >= 50.0) & (pct < 75.0)] = "CRUISE_LOAD"
        regimes[(pct >= 75.0) & (pct < 90.0)] = "HIGH_LOAD"
        regimes[pct >= 90.0] = "MAX_TAKEOFF"

        df_out[target_col] = regimes.fillna("CRUISE_LOAD")
        return df_out
