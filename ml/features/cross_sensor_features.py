"""
PROJECT SPECTAR - Cross-Sensor Feature Extraction
Computes physically grounded cross-channel ratios and inter-sensor parity indices.
"""

from typing import List, Optional
import numpy as np
import pandas as pd


class CrossSensorFeatureExtractor:
    """Extracts coupled cross-sensor interaction features and balance ratios."""

    @classmethod
    def extract_cross_sensor_suite(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Computes all supported cross-sensor features from available channels."""
        out = pd.DataFrame(index=df.index)

        # 1. Resolve key semantic channels
        rpm_col = None
        for c in ["engine_speed_rpm", "E1 RPM", "rpm", "engine_speed", "RPM", "Engine Speed"]:
            if c in df.columns:
                rpm_col = c
                break

        oil_p_col = None
        for c in ["oil_pressure_bar", "E1 OilP", "LO Pump Press"]:
            if c in df.columns:
                oil_p_col = c
                break

        map_col = None
        for c in ["manifold_pressure_bar", "intake_manifold_pressure", "MAP", "Charge Air Press."]:
            if c in df.columns:
                map_col = c
                break

        th_col = None
        for c in ["throttle_pct", "throttle_percent", "throttle_position", "TPS"]:
            if c in df.columns:
                th_col = c
                break

        fuel_col = None
        for c in ["fuel_flow_lph", "E1 FFlow", "fuel_flow_l_h", "Consumption L/H", "Fuel Flow"]:
            if c in df.columns:
                fuel_col = c
                break

        vib_col = None
        for c in ["vibration_g", "NormAc"]:
            if c in df.columns:
                vib_col = c
                break

        # 2. Cross Ratios:
        # A. MAP vs Throttle (Turbocharger Demand Response)
        if map_col and th_col:
            s_map = pd.to_numeric(df[map_col], errors="coerce").fillna(1.0)
            s_th = pd.to_numeric(df[th_col], errors="coerce").fillna(50.0).clip(lower=10.0) / 100.0
            out["map_to_throttle_ratio"] = (s_map / s_th).fillna(1.0)

        # B. Fuel Flow vs MAP (Air-Fuel Charge Delivery Coupling)
        if fuel_col and map_col:
            s_fuel = pd.to_numeric(df[fuel_col], errors="coerce").fillna(0.0)
            s_map = pd.to_numeric(df[map_col], errors="coerce").fillna(1.0).clip(lower=0.5)
            out["fuel_to_map_ratio"] = (s_fuel / s_map).fillna(0.0)

        # C. Vibration to RPM (Normalizes mechanical flutter against engine speed)
        if vib_col and rpm_col:
            s_vib = pd.to_numeric(df[vib_col], errors="coerce").fillna(0.0)
            s_rpm = pd.to_numeric(df[rpm_col], errors="coerce").fillna(1000.0).clip(lower=500.0) / 1000.0
            out["vibration_to_krpm_ratio"] = (s_vib / s_rpm).fillna(0.0)

        # D. Per-cylinder EGT Balance Ratios (Parity Index)
        egt_cols = [c for c in ["E1 EGT1", "E1 EGT2", "E1 EGT3", "E1 EGT4", "egt_1_c", "egt_2_c", "egt_3_c", "egt_4_c"] if c in df.columns]
        if len(egt_cols) >= 2:
            mean_egt = df[egt_cols].mean(axis=1).clip(lower=100.0)
            for c in egt_cols:
                out[f"{c}_balance_ratio"] = (df[c] / mean_egt).fillna(1.0)

        # E. Per-cylinder CHT Balance Ratios (Parity Index)
        cht_cols = [c for c in ["E1 CHT1", "E1 CHT2", "E1 CHT3", "E1 CHT4", "cht_1_c", "cht_2_c", "cht_3_c", "cht_4_c"] if c in df.columns]
        if len(cht_cols) >= 2:
            mean_cht = df[cht_cols].mean(axis=1).clip(lower=50.0)
            for c in cht_cols:
                out[f"{c}_balance_ratio"] = (df[c] / mean_cht).fillna(1.0)

        return out
