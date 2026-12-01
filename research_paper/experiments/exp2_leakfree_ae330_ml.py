#!/usr/bin/env python3
"""
SPECTAR Research Experiment Suite 2:
Rigorous Leak-Free Multi-Trajectory AE330 Machine Learning, Feature Ablation,
Calibration, Cross-Channel Sensor-vs-Physical Disambiguation, and Conflict-Aware Fusion.

Enforces strictly:
- Zero *_gt leakage columns verified via FeatureLeakageAuditor
- Zero pre-onset contamination (is_anomaly == 0 strictly labeled NOMINAL)
- Zero cross-flight leakage (StratifiedGroupKFold / GroupKFold grouped by flight_id)
- Causal strictly backward rolling features within each flight
- Unseen-channel zero-shot holdout for Sensor-vs-Physical fault isolation
- Native NaN-masked graceful degradation for SPARSE_GA airframes (no MAP/Coolant)
- Quantitative evaluation of DempsterShaferStrategy vs WeightedBayesian vs ConsensusHybrid

Saves all metrics to research_paper/results/exp2_leakfree_ae330_ml.json
"""

import json
import math
import time
import sys
from pathlib import Path
from typing import Dict, List, Any, Tuple

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import StratifiedGroupKFold, GroupKFold
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from digital_twin.simulation.reference_engine import ReferenceEngineAE330
from digital_twin.simulation.fault_models import FaultConfig, FaultInjectionEngine
from digital_twin.simulation.engine_dynamics import EngineDynamicSimulator
from ml.features.leakage_audit import FeatureLeakageAuditor
from ml.evaluation.calibration import CalibrationEvaluator
from diagnostics.evidence.evidence_schema import (
    DiagnosticEvidenceItem,
    EvidenceProvenance,
    EvidenceSourceType,
    EvidencePolarity,
)
from diagnostics.fusion.fusion_strategies import (
    DempsterShaferStrategy,
    WeightedBayesianStrategy,
    ConsensusHybridStrategy,
)
from research_paper.experiments.exp1_observer_and_physics import (
    ThermalEKFObserver,
    fit_calibrated_algebraic_mvem,
    build_flight_profile,
    interpolate_profile,
)

OUT_DIR = ROOT / "research_paper" / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)

RAW_COLS = [
    "engine_rpm", "throttle_pct", "ambient_pressure_bar", "ambient_temp_c",
    "indicated_airspeed_mps", "manifold_pressure_bar", "coolant_temp_c",
    "oil_temperature_c", "oil_pressure_bar", "fuel_flow_lph",
    "cht_1_c", "cht_2_c", "cht_3_c", "cht_4_c",
    "egt_1_c", "egt_2_c", "egt_3_c", "egt_4_c",
    "vibration_g",
]


