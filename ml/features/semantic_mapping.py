"""
PROJECT SPECTAR - Sensor Semantic Mapping Layer
Provides standardized semantic aliases for heterogeneous engine measurements
while strictly preserving original source column names and units.
"""

import os
from typing import Dict, List, Optional, Any
import pandas as pd


class SensorSemanticMapper:
    """Translates source-specific sensor columns into standardized physical semantics."""

    # Master Semantic Dictionary across all audited sources
    # Format: dataset_id -> {source_column: (semantic_name, unit, physical_description, is_realtime)}
    SEMANTIC_CATALOG: Dict[str, Dict[str, Dict[str, Any]]] = {
        "ngafid_fleet": {
            "E1 RPM": {
                "semantic": "engine_speed_rpm",
                "unit": "RPM",
                "meaning": "Crankshaft angular velocity (direct drive propeller)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "E1 FFlow": {
                "semantic": "fuel_flow_lph",
                "unit": "L/h",
                "meaning": "Engine fuel volumetric flow rate (converted from GPH)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "E1 OilT": {
                "semantic": "oil_temperature_c",
                "unit": "°C",
                "meaning": "Engine lubrication oil sump temperature (converted from °F)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "E1 OilP": {
                "semantic": "oil_pressure_bar",
                "unit": "bar",
                "meaning": "Lubrication main gallery gauge pressure (converted from PSI)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "E1 CHT1": {
                "semantic": "cht_1_c",
                "unit": "°C",
                "meaning": "Cylinder 1 head metal temperature (converted from °F)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "E1 CHT2": {
                "semantic": "cht_2_c",
                "unit": "°C",
                "meaning": "Cylinder 2 head metal temperature (converted from °F)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "E1 CHT3": {
                "semantic": "cht_3_c",
                "unit": "°C",
                "meaning": "Cylinder 3 head metal temperature (converted from °F)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "E1 CHT4": {
                "semantic": "cht_4_c",
                "unit": "°C",
                "meaning": "Cylinder 4 head metal temperature (converted from °F)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "E1 EGT1": {
                "semantic": "egt_1_c",
                "unit": "°C",
                "meaning": "Cylinder 1 exhaust gas runner temperature (converted from °F)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "E1 EGT2": {
                "semantic": "egt_2_c",
                "unit": "°C",
                "meaning": "Cylinder 2 exhaust gas runner temperature (converted from °F)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "E1 EGT3": {
                "semantic": "egt_3_c",
                "unit": "°C",
                "meaning": "Cylinder 3 exhaust gas runner temperature (converted from °F)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "E1 EGT4": {
                "semantic": "egt_4_c",
                "unit": "°C",
                "meaning": "Cylinder 4 exhaust gas runner temperature (converted from °F)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "AltMSL": {
                "semantic": "altitude_m",
                "unit": "m",
                "meaning": "Barometric pressure altitude above MSL (converted from ft)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "IAS": {
                "semantic": "indicated_airspeed_mps",
                "unit": "m/s",
                "meaning": "Indicated flight airspeed from pitot-static system (converted from knots)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "OAT": {
                "semantic": "ambient_temperature_c",
                "unit": "°C",
                "meaning": "Outside air ambient temperature",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
        },
        "root_engine_dataset": {
            "rpm": {
                "semantic": "engine_speed_rpm",
                "unit": "RPM",
                "meaning": "Crankshaft rotational velocity",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "throttle_percent": {
                "semantic": "throttle_pct",
                "unit": "%",
                "meaning": "Power lever demand percentage",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "engine_load_percent": {
                "semantic": "engine_load_pct",
                "unit": "%",
                "meaning": "Calculated mechanical load percentage",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "cht_c": {
                "semantic": "cht_avg_c",
                "unit": "°C",
                "meaning": "Cylinder head metal temperature",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "egt_c": {
                "semantic": "egt_avg_c",
                "unit": "°C",
                "meaning": "Exhaust gas manifold temperature",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "oil_pressure_bar": {
                "semantic": "oil_pressure_bar",
                "unit": "bar",
                "meaning": "Lubrication gallery pressure",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "oil_temperature_c": {
                "semantic": "oil_temperature_c",
                "unit": "°C",
                "meaning": "Lubrication oil sump temperature",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "fuel_flow_l_h": {
                "semantic": "fuel_flow_lph",
                "unit": "L/h",
                "meaning": "Fuel volumetric consumption rate",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "fuel_pressure_bar": {
                "semantic": "fuel_pressure_bar",
                "unit": "bar",
                "meaning": "Low/high pressure fuel line pressure",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "vibration_g": {
                "semantic": "vibration_g",
                "unit": "g",
                "meaning": "Engine block structural vibration acceleration",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "ambient_temperature_c": {
                "semantic": "ambient_temperature_c",
                "unit": "°C",
                "meaning": "Outside ambient air temperature",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "ambient_pressure_hpa": {
                "semantic": "ambient_pressure_bar",
                "unit": "bar",
                "meaning": "Atmospheric barometric pressure (hPa converted to bar)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
        },
        "liu_ice": {
            "engine_speed": {
                "semantic": "engine_speed_rpm",
                "unit": "RPM",
                "meaning": "Automotive engine crankshaft velocity",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "throttle_position": {
                "semantic": "throttle_pct",
                "unit": "%",
                "meaning": "Throttle plate opening percentage",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "intake_manifold_pressure": {
                "semantic": "manifold_pressure_bar",
                "unit": "bar",
                "meaning": "Intake manifold absolute charge pressure (Pa converted to bar)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "air_mass_flow": {
                "semantic": "mass_air_flow_kg_s",
                "unit": "kg/s",
                "meaning": "Intake air mass flow rate",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "injected_fuel_mass": {
                "semantic": "fuel_mass_per_cycle_mg",
                "unit": "mg/cycle",
                "meaning": "Fuel injection quantity per cylinder per cycle",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "ambient_pressure": {
                "semantic": "ambient_pressure_bar",
                "unit": "bar",
                "meaning": "Atmospheric pressure (Pa converted to bar)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "ambient_temperature": {
                "semantic": "ambient_temperature_c",
                "unit": "°C",
                "meaning": "Ambient testbed temperature (K converted to °C)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
        },
        "engine_fault_db": {
            "RPM": {
                "semantic": "engine_speed_rpm",
                "unit": "RPM",
                "meaning": "Dyno engine speed",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "TPS": {
                "semantic": "throttle_pct",
                "unit": "%",
                "meaning": "Throttle position sensor percentage",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "MAP": {
                "semantic": "manifold_pressure_bar",
                "unit": "bar",
                "meaning": "Manifold absolute pressure (kPa converted to bar)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "Power": {
                "semantic": "brake_power_kw",
                "unit": "kW",
                "meaning": "Dynamometer brake power",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "Consumption L/H": {
                "semantic": "fuel_flow_lph",
                "unit": "L/h",
                "meaning": "Volumetric fuel consumption rate",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "Lambda": {
                "semantic": "lambda_ratio",
                "unit": "ratio",
                "meaning": "Exhaust gas excess air equivalence ratio",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
        },
        "marine_engine": {
            "Engine Speed": {
                "semantic": "engine_speed_rpm",
                "unit": "RPM",
                "meaning": "Marine diesel crankshaft rotational velocity",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "Charge Air Press.": {
                "semantic": "manifold_pressure_bar",
                "unit": "bar",
                "meaning": "Turbocharged charge air pressure",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "Fuel Flow": {
                "semantic": "fuel_flow_lph",
                "unit": "L/h",
                "meaning": "Fuel volumetric delivery rate",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "No.1 Exh.Gas Temp.": {
                "semantic": "egt_1_c",
                "unit": "°C",
                "meaning": "Cylinder 1 exhaust gas temperature",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "No.2 Exh.Gas Temp.": {
                "semantic": "egt_2_c",
                "unit": "°C",
                "meaning": "Cylinder 2 exhaust gas temperature",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "No.3 Exh.Gas Temp.": {
                "semantic": "egt_3_c",
                "unit": "°C",
                "meaning": "Cylinder 3 exhaust gas temperature",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "Cooling Water Out": {
                "semantic": "coolant_temperature_c",
                "unit": "°C",
                "meaning": "Engine coolant jacket outlet temperature",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "LO Pump Press": {
                "semantic": "oil_pressure_bar",
                "unit": "bar",
                "meaning": "Lubricating oil pump discharge pressure",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
        },
        "synthetic_ae330": {
            "engine_rpm": {
                "semantic": "engine_speed_rpm",
                "unit": "RPM",
                "meaning": "Simulated crankshaft speed (measured)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "engine_rpm_gt": {
                "semantic": "engine_speed_rpm_gt",
                "unit": "RPM",
                "meaning": "Simulated crankshaft speed (ground truth)",
                "data_type": "float64",
                "realtime": False,
                "target_engine_available": True,
            },
            "manifold_pressure_bar": {
                "semantic": "manifold_pressure_bar",
                "unit": "bar",
                "meaning": "Simulated manifold absolute pressure (measured)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "manifold_pressure_bar_gt": {
                "semantic": "manifold_pressure_bar_gt",
                "unit": "bar",
                "meaning": "Simulated manifold absolute pressure (ground truth)",
                "data_type": "float64",
                "realtime": False,
                "target_engine_available": True,
            },
            "throttle_pct": {
                "semantic": "throttle_pct",
                "unit": "%",
                "meaning": "FADEC throttle lever command",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "fuel_flow_lph": {
                "semantic": "fuel_flow_lph",
                "unit": "L/h",
                "meaning": "Jet A-1 fuel consumption rate (measured)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "fuel_flow_lph_gt": {
                "semantic": "fuel_flow_lph_gt",
                "unit": "L/h",
                "meaning": "Jet A-1 fuel consumption rate (ground truth)",
                "data_type": "float64",
                "realtime": False,
                "target_engine_available": True,
            },
            "cht_avg_c": {
                "semantic": "cht_avg_c",
                "unit": "°C",
                "meaning": "Average cylinder head temperature (measured)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "egt_avg_c": {
                "semantic": "egt_avg_c",
                "unit": "°C",
                "meaning": "Average exhaust gas temperature (measured)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "coolant_temp_c": {
                "semantic": "coolant_temperature_c",
                "unit": "°C",
                "meaning": "Engine coolant jacket temperature (measured)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "oil_temperature_c": {
                "semantic": "oil_temperature_c",
                "unit": "°C",
                "meaning": "Engine oil temperature (measured)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "oil_pressure_bar": {
                "semantic": "oil_pressure_bar",
                "unit": "bar",
                "meaning": "Lubrication gallery pressure (measured)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "brake_power_kw": {
                "semantic": "brake_power_kw",
                "unit": "kW",
                "meaning": "Shaft brake mechanical power (measured)",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "power_reserve_kw": {
                "semantic": "power_reserve_kw",
                "unit": "kW",
                "meaning": "Surplus climb/maneuver power above level flight",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
            "vibration_g": {
                "semantic": "vibration_g",
                "unit": "g",
                "meaning": "Simulated structural vibration acceleration",
                "data_type": "float64",
                "realtime": True,
                "target_engine_available": True,
            },
        },
    }

    @classmethod
    def get_semantic_mapping(cls, dataset_id: str) -> Dict[str, str]:
        """Returns dictionary of {source_col: semantic_name} for the dataset."""
        cat = cls.SEMANTIC_CATALOG.get(dataset_id, {})
        return {col: info["semantic"] for col, info in cat.items()}

    @classmethod
    def get_source_column(cls, dataset_id: str, semantic_name: str) -> Optional[str]:
        """Returns the source column name corresponding to a semantic name."""
        cat = cls.SEMANTIC_CATALOG.get(dataset_id, {})
        for col, info in cat.items():
            if info["semantic"] == semantic_name:
                return col
        return None

    @classmethod
    def create_semantic_view(cls, df: pd.DataFrame, dataset_id: str) -> pd.DataFrame:
        """
        Returns a DataFrame view where standardized semantic columns are added
        alongside the original source columns (source columns are NEVER deleted).
        """
        df_out = df.copy()
        cat = cls.SEMANTIC_CATALOG.get(dataset_id, {})
        for col, info in cat.items():
            sem = info["semantic"]
            if col in df.columns and sem not in df_out.columns:
                df_out[sem] = df[col]
        return df_out

    @classmethod
    def export_manifest(cls, output_path: str = "data/manifests/semantic_feature_mapping.csv") -> pd.DataFrame:
        """Compiles and exports the machine-readable semantic feature mapping manifest."""
        records = []
        for d_id, cols in cls.SEMANTIC_CATALOG.items():
            for s_col, info in cols.items():
                records.append({
                    "dataset_id": d_id,
                    "source_column": s_col,
                    "semantic_name": info["semantic"],
                    "unit": info["unit"],
                    "data_type": info["data_type"],
                    "physical_meaning": info["meaning"],
                    "is_realtime_compatible": int(info["realtime"]),
                    "target_engine_available": int(info["target_engine_available"]),
                })
        df_manifest = pd.DataFrame(records)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df_manifest.to_csv(output_path, index=False)
        return df_manifest
