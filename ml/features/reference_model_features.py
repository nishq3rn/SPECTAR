"""
PROJECT SPECTAR - Reference-Engine-Aware Feature Extraction
Computes digital twin observer residuals against the Austro Engine AE330 physics model
with strict domain-compatibility firewall protection.
"""

from typing import Dict, Optional, Tuple
import numpy as np
import pandas as pd

from digital_twin.simulation.reference_engine import ReferenceEngineAE330
from digital_twin.simulation.atmosphere_model import ISAAtmosphereModel
from digital_twin.simulation.intake_model import IntakeModel
from digital_twin.simulation.combustion_model import CombustionModel
from digital_twin.simulation.lubrication_model import LubricationModel


class ReferenceModelFeatureExtractor:
    """
    Evaluates physical model residuals: Residual = Measured - Model_Predicted.
    Applies strict domain mismatch gating to protect non-aero or non-piston datasets.
    """

    COMPATIBLE_DOMAINS = {
        "synthetic_ae330",
        "root_engine_dataset",
        "ngafid_fleet",
        "SYNTHETIC_PISTON_ENGINE_MEASUREMENTS",
        "SYNTHETIC_FAULT_SCENARIOS",
    }

    def __init__(self, engine: Optional[ReferenceEngineAE330] = None):
        self.engine = engine or ReferenceEngineAE330()
        self.atmo = ISAAtmosphereModel()
        self.intake = IntakeModel(self.engine)
        self.combustion = CombustionModel(self.engine)
        self.lube = LubricationModel(self.engine)

    def is_domain_compatible(self, domain_or_dataset_id: str) -> bool:
        """Verifies if the dataset domain is thermodynamically compatible with the AE330 model."""
        return domain_or_dataset_id in self.COMPATIBLE_DOMAINS

    def extract_reference_residuals(
        self,
        df: pd.DataFrame,
        dataset_id: str,
    ) -> pd.DataFrame:
        """
        Calculates physics model observer residuals for compatible aero-piston datasets.
        Incompatible sources receive an explicit zero-filled matrix with compatibility flag 0.
        """
        out = pd.DataFrame(index=df.index)

        # 1. Domain Mismatch Firewall
        if not self.is_domain_compatible(dataset_id):
            out["is_reference_model_compatible"] = 0
            out["rpm_model_residual"] = 0.0
            out["map_model_residual"] = 0.0
            out["fuel_flow_model_residual"] = 0.0
            out["oil_pressure_model_residual"] = 0.0
            return out

        out["is_reference_model_compatible"] = 1

        # 2. Resolve available inputs
        rpm_col = None
        for c in ["engine_speed_rpm", "E1 RPM", "rpm", "engine_rpm"]:
            if c in df.columns:
                rpm_col = c
                break

        th_col = None
        for c in ["throttle_pct", "throttle_percent"]:
            if c in df.columns:
                th_col = c
                break

        map_col = None
        for c in ["manifold_pressure_bar", "intake_manifold_pressure"]:
            if c in df.columns:
                map_col = c
                break

        fuel_col = None
        for c in ["fuel_flow_lph", "E1 FFlow", "fuel_flow_l_h"]:
            if c in df.columns:
                fuel_col = c
                break

        oil_p_col = None
        for c in ["oil_pressure_bar", "E1 OilP"]:
            if c in df.columns:
                oil_p_col = c
                break

        oil_t_col = None
        for c in ["oil_temperature_c", "E1 OilT"]:
            if c in df.columns:
                oil_t_col = c
                break

        alt_col = None
        for c in ["altitude_m", "AltMSL"]:
            if c in df.columns:
                alt_col = c
                break

        # 3. Vectorized Expected Model Predictions & Residuals
        # A. Expected RPM from Throttle Lever Command:
        # FADEC schedule: N_target = N_idle + (N_rated - N_idle) * sqrt(throttle / 100)
        if th_col and rpm_col:
            s_th = pd.to_numeric(df[th_col], errors="coerce").fillna(65.0).clip(0.0, 100.0)
            s_rpm = pd.to_numeric(df[rpm_col], errors="coerce").fillna(2200.0)

            n_idle = self.engine.idle_rpm
            n_rated = self.engine.takeoff_rpm
            rpm_expected = n_idle + (n_rated - n_idle) * np.sqrt(s_th / 100.0)

            res_rpm = s_rpm - rpm_expected
            out["rpm_model_residual"] = res_rpm
            out["rpm_model_res_abs"] = res_rpm.abs()
            out["rpm_model_res_roll_mean_10"] = res_rpm.rolling(10, min_periods=1).mean()
        else:
            out["rpm_model_residual"] = 0.0

        # B. Expected MAP from Altitude and Throttle:
        # Turbo boost target: MAP = 1.0 + 2.10 * (th/100) * sqrt(rpm_ratio)
        if map_col and th_col:
            s_map = pd.to_numeric(df[map_col], errors="coerce").fillna(1.5)
            s_th = pd.to_numeric(df[th_col], errors="coerce").fillna(65.0).clip(0.0, 100.0) / 100.0
            s_rpm = pd.to_numeric(df[rpm_col], errors="coerce").fillna(2200.0) if rpm_col else pd.Series(2200.0, index=df.index)

            rpm_ratio = np.clip((s_rpm - self.engine.idle_rpm) / (self.engine.takeoff_rpm - self.engine.idle_rpm), 0.0, 1.0)
            map_expected = 1.0 + (2.10 * s_th * np.sqrt(rpm_ratio))

            res_map = s_map - map_expected
            out["map_model_residual"] = res_map
            out["map_model_res_abs"] = res_map.abs()
            out["map_model_res_roll_mean_10"] = res_map.rolling(10, min_periods=1).mean()
        else:
            out["map_model_residual"] = 0.0

        # C. Expected Fuel Flow from Throttle and RPM:
        # m_f = (8.0 + (67.4 - 8.0) * th) * N_cyl * (RPM / 120) * 1e-6 -> L/h
        if fuel_col and th_col:
            s_fuel = pd.to_numeric(df[fuel_col], errors="coerce").fillna(20.0)
            s_th = pd.to_numeric(df[th_col], errors="coerce").fillna(65.0).clip(0.0, 100.0) / 100.0
            s_rpm = pd.to_numeric(df[rpm_col], errors="coerce").fillna(2200.0) if rpm_col else pd.Series(2200.0, index=df.index)

            u_f = 8.0 + (self.engine.u_f_max_mg - 8.0) * s_th
            m_dot_f = (4.0 * u_f * 1e-6) * (s_rpm / 120.0)
            fuel_flow_expected = (m_dot_f / self.engine.fuel_density_kg_m3) * 3600.0 * 1000.0

            res_fuel = s_fuel - fuel_flow_expected
            out["fuel_flow_model_residual"] = res_fuel
            out["fuel_flow_model_res_abs"] = res_fuel.abs()
        else:
            out["fuel_flow_model_residual"] = 0.0

        # D. Expected Oil Pressure from RPM and Oil Temperature:
        if oil_p_col and rpm_col:
            s_oil_p = pd.to_numeric(df[oil_p_col], errors="coerce").fillna(4.0)
            s_rpm = pd.to_numeric(df[rpm_col], errors="coerce").fillna(2200.0)
            s_oil_t = pd.to_numeric(df[oil_t_col], errors="coerce").fillna(85.0) if oil_t_col else pd.Series(85.0, index=df.index)

            # Compute expected Hagen-Poiseuille gallery pressure with 6.2 bar relief valve limit
            t_k = s_oil_t + 273.15
            # Simplified vectorization of Vogel viscosity
            mu = 0.00018 * np.exp(850.0 / np.maximum(10.0, t_k - 180.0))
            q_pump = 6.2e-6 * (s_rpm / 60.0)
            p_unreg = 4.5e10 * mu * q_pump / 100000.0
            p_expected = np.where(p_unreg > 6.2, 6.2 + 0.15 * np.log1p(np.maximum(0.0, p_unreg - 6.2)), p_unreg)
            p_expected = np.clip(p_expected, 1.0, 6.6)

            res_oil_p = s_oil_p - p_expected
            out["oil_pressure_model_residual"] = res_oil_p
            out["oil_pressure_model_res_abs"] = res_oil_p.abs()
        else:
            out["oil_pressure_model_residual"] = 0.0

        return out