def simulate_ae330_corpus() -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Generates 56 randomized dynamic AE330 flights (dt=1.0s, duration=220s):
      - 10 NOMINAL
      - 30 PHYSICAL_ENGINE_FAULT (5 each of 6 fault classes)
      - 16 SENSOR_MEASUREMENT_FAULT (4 each across egt_3_c, cht_2_c, manifold_pressure_bar, oil_pressure_bar)
    Computes causal rolling features, algebraic residuals, EKF thermal innovations,
    multi-cylinder dispersions, and cross-channel consistency indices strictly without leakage.
    """
    rng = np.random.default_rng(4242)
    ref = ReferenceEngineAE330()
    cal_alg = fit_calibrated_algebraic_mvem()
    dt = 1.0
    duration = 220.0
    n_steps = int(duration / dt)

    flight_specs = []
    # 10 Nominal
    for i in range(10):
        flight_specs.append((f"NOM_{i:02d}", "NOMINAL", "NONE", None, None, float(rng.uniform(-10.0, 24.0)), 1000 + i))

    # 30 Physical faults (5 per fault)
    phys_defs = [
        ("COOLANT_LEAK", "coolant", "LINEAR_RAMP"),
        ("RADIATOR_FOULING", "radiator", "LINEAR_RAMP"),
        ("CYLINDER_3_MISFIRE", "cylinder_3", "STEP"),
        ("INJECTOR_3_COKING", "cylinder_3", "LINEAR_RAMP"),
        ("OIL_PRESSURE_LOSS", "lubrication", "STEP"),
        ("INTAKE_RESTRICTION", "intake_filter", "LINEAR_RAMP"),
    ]
    idx = 0
    for f_id, comp, prog in phys_defs:
        for k in range(5):
            onset = float(rng.uniform(65.0, 125.0))
            sev = float(rng.uniform(0.55, 1.0))
            fc = FaultConfig(f_id, "PHYSICAL_ENGINE_FAULT", comp, onset, prog, 20.0 if prog == "LINEAR_RAMP" else 1.0, sev)
            disa = float(rng.uniform(0.0, 22.0)) if f_id == "RADIATOR_FOULING" else float(rng.uniform(-10.0, 22.0))
            flight_specs.append((f"PHYS_{f_id}_{k:02d}", f_id, "PHYSICAL_ENGINE_FAULT", comp, fc, disa, 2000 + idx))
            idx += 1

    # 16 Sensor faults across 4 physically distinct channels (Bias / Drift / Stuck / Noise)
    sens_defs = [
        ("egt_3_c", "EGT_3_SENSOR_DRIFT", 0.0, 1.8),
        ("egt_3_c", "EGT_3_SENSOR_BIAS", 120.0, 0.0),
        ("egt_3_c", "EGT_3_SENSOR_NOISE", 0.0, 0.0),
        ("egt_3_c", "EGT_3_SENSOR_STUCK", 0.0, 0.0),
        ("cht_2_c", "CHT_2_SENSOR_DRIFT", 0.0, 0.65),
        ("cht_2_c", "CHT_2_SENSOR_BIAS", 38.0, 0.0),
        ("cht_2_c", "CHT_2_SENSOR_NOISE", 0.0, 0.0),
        ("cht_2_c", "CHT_2_SENSOR_STUCK", 0.0, 0.0),
        ("manifold_pressure_bar", "MAP_SENSOR_DRIFT", 0.0, 0.008),
        ("manifold_pressure_bar", "MAP_SENSOR_BIAS", 0.45, 0.0),
        ("manifold_pressure_bar", "MAP_SENSOR_BIAS", -0.45, 0.0),
        ("manifold_pressure_bar", "MAP_SENSOR_STUCK", 0.0, 0.0),
        ("oil_pressure_bar", "OILP_SENSOR_DRIFT", 0.0, -0.015),
        ("oil_pressure_bar", "OILP_SENSOR_BIAS", -0.85, 0.0),
        ("oil_pressure_bar", "OILP_SENSOR_BIAS", 1.15, 0.0),
        ("oil_pressure_bar", "OILP_SENSOR_STUCK", 0.0, 0.0),
    ]
    for s_i, (ch, fid, bias, drift) in enumerate(sens_defs):
        onset = float(rng.uniform(70.0, 120.0))
        sev = float(rng.uniform(0.70, 1.0))
        fc = FaultConfig(fid, "SENSOR_MEASUREMENT_FAULT", ch, onset, "STEP", 1.0, sev, bias_magnitude=bias, drift_rate_per_sec=drift)
        flight_specs.append((f"SENS_{s_i:02d}_{fid}", "SENSOR_FAULT", "SENSOR_MEASUREMENT_FAULT", ch, fc, float(rng.uniform(-8.0, 20.0)), 3000 + s_i))

    all_rows = []
    pre_onset_rows_contaminated = 0
    total_fault_flight_rows = 0

    for f_idx, (fname, f_class, fault_domain, target_ch, fc, disa, seed) in enumerate(flight_specs):
        f_rng = np.random.default_rng(seed)
        prof = build_flight_profile(f_rng, duration=duration)
        fault_eng = FaultInjectionEngine([fc] if fc else [])
        sim = EngineDynamicSimulator(ref, fault_eng, delta_t_isa_k=disa, random_seed=seed)
        a0, s0, th0 = interpolate_profile(prof, 0.0)
        sim.set_settled_operating_point(a0, s0, th0)
        ekf = ThermalEKFObserver(mismatch_seed=f_idx, dt=dt)
        stuck_val = None

        for step_k in range(n_steps):
            t = step_k * dt
            alt, ias, th = interpolate_profile(prof, t)
            gt, meas, meta = sim.step(dt, alt, ias, th)
            is_anom = int(meta["is_anomaly"])

            # Support transducer STUCK/FREEZE simulation cleanly at measurement output
            if fc and "STUCK" in fc.fault_id and t >= fc.onset_time_sec:
                if stuck_val is None:
                    stuck_val = float(meas[target_ch])
                meas[target_ch] = stuck_val
                is_anom = 1
            elif fc and "NOISE" in fc.fault_id and target_ch in ("manifold_pressure_bar", "oil_pressure_bar"):
                # Base simulator uses 5.0 * sev stdev which is realistic for CHT/EGT but huge for bar; nothing extra needed
                pass

            if fc:
                total_fault_flight_rows += 1
                if is_anom == 0:
                    pre_onset_rows_contaminated += 1

            rpm = float(meas["engine_rpm"])
            amb_t = float(meas["ambient_temp_c"])
            amb_p = float(meas["ambient_pressure_bar"])
            map_b = float(meas["manifold_pressure_bar"])
            cool = float(meas["coolant_temp_c"])
            oil_t = float(meas["oil_temperature_c"])
            oil_p = float(meas["oil_pressure_bar"])
            fuel = float(meas["fuel_flow_lph"])
            chts = [float(meas[f"cht_{j}_c"]) for j in range(1, 5)]
            egts = [float(meas[f"egt_{j}_c"]) for j in range(1, 5)]
            cht_avg = float(np.mean(chts))
            egt_avg = float(np.mean(egts))

            # Calibrated algebraic surrogate predictions
            X_in = np.array([[th, amb_p, amb_t, rpm, ias]])
            alg_cht = float(cal_alg["models"]["cht"].predict(X_in)[0])
            alg_cool = float(cal_alg["models"]["cool"].predict(X_in)[0])
            alg_oil = float(cal_alg["models"]["oil"].predict(X_in)[0])
            alg_egt = float(cal_alg["models"]["egt"].predict(X_in)[0])
            alg_oilp = float(cal_alg["models"]["oilp"].predict(X_in)[0])
            alg_map = float(cal_alg["models"]["map"].predict(X_in)[0])

            # Coupled 3-node EKF thermal observer
            eo = ekf.step(dt, rpm, fuel, amb_t, amb_p, ias, egt_avg, cht_avg, cool, oil_t, th)

            # Skip initial 5s settling buffer cleanly
            if t < 5.0:
                continue

            # Scale-invariant multi-cylinder & cross-channel consistency indices (critical for unseen-channel sensor vs plant!)
            cht_med = float(np.median(chts))
            egt_med = float(np.median(egts))
            cht_max_dev_med = float(np.max(np.abs(np.array(chts) - cht_med)))
            egt_max_dev_med = float(np.max(np.abs(np.array(egts) - egt_med)))
            cht_spread = float(max(chts) - min(chts))
            egt_spread = float(max(egts) - min(egts))

            # OilP cross-consistency vs thermal state & EKF
            z_oilp = (oil_p - eo["pred_oilp_bar"]) / 0.12
            z_map = (map_b - alg_map) / cal_alg["stds"]["map"]
            # Fuel vs MAP load consistency (if MAP drifted without fuel/RPM changing -> discrepancy!)
            exp_fuel_from_th = 3.0 + 34.0 * (max(0.0, th) / 100.0) ** 1.15
            fuel_map_discrepancy = abs((fuel - exp_fuel_from_th) / 4.0) - abs(z_map)
            # Local single-channel jump vs fleet median ratio
            oilp_vs_therm_ratio = abs(z_oilp) / max(0.5, eo["max_abs_thermal_z"] + 0.5)
            map_vs_rpm_ratio = abs(z_map) / max(0.5, abs(fuel - exp_fuel_from_th) / 3.0 + 0.5)

            clean_label = "NOMINAL" if is_anom == 0 else f_class
            row = {
                "flight_id": fname,
                "fault_domain": fault_domain if is_anom == 1 else "NOMINAL",
                "target_channel": target_ch or "NONE",
                "flight_level_contaminated_label": f_class,
                "clean_label": clean_label,
                "is_anomaly": is_anom,
                "time_sec": t,
                # Raw sensors
                "engine_rpm": rpm,
                "throttle_pct": float(th),
                "ambient_pressure_bar": amb_p,
                "ambient_temp_c": amb_t,
                "indicated_airspeed_mps": float(ias),
                "manifold_pressure_bar": map_b,
                "coolant_temp_c": cool,
                "oil_temperature_c": oil_t,
                "oil_pressure_bar": oil_p,
                "fuel_flow_lph": fuel,
                "cht_1_c": chts[0], "cht_2_c": chts[1], "cht_3_c": chts[2], "cht_4_c": chts[3],
                "egt_1_c": egts[0], "egt_2_c": egts[1], "egt_3_c": egts[2], "egt_4_c": egts[3],
                "vibration_g": float(meas["vibration_g"]),
                # Algebraic residuals
                "alg_res_cht": cht_avg - alg_cht,
                "alg_res_cool": cool - alg_cool,
                "alg_res_oil": oil_t - alg_oil,
                "alg_res_egt": egt_avg - alg_egt,
                "alg_res_oilp": oil_p - alg_oilp,
                "alg_res_map": map_b - alg_map,
                # Coupled EKF innovations + hydraulic residual
                "ekf_z_cht": abs(eo["z_cht"] or 0.0),
                "ekf_z_cool": abs(eo["z_cool"] or 0.0),
                "ekf_z_oil": abs(eo["z_oil"] or 0.0),
                "ekf_max_therm_z": eo["max_abs_thermal_z"],
                "ekf_z_oilp": abs(z_oilp),
                # Multi-cylinder dispersion & cross-channel consistency indices
                "cht_spread": cht_spread,
                "egt_spread": egt_spread,
                "cht_max_dev_med": cht_max_dev_med,
                "egt_max_dev_med": egt_max_dev_med,
                "z_map": abs(z_map),
                "fuel_map_discrepancy": float(fuel_map_discrepancy),
                "oilp_vs_therm_ratio": float(oilp_vs_therm_ratio),
                "map_vs_rpm_ratio": float(map_vs_rpm_ratio),
            }
            all_rows.append(row)

    df = pd.DataFrame(all_rows)
    # Strictly causal per-flight backward rolling stats (window=10s, min_periods=1) & 5-sec delta slopes
    roll_cols = [
        "coolant_temp_c", "oil_temperature_c", "oil_pressure_bar",
        "manifold_pressure_bar", "egt_spread", "cht_spread", "ekf_z_cool", "ekf_z_cht",
    ]
    g = df.groupby("flight_id", sort=False)
    for col in roll_cols:
        df[f"{col}_rmean10"] = g[col].transform(lambda s: s.rolling(10, min_periods=1).mean())
        df[f"{col}_rstd10"] = g[col].transform(lambda s: s.rolling(10, min_periods=1).std().fillna(0.0))
        df[f"{col}_slope5"] = g[col].transform(lambda s: s.diff(5).fillna(0.0) / 5.0)
        # High-frequency jitter feature (captures sensor noise vs physical stuck/drift!)
        df[f"{col}_diff1_abs"] = g[col].transform(lambda s: s.diff(1).abs().fillna(0.0))

    meta_info = {
        "num_flights": len(flight_specs),
        "total_rows": int(len(df)),
        "nominal_rows": int((df["is_anomaly"] == 0).sum()),
        "anomalous_rows": int((df["is_anomaly"] == 1).sum()),
        "pre_onset_rows_mislabelled_by_flight_rule": int(pre_onset_rows_contaminated),
        "pre_onset_contamination_pct_of_fault_flights": round(100.0 * pre_onset_rows_contaminated / max(1, total_fault_flight_rows), 2),
        "class_distribution": {k: int(v) for k, v in df["clean_label"].value_counts().items()},
    }
    return df, meta_info


def get_feature_sets() -> Dict[str, List[str]]:
    step1_raw = list(RAW_COLS)
    step2_roll = step1_raw + [
        f"{c}_{suf}"
        for c in ["coolant_temp_c", "oil_temperature_c", "oil_pressure_bar", "manifold_pressure_bar", "egt_spread", "cht_spread", "ekf_z_cool", "ekf_z_cht"]
        if not c.startswith("ekf_") and c not in ("egt_spread", "cht_spread")
        for suf in ("rmean10", "rstd10", "slope5", "diff1_abs")
    ]
    step3_alg = step2_roll + ["alg_res_cht", "alg_res_cool", "alg_res_oil", "alg_res_egt", "alg_res_oilp", "alg_res_map"]
    step4_ekf = step3_alg + [
        "ekf_z_cht", "ekf_z_cool", "ekf_z_oil", "ekf_max_therm_z", "ekf_z_oilp",
        "ekf_z_cool_rmean10", "ekf_z_cool_slope5", "ekf_z_cht_rmean10", "ekf_z_cht_slope5",
    ]
    step5_cyl = step4_ekf + [
        "cht_spread", "egt_spread", "cht_max_dev_med", "egt_max_dev_med",
        "egt_spread_rmean10", "cht_spread_rmean10", "egt_spread_rstd10", "cht_spread_rstd10",
    ]
    consistency_only = [
        "cht_max_dev_med", "egt_max_dev_med", "cht_spread", "egt_spread",
        "ekf_max_therm_z", "ekf_z_oilp", "z_map", "fuel_map_discrepancy",
        "oilp_vs_therm_ratio", "map_vs_rpm_ratio",
        "oil_pressure_bar_diff1_abs", "manifold_pressure_bar_diff1_abs",
        "oil_pressure_bar_rstd10", "manifold_pressure_bar_rstd10",
        "coolant_temp_c_rstd10", "egt_spread_rstd10", "cht_spread_rstd10",
    ]
    return {
        "step1_raw": step1_raw,
        "step2_rolling": step2_roll,
        "step3_algebraic_res": step3_alg,
        "step4_ekf_innov": step4_ekf,
        "step5_cyl_disp": step5_cyl,
        "consistency_unseen_channel": consistency_only,
    }


def eval_cv_models(df: pd.DataFrame, feat_cols: List[str]) -> Dict[str, Any]:
    # Physical + Nominal subset for 7-class fault classification (plus sensor fault = 8th class cleanly on whole corpus)
    le = LabelEncoder()
    y = le.fit_transform(df["clean_label"].values)
    groups = df["flight_id"].values
    X = df[feat_cols].values
    nom_idx = int(np.where(le.classes_ == "NOMINAL")[0][0])
    y_bin = (df["is_anomaly"].values == 1).astype(int)

    sgkf = StratifiedGroupKFold(n_splits=5)
    models = {
        "LogisticRegression": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=800, C=1.0)),
        "DecisionTree": make_pipeline(SimpleImputer(strategy="median"), DecisionTreeClassifier(max_depth=10, random_state=42)),
        "RandomForest": make_pipeline(SimpleImputer(strategy="median"), RandomForestClassifier(n_estimators=120, n_jobs=-1, random_state=42)),
        "ExtraTrees": make_pipeline(SimpleImputer(strategy="median"), ExtraTreesClassifier(n_estimators=120, n_jobs=-1, random_state=42)),
        "MLP": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=300, early_stopping=True, random_state=42)),
        "HistGradientBoosting": HistGradientBoostingClassifier(max_iter=150, max_depth=8, learning_rate=0.08, random_state=42),
    }

    results = {}
    oof_hgb_prob_anom = np.zeros(len(df))
    oof_rf_prob_anom = np.zeros(len(df))
    y_true_all = np.zeros(len(df), dtype=int)

    for mname, base_model in models.items():
        accs, baccs, mf1s, wf1s, rocs, prs, lats = [], [], [], [], [], [], []
        cm_sum = np.zeros((len(le.classes_), len(le.classes_)), dtype=int)

        for tr_idx, te_idx in sgkf.split(X, y, groups):
            mdl = clone(base_model)
            mdl.fit(X[tr_idx], y[tr_idx])
            t0 = time.perf_counter()
            preds = mdl.predict(X[te_idx])
            probs = mdl.predict_proba(X[te_idx])
            lats.append(((time.perf_counter() - t0) * 1e6) / len(te_idx))

            p_anom = 1.0 - probs[:, nom_idx]
            if mname == "HistGradientBoosting":
                oof_hgb_prob_anom[te_idx] = p_anom
                y_true_all[te_idx] = y_bin[te_idx]
            elif mname == "RandomForest":
                oof_rf_prob_anom[te_idx] = p_anom

            accs.append(accuracy_score(y[te_idx], preds))
            baccs.append(balanced_accuracy_score(y[te_idx], preds))
            mf1s.append(f1_score(y[te_idx], preds, average="macro", zero_division=0))
            wf1s.append(f1_score(y[te_idx], preds, average="weighted", zero_division=0))
            rocs.append(roc_auc_score(y_bin[te_idx], p_anom))
            prs.append(average_precision_score(y_bin[te_idx], p_anom))
            cm_sum += confusion_matrix(y[te_idx], preds, labels=list(range(len(le.classes_))))

        results[mname] = {
            "accuracy": {"mean": round(float(np.mean(accs)), 4), "std": round(float(np.std(accs)), 4)},
            "balanced_accuracy": {"mean": round(float(np.mean(baccs)), 4), "std": round(float(np.std(baccs)), 4)},
            "macro_f1": {"mean": round(float(np.mean(mf1s)), 4), "std": round(float(np.std(mf1s)), 4)},
            "weighted_f1": {"mean": round(float(np.mean(wf1s)), 4), "std": round(float(np.std(wf1s)), 4)},
            "binary_roc_auc": {"mean": round(float(np.mean(rocs)), 4), "std": round(float(np.std(rocs)), 4)},
            "binary_pr_auc": {"mean": round(float(np.mean(prs)), 4), "std": round(float(np.std(prs)), 4)},
            "latency_us_per_sample": round(float(np.mean(lats)), 2),
        }
        if mname == "HistGradientBoosting":
            per_cls_f1 = {}
            tp = np.diag(cm_sum)
            fp = cm_sum.sum(axis=0) - tp
            fn = cm_sum.sum(axis=1) - tp
            for ci, cname in enumerate(le.classes_):
                denom = 2 * tp[ci] + fp[ci] + fn[ci]
                per_cls_f1[cname] = round(float(2 * tp[ci] / denom) if denom > 0 else 0.0, 4)
            results[mname]["per_class_oof_f1"] = per_cls_f1
            results[mname]["classes"] = list(le.classes_)

    # Calibration analysis (Out-of-fold raw vs isotonic on binary anomaly probability)
    cal_raw_hgb = CalibrationEvaluator.evaluate_binary_calibration(y_bin, oof_hgb_prob_anom, n_bins=10)
    cal_raw_rf = CalibrationEvaluator.evaluate_binary_calibration(y_bin, oof_rf_prob_anom, n_bins=10)

    # Nested out-of-fold Isotonic Calibration
    oof_hgb_iso = np.zeros(len(df))
    for tr_idx, te_idx in sgkf.split(X, y, groups):
        iso = IsotonicRegression(out_of_bounds="clip")
        iso.fit(oof_hgb_prob_anom[tr_idx], y_bin[tr_idx])
        oof_hgb_iso[te_idx] = iso.predict(oof_hgb_prob_anom[te_idx])
    cal_iso_hgb = CalibrationEvaluator.evaluate_binary_calibration(y_bin, oof_hgb_iso, n_bins=10)

    # Compare broken pre-onset flight-level labeling inflation cleanly
    y_contam = le.fit_transform(df["flight_level_contaminated_label"].values)
    contam_mf1s, contam_accs = [], []
    for tr_idx, te_idx in sgkf.split(X, y_contam, groups):
        m_c = HistGradientBoostingClassifier(max_iter=150, max_depth=8, learning_rate=0.08, random_state=42)
        m_c.fit(X[tr_idx], y_contam[tr_idx])
        # Evaluate how often flight-level model wrongly flags pre-onset healthy telemetry as faulty!
        pre_mask = (df["is_anomaly"].values[te_idx] == 0) & (df["flight_level_contaminated_label"].values[te_idx] != "NOMINAL")
        if pre_mask.any():
            pr = m_c.predict(X[te_idx][pre_mask])
            contam_accs.append(float(np.mean(pr != nom_idx)))

    calibration = {
        "hgb_raw": cal_raw_hgb,
        "rf_raw": cal_raw_rf,
        "hgb_isotonic_oof": cal_iso_hgb,
        "contaminated_pre_onset_wrong_alert_rate_pct": round(float(np.mean(contam_accs) * 100.0) if contam_accs else 0.0, 2),
    }
    return {"models": results, "calibration": calibration}


def eval_feature_ablation(df: pd.DataFrame, feat_sets: Dict[str, List[str]]) -> Dict[str, Any]:
    le = LabelEncoder()
    y = le.fit_transform(df["clean_label"].values)
    y_bin = (df["is_anomaly"].values == 1).astype(int)
    nom_idx = int(np.where(le.classes_ == "NOMINAL")[0][0])
    groups = df["flight_id"].values
    sgkf = StratifiedGroupKFold(n_splits=5)

    ablation = {}
    for step_name in ("step1_raw", "step2_rolling", "step3_algebraic_res", "step4_ekf_innov", "step5_cyl_disp"):
        cols = feat_sets[step_name]
        X = df[cols].values
        mf1s, rocs, prs = [], [], []
        oof_p = np.zeros(len(df))
        for tr_idx, te_idx in sgkf.split(X, y, groups):
            mdl = HistGradientBoostingClassifier(max_iter=150, max_depth=8, learning_rate=0.08, random_state=42)
            mdl.fit(X[tr_idx], y[tr_idx])
            preds = mdl.predict(X[te_idx])
            p_anom = 1.0 - mdl.predict_proba(X[te_idx])[:, nom_idx]
            oof_p[te_idx] = p_anom
            mf1s.append(f1_score(y[te_idx], preds, average="macro", zero_division=0))
            rocs.append(roc_auc_score(y_bin[te_idx], p_anom))
            prs.append(average_precision_score(y_bin[te_idx], p_anom))
        cal = CalibrationEvaluator.evaluate_binary_calibration(y_bin, oof_p, n_bins=10)
        ablation[step_name] = {
            "num_features": len(cols),
            "macro_f1": {"mean": round(float(np.mean(mf1s)), 4), "std": round(float(np.std(mf1s)), 4)},
            "roc_auc": {"mean": round(float(np.mean(rocs)), 4), "std": round(float(np.std(rocs)), 4)},
            "pr_auc": {"mean": round(float(np.mean(prs)), 4), "std": round(float(np.std(prs)), 4)},
            "brier": cal["brier_score"],
            "ece": cal["expected_calibration_error"],
        }
    return ablation


def eval_sensor_vs_physical(df: pd.DataFrame, feat_sets: Dict[str, List[str]]) -> Dict[str, Any]:
    anom_df = df[df["is_anomaly"] == 1].copy().reset_index(drop=True)
    y_sens = (anom_df["fault_domain"] == "SENSOR_MEASUREMENT_FAULT").astype(int).values
    groups = anom_df["flight_id"].values
    gkf = GroupKFold(n_splits=4)

    # Protocol 1: Mixed GroupKFold (flights unseen, sensor channels shared)
    raw_vs_full = {}
    for label, cols in [("raw_sensors", feat_sets["step1_raw"]), ("physics_consistency", feat_sets["step5_cyl_disp"])]:
        X = anom_df[cols].values
        rocs, f1s = [], []
        for tr, te in gkf.split(X, y_sens, groups):
            if len(np.unique(y_sens[te])) < 2:
                continue
            mdl = HistGradientBoostingClassifier(max_iter=150, max_depth=6, random_state=42)
            mdl.fit(X[tr], y_sens[tr])
            pr = mdl.predict_proba(X[te])[:, 1]
            rocs.append(roc_auc_score(y_sens[te], pr))
            f1s.append(f1_score(y_sens[te], (pr >= 0.5).astype(int)))
        raw_vs_full[label] = {
            "roc_auc": round(float(np.mean(rocs)), 4),
            "f1": round(float(np.mean(f1s)), 4),
        }

    # Protocol 2: STRICT UNSEEN SENSOR CHANNEL HOLDOUT
    # Train sensor faults on [egt_3_c, oil_pressure_bar] vs 60% of physical flights;
    # Test on COMPLETELY UNSEEN [cht_2_c, manifold_pressure_bar] sensor faults vs remaining 40% physical flights!
    phys_flights = sorted(anom_df[anom_df["fault_domain"] == "PHYSICAL_ENGINE_FAULT"]["flight_id"].unique())
    train_phys = set(phys_flights[:18])
    test_phys = set(phys_flights[18:])

    train_mask = (
        anom_df["flight_id"].isin(train_phys)
        | ((anom_df["fault_domain"] == "SENSOR_MEASUREMENT_FAULT") & (anom_df["target_channel"].isin(["egt_3_c", "oil_pressure_bar"])))
    )
    test_mask = (
        anom_df["flight_id"].isin(test_phys)
        | ((anom_df["fault_domain"] == "SENSOR_MEASUREMENT_FAULT") & (anom_df["target_channel"].isin(["cht_2_c", "manifold_pressure_bar"])))
    )

    unseen_res = {}
    for label, cols in [
        ("raw_sensors", feat_sets["step1_raw"]),
        ("full_features", feat_sets["step5_cyl_disp"]),
        ("scale_invariant_consistency", feat_sets["consistency_unseen_channel"]),
    ]:
        X_tr, y_tr = anom_df.loc[train_mask, cols].values, y_sens[train_mask]
        X_te, y_te = anom_df.loc[test_mask, cols].values, y_sens[test_mask]
        mdl = HistGradientBoostingClassifier(max_iter=150, max_depth=6, random_state=42)
        mdl.fit(X_tr, y_tr)
        pr = mdl.predict_proba(X_te)[:, 1]
        unseen_res[label] = {
            "roc_auc": round(float(roc_auc_score(y_te, pr)), 4),
            "pr_auc": round(float(average_precision_score(y_te, pr)), 4),
            "f1": round(float(f1_score(y_te, (pr >= 0.5).astype(int))), 4),
        }

    return {"group_kfold": raw_vs_full, "unseen_channel_zero_shot": unseen_res}


def eval_sparse_missingness(df: pd.DataFrame, feat_sets: Dict[str, List[str]]) -> Dict[str, Any]:
    """
    Masks [manifold_pressure_bar, coolant_temp_c] and coolant EKF features to NaN on test folds
    to compare Naive Zero-Imputation vs Missingness-Aware Masked GBDT (native NaN split learning).
    """
    cols = feat_sets["step5_cyl_disp"]
    le = LabelEncoder()
    y = le.fit_transform(df["clean_label"].values)
    y_bin = (df["is_anomaly"].values == 1).astype(int)
    nom_idx = int(np.where(le.classes_ == "NOMINAL")[0][0])
    groups = df["flight_id"].values
    sgkf = StratifiedGroupKFold(n_splits=5)

    sparse_mask_cols = [c for c in cols if ("coolant" in c or "cool" in c or "manifold_pressure" in c or "alg_res_map" in c)]
    mask_indices = [cols.index(c) for c in sparse_mask_cols]

    X_full = df[cols].values.copy()
    zero_imp_f1, zero_imp_roc = [], []
    nan_native_f1, nan_native_roc = [], []
    aug_masked_f1, aug_masked_roc = [], []

    for tr, te in sgkf.split(X_full, y, groups):
        X_tr_clean = X_full[tr]
        X_te_nan = X_full[te].copy()
        X_te_nan[:, mask_indices] = np.nan

        X_te_zero = X_te_nan.copy()
        X_te_zero = np.nan_to_num(X_te_zero, nan=0.0)

        # 1) RF/Tree trained clean, naively zero-imputed at sparse test time
        m_rf = RandomForestClassifier(n_estimators=100, n_jobs=-1, random_state=42)
        m_rf.fit(X_tr_clean, y[tr])
        p_z = 1.0 - m_rf.predict_proba(X_te_zero)[:, nom_idx]
        zero_imp_f1.append(f1_score(y[te], m_rf.predict(X_te_zero), average="macro", zero_division=0))
        zero_imp_roc.append(roc_auc_score(y_bin[te], p_z))

        # 2) HGB trained clean, native NaN routing at sparse test time
        m_hgb = HistGradientBoostingClassifier(max_iter=150, max_depth=8, random_state=42)
        m_hgb.fit(X_tr_clean, y[tr])
        p_n = 1.0 - m_hgb.predict_proba(X_te_nan)[:, nom_idx]
        nan_native_f1.append(f1_score(y[te], m_hgb.predict(X_te_nan), average="macro", zero_division=0))
        nan_native_roc.append(roc_auc_score(y_bin[te], p_n))

        # 3) Missingness-augmented training (50% clean + 50% sparse NaN-masked copies)
        X_tr_masked = X_tr_clean.copy()
        X_tr_masked[:, mask_indices] = np.nan
        X_aug = np.vstack([X_tr_clean, X_tr_masked])
        y_aug = np.concatenate([y[tr], y[tr]])
        m_aug = HistGradientBoostingClassifier(max_iter=150, max_depth=8, random_state=42)
        m_aug.fit(X_aug, y_aug)
        p_a = 1.0 - m_aug.predict_proba(X_te_nan)[:, nom_idx]
        aug_masked_f1.append(f1_score(y[te], m_aug.predict(X_te_nan), average="macro", zero_division=0))
        aug_masked_roc.append(roc_auc_score(y_bin[te], p_a))

    return {
        "masked_columns_count": len(mask_indices),
        "naive_zero_imputation": {"macro_f1": round(float(np.mean(zero_imp_f1)), 4), "roc_auc": round(float(np.mean(zero_imp_roc)), 4)},
        "hgb_native_nan_routing": {"macro_f1": round(float(np.mean(nan_native_f1)), 4), "roc_auc": round(float(np.mean(nan_native_roc)), 4)},
        "missingness_augmented_hgb": {"macro_f1": round(float(np.mean(aug_masked_f1)), 4), "roc_auc": round(float(np.mean(aug_masked_roc)), 4)},
    }


def eval_fusion_conflict_scenarios() -> Dict[str, Any]:
    """
    Tests SPECTAR's implemented DempsterShaferStrategy vs WeightedBayesianStrategy
    vs ConsensusHybridStrategy under unanimous vs conflicting sensor-fault evidence.
    """
    ds = DempsterShaferStrategy()
    wb = WeightedBayesianStrategy()
    ch = ConsensusHybridStrategy()

    def mk(src, pol, conf, w, desc):
        return DiagnosticEvidenceItem.create(
            target_fault="CYLINDER_3_MISFIRE",
            source_type=src,
            polarity=pol,
            confidence=conf,
            weight=w,
            description=desc,
            provenance=EvidenceProvenance(source_identifier=src.value, timestamp=100.0),
        )

    scenarios = {
        "Unanimous_Fault_Agreement": [
            mk(EvidenceSourceType.PHYSICS_RESIDUAL, EvidencePolarity.SUPPORTING, 0.88, 0.90, "EKF & EGT spread agree"),
            mk(EvidenceSourceType.AI_FAULT_CLASSIFIER, EvidencePolarity.SUPPORTING, 0.91, 0.85, "HGB predicts misfire"),
            mk(EvidenceSourceType.SENSOR_QUALITY, EvidencePolarity.SUPPORTING, 0.95, 0.80, "Transducers validated"),
        ],
        "Conflicting_Single_Sensor_Drift": [
            mk(EvidenceSourceType.PHYSICS_RESIDUAL, EvidencePolarity.CONFLICTING, 0.86, 0.90, "Coolant & power balance nominal"),
            mk(EvidenceSourceType.SENSOR_QUALITY, EvidencePolarity.CONFLICTING, 0.80, 0.85, "Channel EGT3 drift suspected"),
            mk(EvidenceSourceType.AI_FAULT_CLASSIFIER, EvidencePolarity.SUPPORTING, 0.88, 0.80, "Classifier flags high EGT3"),
        ],
        "Sparse_Airframe_Degraded_Evidence": [
            mk(EvidenceSourceType.PHYSICS_RESIDUAL, EvidencePolarity.SUPPORTING, 0.72, 0.75, "EKF CHT/Oil without coolant"),
            mk(EvidenceSourceType.OPERATING_CONDITION, EvidencePolarity.NEUTRAL, 0.50, 0.40, "MAP unavailable"),
        ],
    }

    out = {}
    for sname, items in scenarios.items():
        p_ds, k_ds = ds.fuse(items, prior_confidence=0.05)
        p_wb, k_wb = wb.fuse(items, prior_confidence=0.05)
        p_ch, k_ch = ch.fuse(items, prior_confidence=0.05)
        out[sname] = {
            "DempsterShafer": {"p_fault": round(float(p_ds), 4), "conflict_K": round(float(k_ds), 4)},
            "WeightedBayesian": {"p_fault": round(float(p_wb), 4), "conflict_K": round(float(k_wb), 4)},
            "ConsensusHybrid": {"p_fault": round(float(p_ch), 4), "conflict_K": round(float(k_ch), 4)},
        }
    return out


def main():
    t0 = time.perf_counter()
    print("Simulating 56 dynamic leak-free AE330 trajectories...")
    df, corpus_meta = simulate_ae330_corpus()
    feat_sets = get_feature_sets()

    # Automated leakage check against repo FeatureLeakageAuditor
    leak_findings = FeatureLeakageAuditor.audit_column_naming_leakage(feat_sets["step5_cyl_disp"])
    print(f"Corpus shape={df.shape}, leakage_findings={len(leak_findings)}, pre_onset_contam_prevented={corpus_meta['pre_onset_contamination_pct_of_fault_flights']}%")

    print("Running Exp 2a/2b: Clean 8-class StratifiedGroupKFold Classifier Comparison...")
    cv_res = eval_cv_models(df, feat_sets["step5_cyl_disp"])

    print("Running Exp 2c: 5-Step Feature & Calibration Ablation...")
    ablation = eval_feature_ablation(df, feat_sets)

    print("Running Exp 2d: Sensor-vs-Physical + Unseen-Channel Transfer...")
    sens_phys = eval_sensor_vs_physical(df, feat_sets)

    print("Running Exp 2e: Sparse Sensor Degradation & Dempster-Shafer Conflict Fusion...")
    sparse_deg = eval_sparse_missingness(df, feat_sets)
    fusion_res = eval_fusion_conflict_scenarios()

    out = {
        "corpus_meta": corpus_meta,
        "leakage_audit_findings": leak_findings,
        "classifier_comparison": cv_res["models"],
        "calibration": cv_res["calibration"],
        "feature_ablation": ablation,
        "sensor_vs_physical": sens_phys,
        "sparse_missingness_degradation": sparse_deg,
        "fusion_conflict_scenarios": fusion_res,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
    }
    (OUT_DIR / "exp2_leakfree_ae330_ml.json").write_text(json.dumps(out, indent=2))
    print(json.dumps({k: v for k, v in out.items() if k != "leakage_audit_findings"}, indent=2))
    print(f"\nSaved {OUT_DIR / 'exp2_leakfree_ae330_ml.json'}")


if __name__ == "__main__":
    main()
