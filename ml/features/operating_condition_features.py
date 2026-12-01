"""
PROJECT SPECTAR - Operating-Condition Aware Feature Engineering
Classifies flight regimes and calculates condition-dependent baseline deviations
to prevent normal load/speed variations from triggering false alarms.
"""

from typing import Dict, Optional, Tuple
import numpy as np
import pandas as pd


class OperatingConditionFeatureExtractor:
    """Classifies operational regimes and extracts condition-conditioned residual deviations."""

    # Standard Austro AE330 Operating Regime Thresholds
    REGIME_IDLE = "IDLE"
    REGIME_TAKEOFF = "TAKEOFF"
    REGIME_CLIMB = "CLIMB"
    REGIME_CRUISE = "CRUISE"
    REGIME_LOITER = "LOITER"
    REGIME_DESCENT = "DESCENT"

    # Empirical Nominals for AE330 (Causal Defaults if training baseline is unset)
    NOMINAL_BASELINES: Dict[str, Dict[str, float]] = {
        "IDLE": {
            "cht_avg_c": 95.0,
            "egt_avg_c": 350.0,
            "coolant_temperature_c": 75.0,
            "oil_temperature_c": 75.0,
            "oil_pressure_bar": 1.8,
            "fuel_flow_lph": 4.5,
        },
        "TAKEOFF": {
            "cht_avg_c": 155.0,
            "egt_avg_c": 820.0,
            "coolant_temperature_c": 92.0,
            "oil_temperature_c": 105.0,
            "oil_pressure_bar": 5.8,
            "fuel_flow_lph": 39.2,
        },
        "CLIMB": {
            "cht_avg_c": 140.0,
            "egt_avg_c": 750.0,
            "coolant_temperature_c": 88.0,
            "oil_temperature_c": 95.0,
            "oil_pressure_bar": 5.2,
            "fuel_flow_lph": 32.0,
        },
        "CRUISE": {
            "cht_avg_c": 125.0,
            "egt_avg_c": 650.0,
            "coolant_temperature_c": 82.0,
            "oil_temperature_c": 86.0,
            "oil_pressure_bar": 4.5,
            "fuel_flow_lph": 22.0,
        },
        "LOITER": {
            "cht_avg_c": 115.0,
            "egt_avg_c": 580.0,
            "coolant_temperature_c": 80.0,
            "oil_temperature_c": 82.0,
            "oil_pressure_bar": 4.0,
            "fuel_flow_lph": 16.0,
        },
        "DESCENT": {
            "cht_avg_c": 105.0,
            "egt_avg_c": 450.0,
            "coolant_temperature_c": 76.0,
            "oil_temperature_c": 78.0,
            "oil_pressure_bar": 3.2,
            "fuel_flow_lph": 8.0,
        },
    }

    @classmethod
    def classify_operating_regime(
        cls,
        rpm: float,
        throttle_pct: Optional[float] = None,
        altitude_rate_mps: Optional[float] = None,
    ) -> str:
        """Determines the discrete operating regime from available control and state inputs."""
        th = throttle_pct if throttle_pct is not None else (rpm / 3880.0 * 100.0)

        if th < 18.0 or rpm < 1200.0:
            return cls.REGIME_IDLE
        elif th > 88.0 or rpm > 3600.0:
            return cls.REGIME_TAKEOFF
        elif th > 75.0 or (altitude_rate_mps is not None and altitude_rate_mps > 1.5):
            return cls.REGIME_CLIMB
        elif th < 40.0 and (altitude_rate_mps is not None and altitude_rate_mps < -1.0):
            return cls.REGIME_DESCENT
        elif 40.0 <= th < 60.0:
            return cls.REGIME_LOITER
        else:
            return cls.REGIME_CRUISE

    @classmethod
    def extract_operating_condition_suite(
        cls,
        df: pd.DataFrame,
        learned_baselines: Optional[Dict[str, Dict[str, float]]] = None,
    ) -> pd.DataFrame:
        """
        Classifies row-by-row operating regimes and computes condition-dependent
        deviations from nominal regime expected baselines:
        Delta_x = x_observed - x_expected(regime).
        """
        out = pd.DataFrame(index=df.index)
        baselines = learned_baselines or cls.NOMINAL_BASELINES

        # 1. Resolve inputs for regime classification
        rpm_col = None
        for candidate in ["engine_speed_rpm", "E1 RPM", "rpm", "engine_speed", "RPM", "Engine Speed"]:
            if candidate in df.columns:
                rpm_col = candidate
                break

        th_col = None
        for candidate in ["throttle_pct", "throttle_percent", "throttle_position", "TPS"]:
            if candidate in df.columns:
                th_col = candidate
                break

        alt_col = None
        for candidate in ["altitude_m", "AltMSL"]:
            if candidate in df.columns:
                alt_col = candidate
                break

        s_rpm = pd.to_numeric(df[rpm_col], errors="coerce").fillna(2200.0) if rpm_col else pd.Series(2200.0, index=df.index)
        s_th = pd.to_numeric(df[th_col], errors="coerce").fillna(65.0) if th_col else (s_rpm / 3880.0 * 100.0)

        # Altitude rate
        alt_roc = None
        if alt_col:
            s_alt = pd.to_numeric(df[alt_col], errors="coerce").fillna(1000.0)
            alt_roc = s_alt.diff().fillna(0.0)

        # Classify regimes
        regimes = []
        for i in range(len(df)):
            rpm_val = float(s_rpm.iloc[i])
            th_val = float(s_th.iloc[i])
            roc_val = float(alt_roc.iloc[i]) if alt_roc is not None else None
            regimes.append(cls.classify_operating_regime(rpm_val, th_val, roc_val))

        out["operating_regime"] = regimes

        # 2. Transient load detector: |d(RPM)/dt| > 40 RPM/s or |d(Th)/dt| > 4 %/s
        d_rpm = s_rpm.diff().fillna(0.0).abs()
        d_th = s_th.diff().fillna(0.0).abs()
        out["is_transient_operating_condition"] = ((d_rpm > 40.0) | (d_th > 4.0)).astype(int)

        # 3. Condition-dependent baseline deviations: Delta_x = x - baseline(regime)
        target_channels = {
            "cht_avg_c": ["cht_avg_c", "E1 CHT1", "cht_c"],
            "egt_avg_c": ["egt_avg_c", "E1 EGT1", "egt_c"],
            "coolant_temperature_c": ["coolant_temp_c", "coolant_temperature_c", "Cooling Water Out"],
            "oil_temperature_c": ["oil_temperature_c", "E1 OilT"],
            "oil_pressure_bar": ["oil_pressure_bar", "E1 OilP", "LO Pump Press"],
            "fuel_flow_lph": ["fuel_flow_lph", "E1 FFlow", "fuel_flow_l_h", "Consumption L/H"],
        }

        for sem_name, candidate_cols in target_channels.items():
            found_col = None
            for c in candidate_cols:
                if c in df.columns:
                    found_col = c
                    break

            if found_col:
                s_val = pd.to_numeric(df[found_col], errors="coerce").fillna(0.0)
                expected_vals = []
                for reg in regimes:
                    exp = baselines.get(reg, {}).get(sem_name, np.nan)
                    expected_vals.append(exp)

                exp_series = pd.Series(expected_vals, index=df.index).bfill().ffill()
                out[f"{sem_name}_regime_expected"] = exp_series
                out[f"{sem_name}_cond_residual"] = (s_val - exp_series).fillna(0.0)

        return out
