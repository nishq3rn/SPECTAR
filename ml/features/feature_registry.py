"""
PROJECT SPECTAR - Feature Registry & Manifest Management
Provides central registration, querying, and serialization of all engineering features.
"""

import json
import os
from typing import Dict, List, Optional, Any
import pandas as pd

from ml.features.feature_config import FeatureDefinition, FeatureCategory, WindowConfig


class FeatureRegistry:
    """Central registry tracking all engineered features, their formulas, provenance, and metadata."""

    def __init__(self):
        self._registry: Dict[str, FeatureDefinition] = {}

    def register(self, feature: FeatureDefinition) -> None:
        """Registers a feature definition into the registry."""
        self._registry[feature.feature_id] = feature

    def get(self, feature_id: str) -> Optional[FeatureDefinition]:
        """Retrieves a feature definition by ID."""
        return self._registry.get(feature_id)

    def list_all(self) -> List[FeatureDefinition]:
        """Returns all registered feature definitions."""
        return list(self._registry.values())

    def filter_by_category(self, category: FeatureCategory) -> List[FeatureDefinition]:
        """Returns features belonging to a specific category."""
        return [f for f in self._registry.values() if f.category == category]

    def to_dataframe(self) -> pd.DataFrame:
        """Converts registered features into a pandas DataFrame."""
        rows = []
        for f in self._registry.values():
            w_size = f.window.window_size if f.window else 1
            w_type = f.window.window_type if f.window else "INSTANTANEOUS"
            rows.append({
                "feature_id": f.feature_id,
                "feature_name": f.feature_name,
                "category": f.category.value,
                "description": f.description,
                "input_channels": "; ".join(f.input_channels),
                "semantic_inputs": "; ".join(f.semantic_inputs),
                "mathematical_formula": f.mathematical_formula,
                "physical_interpretation": f.physical_interpretation,
                "output_unit": f.output_unit,
                "window_length": w_size,
                "window_type": w_type,
                "is_causal": int(f.is_causal),
                "is_realtime_compatible": int(f.is_realtime_compatible),
                "requires_reference_model": int(f.requires_reference_model),
                "applicable_domains": "; ".join(f.applicable_domains),
                "computational_complexity": f.computational_complexity,
                "validation_status": "VALIDATED",
            })
        return pd.DataFrame(rows)

    def export_manifests(
        self,
        csv_path: str = "data/manifests/feature_registry.csv",
        json_path: str = "data/manifests/feature_registry.json",
    ) -> None:
        """Exports registry to both CSV and JSON formats."""
        df = self.to_dataframe()
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
        df.to_csv(csv_path, index=False)

        json_dict = {
            f.feature_id: {
                "name": f.feature_name,
                "category": f.category.value,
                "description": f.description,
                "inputs": f.input_channels,
                "semantic_inputs": f.semantic_inputs,
                "formula": f.mathematical_formula,
                "unit": f.output_unit,
                "is_causal": f.is_causal,
                "is_realtime": f.is_realtime_compatible,
                "requires_ref_model": f.requires_reference_model,
                "domains": f.applicable_domains,
                "complexity": f.computational_complexity,
            }
            for f in self._registry.values()
        }
        with open(json_path, "w") as f_json:
            json.dump(json_dict, f_json, indent=2)

    @classmethod
    def create_default_registry(cls) -> "FeatureRegistry":
        """Initializes and returns the official SPECTAR standard feature registry."""
        reg = cls()

        definitions = [
            # 1. Statistical Features
            FeatureDefinition(
                feature_id="FEAT_STAT_ROLL_MEAN_10",
                feature_name="rolling_mean_10",
                category=FeatureCategory.STATISTICAL,
                description="Causal rolling mean over 10 samples to filter high-frequency sensor flutter",
                input_channels=["<any_numeric_channel>"],
                semantic_inputs=["<any_semantic_input>"],
                mathematical_formula="mean(x[k-9:k])",
                physical_interpretation="Filtered baseline tracking of slow-moving thermodynamic states",
                output_unit="Same as input channel",
                window=WindowConfig(window_size=10),
            ),
            FeatureDefinition(
                feature_id="FEAT_STAT_ROLL_STD_10",
                feature_name="rolling_std_10",
                category=FeatureCategory.STATISTICAL,
                description="Causal rolling standard deviation over 10 samples measuring signal dispersion",
                input_channels=["<any_numeric_channel>"],
                semantic_inputs=["<any_semantic_input>"],
                mathematical_formula="sqrt(1/(N-1) * sum((x_i - x_bar)^2))",
                physical_interpretation="Unsteadiness, noise level, or localized perturbation amplitude",
                output_unit="Same as input channel",
                window=WindowConfig(window_size=10),
            ),
            FeatureDefinition(
                feature_id="FEAT_STAT_ROLL_RANGE_10",
                feature_name="rolling_range_10",
                category=FeatureCategory.STATISTICAL,
                description="Peak-to-peak amplitude range over 10 samples",
                input_channels=["<any_numeric_channel>"],
                semantic_inputs=["<any_semantic_input>"],
                mathematical_formula="max(x[k-9:k]) - min(x[k-9:k])",
                physical_interpretation="Hunting or oscillation envelope",
                output_unit="Same as input channel",
                window=WindowConfig(window_size=10),
            ),
            FeatureDefinition(
                feature_id="FEAT_STAT_ROLL_CV_10",
                feature_name="rolling_cv_10",
                category=FeatureCategory.STATISTICAL,
                description="Dimensionless coefficient of variation (relative dispersion)",
                input_channels=["<any_numeric_channel>"],
                semantic_inputs=["<any_semantic_input>"],
                mathematical_formula="std(x) / abs(mean(x))",
                physical_interpretation="Normalized signal flutter independent of operating magnitude",
                output_unit="ratio",
                window=WindowConfig(window_size=10),
            ),

            # 2. Temporal Features
            FeatureDefinition(
                feature_id="FEAT_TEMP_FIRST_DIFF",
                feature_name="first_difference",
                category=FeatureCategory.TEMPORAL,
                description="First backward difference delta x = x[k] - x[k-1]",
                input_channels=["<any_numeric_channel>"],
                semantic_inputs=["<any_semantic_input>"],
                mathematical_formula="x[k] - x[k-1]",
                physical_interpretation="Sample-to-sample impulse or step displacement",
                output_unit="Same as input channel",
            ),
            FeatureDefinition(
                feature_id="FEAT_TEMP_RATE_OF_CHANGE",
                feature_name="rate_of_change",
                category=FeatureCategory.TEMPORAL,
                description="Causal time derivative dx/dt",
                input_channels=["<channel>", "timestamp"],
                semantic_inputs=["<channel>", "time_sec"],
                mathematical_formula="(x[k] - x[k-1]) / dt",
                physical_interpretation="Instantaneous physical velocity of thermal or pressure transitions",
                output_unit="unit/sec",
            ),
            FeatureDefinition(
                feature_id="FEAT_TEMP_LINEAR_TREND_10",
                feature_name="rolling_linear_trend_10",
                category=FeatureCategory.TEMPORAL,
                description="Linear regression slope over past 10 samples",
                input_channels=["<any_numeric_channel>"],
                semantic_inputs=["<any_semantic_input>"],
                mathematical_formula="cov(k, x) / var(k)",
                physical_interpretation="Directional thermal runaway or degradation slope",
                output_unit="unit/sample",
                window=WindowConfig(window_size=10),
            ),

            # 3. Thermal Features
            FeatureDefinition(
                feature_id="FEAT_THERM_CHT_SPREAD",
                feature_name="cht_spread_c",
                category=FeatureCategory.THERMAL,
                description="Multi-cylinder head temperature dispersion",
                input_channels=["E1 CHT1..4", "cht_1..4_c"],
                semantic_inputs=["cht_1_c", "cht_2_c", "cht_3_c", "cht_4_c"],
                mathematical_formula="max(CHT_1..4) - min(CHT_1..4)",
                physical_interpretation="Thermal asymmetry indicating uneven cooling or cylinder misbalance",
                output_unit="°C",
            ),
            FeatureDefinition(
                feature_id="FEAT_THERM_EGT_SPREAD",
                feature_name="egt_spread_c",
                category=FeatureCategory.THERMAL,
                description="Multi-cylinder exhaust gas temperature dispersion",
                input_channels=["E1 EGT1..4", "egt_1..4_c"],
                semantic_inputs=["egt_1_c", "egt_2_c", "egt_3_c", "egt_4_c"],
                mathematical_formula="max(EGT_1..4) - min(EGT_1..4)",
                physical_interpretation="Combustion parity indicator (injector coking or misfire detection)",
                output_unit="°C",
            ),
            FeatureDefinition(
                feature_id="FEAT_THERM_EGT_TO_CHT_RATIO",
                feature_name="egt_to_cht_ratio",
                category=FeatureCategory.THERMAL,
                description="Ratio of exhaust gas temperature to cylinder head temperature",
                input_channels=["egt_avg_c", "cht_avg_c"],
                semantic_inputs=["egt_avg_c", "cht_avg_c"],
                mathematical_formula="T_egt / T_cht",
                physical_interpretation="Combustion enthalpy release versus metal heat absorption",
                output_unit="ratio",
            ),
            FeatureDefinition(
                feature_id="FEAT_THERM_OIL_COOLANT_DIFF",
                feature_name="oil_to_coolant_diff_c",
                category=FeatureCategory.THERMAL,
                description="Temperature differential between oil sump and coolant jacket",
                input_channels=["oil_temperature_c", "coolant_temperature_c"],
                semantic_inputs=["oil_temperature_c", "coolant_temperature_c"],
                mathematical_formula="T_oil - T_cool",
                physical_interpretation="Oil cooler heat exchanger performance and bearing friction dissipation",
                output_unit="°C",
            ),
            FeatureDefinition(
                feature_id="FEAT_THERM_COOLANT_AMBIENT_LIFT",
                feature_name="coolant_to_ambient_lift_c",
                category=FeatureCategory.THERMAL,
                description="Radiator heat rejection temperature driving potential",
                input_channels=["coolant_temperature_c", "ambient_temperature_c"],
                semantic_inputs=["coolant_temperature_c", "ambient_temperature_c"],
                mathematical_formula="T_cool - T_amb",
                physical_interpretation="Radiator fouling index (expands when radiator core is obstructed)",
                output_unit="°C",
            ),

            # 4. Mechanical Features
            FeatureDefinition(
                feature_id="FEAT_MECH_RPM_STABILITY",
                feature_name="rpm_stability_cv_10",
                category=FeatureCategory.MECHANICAL,
                description="Crankshaft angular velocity stability coefficient",
                input_channels=["engine_speed_rpm", "E1 RPM", "rpm"],
                semantic_inputs=["engine_speed_rpm"],
                mathematical_formula="std(RPM_10) / mean(RPM_10)",
                physical_interpretation="Constant-speed governor speed-holding stability",
                output_unit="ratio",
                window=WindowConfig(window_size=10),
            ),
            FeatureDefinition(
                feature_id="FEAT_MECH_ROTATIONAL_ACCEL",
                feature_name="rotational_accel_rad_s2",
                category=FeatureCategory.MECHANICAL,
                description="Crankshaft angular acceleration d(omega)/dt",
                input_channels=["engine_speed_rpm", "time_sec"],
                semantic_inputs=["engine_speed_rpm", "time_sec"],
                mathematical_formula="d(omega)/dt",
                physical_interpretation="Dynamic rotational torque imbalance between engine and propeller",
                output_unit="rad/s^2",
            ),
            FeatureDefinition(
                feature_id="FEAT_MECH_VIBRATION_RMS",
                feature_name="vibration_rms_10",
                category=FeatureCategory.MECHANICAL,
                description="Rolling root-mean-square structural vibration amplitude",
                input_channels=["vibration_g"],
                semantic_inputs=["vibration_g"],
                mathematical_formula="sqrt(mean(v^2))",
                physical_interpretation="Mechanical severity and unbalance energy",
                output_unit="g",
                window=WindowConfig(window_size=10),
            ),

            # 5. Pressure Features
            FeatureDefinition(
                feature_id="FEAT_PRES_BOOST_RATIO",
                feature_name="boost_pressure_ratio",
                category=FeatureCategory.PRESSURE,
                description="Turbocharger compressor pressure ratio P_im / P_amb",
                input_channels=["manifold_pressure_bar", "ambient_pressure_bar"],
                semantic_inputs=["manifold_pressure_bar", "ambient_pressure_bar"],
                mathematical_formula="P_im / P_amb",
                physical_interpretation="Turbocharger boost generation and air intake health",
                output_unit="ratio",
            ),
            FeatureDefinition(
                feature_id="FEAT_PRES_OIL_PRESSURE_TO_RPM",
                feature_name="oil_pressure_to_rpm_ratio",
                category=FeatureCategory.PRESSURE,
                description="Normalized lubrication gallery pressure delivery index",
                input_channels=["oil_pressure_bar", "engine_speed_rpm"],
                semantic_inputs=["oil_pressure_bar", "engine_speed_rpm"],
                mathematical_formula="P_oil / (RPM / 1000)",
                physical_interpretation="Positive displacement pump hydraulic delivery versus bearing clearance",
                output_unit="bar/kRPM",
            ),

            # 6. Fuel Features
            FeatureDefinition(
                feature_id="FEAT_FUEL_FLOW_PER_KRPM",
                feature_name="fuel_per_krpm",
                category=FeatureCategory.FUEL,
                description="Fuel delivery volume normalized by engine rotational speed",
                input_channels=["fuel_flow_lph", "engine_speed_rpm"],
                semantic_inputs=["fuel_flow_lph", "engine_speed_rpm"],
                mathematical_formula="(Fuel_Lph) / (RPM / 1000)",
                physical_interpretation="Proportional to common-rail fuel injection mass per stroke",
                output_unit="L/(h*kRPM)",
            ),

            # 7. Operating-Condition Features
            FeatureDefinition(
                feature_id="FEAT_COND_REGIME",
                feature_name="operating_regime",
                category=FeatureCategory.OPERATING_CONDITION,
                description="Discrete engine operational flight phase (IDLE, CLIMB, CRUISE, LOITER, DESCENT, TAKEOFF)",
                input_channels=["engine_speed_rpm", "throttle_pct"],
                semantic_inputs=["engine_speed_rpm", "throttle_pct"],
                mathematical_formula="RegimeDecisionTree(RPM, Throttle, RoC)",
                physical_interpretation="Operating condition context for state conditioning",
                output_unit="categorical",
            ),
            FeatureDefinition(
                feature_id="FEAT_COND_CHT_RESIDUAL",
                feature_name="cht_avg_c_cond_residual",
                category=FeatureCategory.OPERATING_CONDITION,
                description="Cylinder head temperature deviation from expected regime baseline",
                input_channels=["cht_avg_c", "operating_regime"],
                semantic_inputs=["cht_avg_c", "operating_regime"],
                mathematical_formula="T_cht - Baseline(Regime)",
                physical_interpretation="Load-conditioned thermal anomaly indicator",
                output_unit="°C",
            ),
            FeatureDefinition(
                feature_id="FEAT_COND_OIL_P_RESIDUAL",
                feature_name="oil_pressure_bar_cond_residual",
                category=FeatureCategory.OPERATING_CONDITION,
                description="Oil pressure deviation from expected regime baseline",
                input_channels=["oil_pressure_bar", "operating_regime"],
                semantic_inputs=["oil_pressure_bar", "operating_regime"],
                mathematical_formula="P_oil - Baseline(Regime)",
                physical_interpretation="Load-conditioned lubrication failure indicator",
                output_unit="bar",
            ),

            # 8. Cross-Sensor Features
            FeatureDefinition(
                feature_id="FEAT_CROSS_MAP_TO_THROTTLE",
                feature_name="map_to_throttle_ratio",
                category=FeatureCategory.CROSS_SENSOR,
                description="Intake manifold pressure normalized by throttle lever demand",
                input_channels=["manifold_pressure_bar", "throttle_pct"],
                semantic_inputs=["manifold_pressure_bar", "throttle_pct"],
                mathematical_formula="P_im / (Throttle / 100)",
                physical_interpretation="Turbocharger wastegate control and throttle plate responsiveness",
                output_unit="bar/ratio",
            ),
            FeatureDefinition(
                feature_id="FEAT_CROSS_FUEL_TO_MAP",
                feature_name="fuel_to_map_ratio",
                category=FeatureCategory.CROSS_SENSOR,
                description="Fuel flow rate normalized by manifold boost pressure",
                input_channels=["fuel_flow_lph", "manifold_pressure_bar"],
                semantic_inputs=["fuel_flow_lph", "manifold_pressure_bar"],
                mathematical_formula="Fuel_Flow / P_im",
                physical_interpretation="Fuel injection charge delivery coupling with air boost",
                output_unit="L/(h*bar)",
            ),

            # 9. Reference-Engine Physics Model Residual Features
            FeatureDefinition(
                feature_id="FEAT_REF_RPM_RESIDUAL",
                feature_name="rpm_model_residual",
                category=FeatureCategory.REFERENCE_MODEL,
                description="Engine speed deviation from Austro AE330 governor prediction",
                input_channels=["engine_speed_rpm", "throttle_pct"],
                semantic_inputs=["engine_speed_rpm", "throttle_pct"],
                mathematical_formula="RPM_measured - RPM_AE330(Throttle)",
                physical_interpretation="Propeller governor mismatch or mechanical loading anomaly",
                output_unit="RPM",
                requires_reference_model=True,
                applicable_domains=["synthetic_ae330", "ngafid_fleet", "root_engine_dataset"],
            ),
            FeatureDefinition(
                feature_id="FEAT_REF_MAP_RESIDUAL",
                feature_name="map_model_residual",
                category=FeatureCategory.REFERENCE_MODEL,
                description="Manifold pressure deviation from Austro AE330 turbo model prediction",
                input_channels=["manifold_pressure_bar", "throttle_pct", "engine_speed_rpm"],
                semantic_inputs=["manifold_pressure_bar", "throttle_pct", "engine_speed_rpm"],
                mathematical_formula="MAP_measured - MAP_AE330(Throttle, RPM, Alt)",
                physical_interpretation="Turbocharger boost tracking discrepancy or intake duct restriction",
                output_unit="bar",
                requires_reference_model=True,
                applicable_domains=["synthetic_ae330", "ngafid_fleet", "root_engine_dataset"],
            ),
            FeatureDefinition(
                feature_id="FEAT_REF_OIL_P_RESIDUAL",
                feature_name="oil_pressure_model_residual",
                category=FeatureCategory.REFERENCE_MODEL,
                description="Oil pressure deviation from Austro AE330 Hagen-Poiseuille hydraulic model",
                input_channels=["oil_pressure_bar", "engine_speed_rpm", "oil_temperature_c"],
                semantic_inputs=["oil_pressure_bar", "engine_speed_rpm", "oil_temperature_c"],
                mathematical_formula="P_oil_measured - P_oil_AE330(RPM, T_oil)",
                physical_interpretation="Bearing clearance degradation or pressure relief valve bypass failure",
                output_unit="bar",
                requires_reference_model=True,
                applicable_domains=["synthetic_ae330", "ngafid_fleet", "root_engine_dataset"],
            ),
        ]

        for d in definitions:
            reg.register(d)

        return reg
