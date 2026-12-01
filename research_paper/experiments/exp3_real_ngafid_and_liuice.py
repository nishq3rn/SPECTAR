#!/usr/bin/env python3
"""
SPECTAR Research Experiment Suite 3:
Real-World Hardware & Fleet Validation (Zero Synthetic-Only Overclaiming):
  3a. FAA/UND NGAFID Real GA Piston Fleet (~600 flights across parquet shards):
      Pre-maintenance faulted flights vs Post-maintenance nominal flights.
      Compares Static POH Redlines vs Raw Telemetry ML vs SPECTAR Physics-Conditioned
      + Multi-Cylinder Dispersion Features under 5-fold StratifiedGroupKFold(Master Index).
  3b. Linkoping University LiU-ICE Real Hardware Engine Testbed (20 Hz):
      Zero-shot Cross-Drive-Cycle Transfer (Train STRICTLY on FTP-75 -> Test on WLTP):
        - 4-class Sensor Fault Isolation (NF, f_pic, f_pim, f_waf)
        - Zero-Shot Unseen Physical Intake Leak Detection (wltp_f_iml_4mm & wltp_f_iml_6mm)
          using Speed-Density Air-Mass & Intercooler Pressure-Drop Physics Residuals.
  3c. Domain-Isolated Anomaly Detection Audit Fix (AERO_PISTON_TESTBED) &
      Quarantined NASA C-MAPSS FD001 Jet-Turbine Proxy RUL Baseline.

Outputs saved strictly under research_paper/results/exp3_real_ngafid_and_liuice.json
"""

import glob
import json
import math
import time
import sys
from pathlib import Path
from typing import Dict, List, Any, Tuple

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier, IsolationForest
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    f1_score,
    balanced_accuracy_score,
    accuracy_score,
    mean_absolute_error,
    mean_squared_error,
)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.evaluation.calibration import CalibrationEvaluator

OUT_DIR = ROOT / "research_paper" / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# 3A. FAA/UND NGAFID REAL PISTON FLEET MAINTENANCE BENCHMARK (~600 FLIGHTS)
# ---------------------------------------------------------------------------
def run_ngafid_benchmark(max_per_class: int = 300) -> Dict[str, Any]:
    hdr_path = ROOT / "all_flights" / "flight_header.csv"
    hdr = pd.read_csv(hdr_path)

    # Select well-separated pre-maintenance faulted flights vs post-maintenance healthy flights
    eng_kw = ("intake|rocker|baffle|cylinder|engine|oil|cool|fuel|exhaust|valve|piston|compression")
    before_df = hdr[
        (hdr["before_after"] == "before")
        & (hdr["date_diff"] >= -5)
        & (hdr["date_diff"] <= 0)
        & (hdr["flight_length"] >= 400)
        & (hdr["label"].astype(str).str.lower().str.contains(eng_kw, regex=True))
    ].drop_duplicates(subset=["Master Index"])

    after_df = hdr[
        (hdr["before_after"] == "after")
        & (hdr["date_diff"] >= 2)
        & (hdr["flight_length"] >= 400)
    ].drop_duplicates(subset=["Master Index"])

    # Keep only Master Index values not appearing in conflicting before/after sets
    before_ids = set(before_df["Master Index"].astype(int))
    after_ids = set(after_df["Master Index"].astype(int)) - before_ids

    label_map: Dict[int, Tuple[int, str]] = {}
    for _, r in before_df.iterrows():
        mid = int(r["Master Index"])
        if mid in before_ids:
            label_map[mid] = (1, str(r["label"]))
    for _, r in after_df.iterrows():
        mid = int(r["Master Index"])
        if mid in after_ids:
            label_map[mid] = (0, str(r["label"]))

    pfiles = sorted(glob.glob(str(ROOT / "all_flights" / "one_parq" / "*.parquet")))
    req_cols = [
        "E1 RPM", "E1 FFlow", "E1 OilT", "E1 OilP",
        "E1 CHT1", "E1 CHT2", "E1 CHT3", "E1 CHT4",
        "E1 EGT1", "E1 EGT2", "E1 EGT3", "E1 EGT4",
        "OAT", "IAS", "AltMSL",
    ]

    flight_rows = []
    cnt_pos, cnt_neg = 0, 0
    seen_ids = set()

    for pf in pfiles:
        if cnt_pos >= max_per_class and cnt_neg >= max_per_class:
            break
        dfp = pd.read_parquet(pf, columns=req_cols)
        if dfp.index.name != "Master Index" and "Master Index" in dfp.columns:
            dfp = dfp.set_index("Master Index")
        for mid, sub in dfp.groupby(level=0):
            mid = int(mid)
            if mid in seen_ids or mid not in label_map:
                continue
            y_bin, maint_lbl = label_map[mid]
            if y_bin == 1 and cnt_pos >= max_per_class:
                continue
            if y_bin == 0 and cnt_neg >= max_per_class:
                continue

            # Airborne / active engine filter (>= 1200 RPM to exclude cold taxi idling artifacts)
            act = sub[sub["E1 RPM"] >= 1200.0].copy()
            if len(act) < 180:
                continue

            # Convert verified Imperial -> SI (OAT is already Celsius in NGAFID!)
            rpm = act["E1 RPM"].to_numpy(dtype=float)
            ff_lph = act["E1 FFlow"].to_numpy(dtype=float) * 3.78541
            oilt_c = (act["E1 OilT"].to_numpy(dtype=float) - 32.0) * (5.0 / 9.0)
            oilp_bar = act["E1 OilP"].to_numpy(dtype=float) * 0.0689476
            chts_c = (act[["E1 CHT1", "E1 CHT2", "E1 CHT3", "E1 CHT4"]].to_numpy(dtype=float) - 32.0) * (5.0 / 9.0)
            egts_c = (act[["E1 EGT1", "E1 EGT2", "E1 EGT3", "E1 EGT4"]].to_numpy(dtype=float) - 32.0) * (5.0 / 9.0)
            oat_c = act["OAT"].to_numpy(dtype=float)
            ias_mps = act["IAS"].to_numpy(dtype=float) * 0.514444
            alt_m = act["AltMSL"].to_numpy(dtype=float) * 0.3048

            # Drop corrupted NaN frames cleanly within flight
            valid = (
                np.isfinite(rpm) & np.isfinite(ff_lph) & np.isfinite(oilt_c) & np.isfinite(oilp_bar)
                & np.all(np.isfinite(chts_c), axis=1) & np.all(np.isfinite(egts_c), axis=1)
                & np.isfinite(oat_c) & np.isfinite(ias_mps) & np.isfinite(alt_m)
            )
            if int(valid.sum()) < 150:
                continue

            rpm, ff_lph, oilt_c, oilp_bar = rpm[valid], ff_lph[valid], oilt_c[valid], oilp_bar[valid]
            chts_c, egts_c, oat_c, ias_mps, alt_m = chts_c[valid], egts_c[valid], oat_c[valid], ias_mps[valid], alt_m[valid]

            cht_avg = np.nanmean(chts_c, axis=1)
            egt_avg = np.nanmean(egts_c, axis=1)
            cht_spread = np.nanmax(chts_c, axis=1) - np.nanmin(chts_c, axis=1)
            egt_spread = np.nanmax(egts_c, axis=1) - np.nanmin(egts_c, axis=1)

            # High-power segment (>= 2100 RPM) focuses on high thermal load where baffle/intake faults appear
            hp = rpm >= 2100.0
            hp_cht_spr = cht_spread[hp] if int(hp.sum()) >= 30 else cht_spread
            hp_egt_spr = egt_spread[hp] if int(hp.sum()) >= 30 else egt_spread
            hp_cht = cht_avg[hp] if int(hp.sum()) >= 30 else cht_avg
            hp_egt = egt_avg[hp] if int(hp.sum()) >= 30 else egt_avg
            hp_oat = oat_c[hp] if int(hp.sum()) >= 30 else oat_c
            hp_ff = ff_lph[hp] if int(hp.sum()) >= 30 else ff_lph
            hp_ias = ias_mps[hp] if int(hp.sum()) >= 30 else ias_mps

            # Physics-conditioned flight invariants (cooling effectiveness + air/fuel thermal ratio)
            dT_cht_amb = hp_cht - hp_oat
            norm_cool_eff = dT_cht_amb / np.maximum(8.0, hp_ff)  # degC above OAT per L/h fuel
            egt_ff_ratio = hp_egt / np.maximum(8.0, hp_ff)
            # Finite-difference temporal CHT climb rate & oil thermal excursion
            cht_rate_p95 = float(np.percentile(np.abs(np.diff(cht_avg)), 95))

            seen_ids.add(mid)
            if y_bin == 1:
                cnt_pos += 1
            else:
                cnt_neg += 1

            flight_rows.append({
                "master_index": mid,
                "y": y_bin,
                "maint_label": maint_lbl,
                # Tier 1: Raw telemetry flight summaries
                "rpm_mean": float(np.mean(rpm)),
                "rpm_std": float(np.std(rpm)),
                "ff_mean": float(np.mean(ff_lph)),
                "ff_p90": float(np.percentile(ff_lph, 90)),
                "cht_mean": float(np.mean(cht_avg)),
                "cht_max": float(np.max(cht_avg)),
                "cht_p95": float(np.percentile(cht_avg, 95)),
                "egt_mean": float(np.mean(egt_avg)),
                "egt_max": float(np.max(egt_avg)),
                "oilt_mean": float(np.mean(oilt_c)),
                "oilt_max": float(np.max(oilt_c)),
                "oilp_min": float(np.min(oilp_bar)),
                "oilp_mean": float(np.mean(oilp_bar)),
                "oat_mean": float(np.mean(oat_c)),
                "ias_mean": float(np.mean(ias_mps)),
                "alt_max": float(np.max(alt_m)),
                # Tier 2: SPECTAR Physics-conditioned & multi-cylinder dispersion features
                "cht_spread_mean": float(np.mean(hp_cht_spr)),
                "cht_spread_p90": float(np.percentile(hp_cht_spr, 90)),
                "cht_spread_max": float(np.max(hp_cht_spr)),
                "egt_spread_mean": float(np.mean(hp_egt_spr)),
                "egt_spread_p90": float(np.percentile(hp_egt_spr, 90)),
                "dT_cht_amb_p90": float(np.percentile(dT_cht_amb, 90)),
                "norm_cool_eff_mean": float(np.mean(norm_cool_eff)),
                "norm_cool_eff_p90": float(np.percentile(norm_cool_eff, 90)),
                "egt_ff_ratio_std": float(np.std(egt_ff_ratio)),
                "cht_rate_p95": cht_rate_p95,
                "cv_rpm": float(np.std(rpm) / max(100.0, np.mean(rpm))),
                "ias_cht_corr": float(np.corrcoef(hp_ias, hp_cht)[0, 1]) if np.std(hp_ias) > 0.5 and np.std(hp_cht) > 0.2 else 0.0,
            })

    df = pd.DataFrame(flight_rows)
    y = df["y"].to_numpy(dtype=int)
    groups = df["master_index"].to_numpy()

    raw_cols = [
        "rpm_mean", "rpm_std", "ff_mean", "ff_p90", "cht_mean", "cht_max", "cht_p95",
        "egt_mean", "egt_max", "oilt_mean", "oilt_max", "oilp_min", "oilp_mean",
        "oat_mean", "ias_mean", "alt_max",
    ]
    phys_cols = raw_cols + [
        "cht_spread_mean", "cht_spread_p90", "cht_spread_max",
        "egt_spread_mean", "egt_spread_p90",
        "dT_cht_amb_p90", "norm_cool_eff_mean", "norm_cool_eff_p90",
        "egt_ff_ratio_std", "cht_rate_p95", "cv_rpm", "ias_cht_corr",
        "oof_cht_resid", "oof_egt_resid", "oof_oilp_resid",
    ]

    # Static GA POH Redline Rule: CHT > 224C (435F) or OilT > 118C (245F)
    poh_score = np.maximum((df["cht_max"].values - 224.0) / 20.0, (df["oilt_max"].values - 118.0) / 15.0)
    poh_roc = float(roc_auc_score(y, poh_score))
    poh_pr = float(average_precision_score(y, poh_score))

    # Effect sizes for physical dispersion biomarkers
    stat_tests = {}
    for feat in ("cht_spread_p90", "egt_spread_p90", "dT_cht_amb_p90", "cht_max", "oilp_min"):
        a = df.loc[df["y"] == 1, feat].values
        b = df.loc[df["y"] == 0, feat].values
        u_stat, p_val = mannwhitneyu(a, b, alternative="two-sided")
        rb_corr = 1.0 - (2.0 * u_stat) / (len(a) * len(b))
        stat_tests[feat] = {
            "faulted_median": round(float(np.median(a)), 3),
            "nominal_median": round(float(np.median(b)), 3),
            "mannwhitney_p": float(f"{p_val:.3e}"),
            "abs_rank_biserial_r": round(float(abs(rb_corr)), 4),
        }

    # 5-fold StratifiedGroupKFold (strictly out-of-fold GA Piston nominal residual features!)
    sgkf = StratifiedGroupKFold(n_splits=5)
    oof_raw_probs = {k: np.zeros(len(df)) for k in ("LogisticRegression", "RandomForest", "HistGradientBoosting")}
    oof_phys_probs = {k: np.zeros(len(df)) for k in ("LogisticRegression", "RandomForest", "HistGradientBoosting")}

    cond_x_cols = ["rpm_mean", "ff_mean", "oat_mean", "ias_mean", "alt_max"]
    for tr_idx, te_idx in sgkf.split(df, y, groups):
        # Fit nominal CHT / EGT / OilP conditional expectations strictly on TRAIN nominal flights (y == 0)
        nom_tr = tr_idx[y[tr_idx] == 0]
        res_tr = np.zeros((len(tr_idx), 3))
        res_te = np.zeros((len(te_idx), 3))
        for j, tgt in enumerate(["cht_mean", "egt_mean", "oilp_mean"]):
            reg = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=5.0))
            reg.fit(df.iloc[nom_tr][cond_x_cols].values, df.iloc[nom_tr][tgt].values)
            res_tr[:, j] = df.iloc[tr_idx][tgt].values - reg.predict(df.iloc[tr_idx][cond_x_cols].values)
            res_te[:, j] = df.iloc[te_idx][tgt].values - reg.predict(df.iloc[te_idx][cond_x_cols].values)

        X_tr_raw = df.iloc[tr_idx][raw_cols].values
        X_te_raw = df.iloc[te_idx][raw_cols].values

        phys_base = [c for c in phys_cols if not c.startswith("oof_")]
        X_tr_phys = np.hstack([df.iloc[tr_idx][phys_base].values, res_tr])
        X_te_phys = np.hstack([df.iloc[te_idx][phys_base].values, res_te])

        clfs = {
            "LogisticRegression": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=600, C=0.5)),
            "RandomForest": make_pipeline(SimpleImputer(strategy="median"), RandomForestClassifier(n_estimators=200, min_samples_leaf=3, n_jobs=-1, random_state=42)),
            "HistGradientBoosting": HistGradientBoostingClassifier(max_iter=150, max_depth=5, learning_rate=0.05, l2_regularization=2.0, random_state=42),
        }
        for cname, base_m in clfs.items():
            m_r = make_pipeline(*[base_m]) if False else base_m
            from sklearn.base import clone
            mr = clone(base_m)
            mr.fit(X_tr_raw, y[tr_idx])
            oof_raw_probs[cname][te_idx] = mr.predict_proba(X_te_raw)[:, 1]

            mp = clone(base_m)
            mp.fit(X_tr_phys, y[tr_idx])
            oof_phys_probs[cname][te_idx] = mp.predict_proba(X_te_phys)[:, 1]

    # Fold metrics & Isotonic calibration
    def summarize_oof(probs_arr: np.ndarray) -> Dict[str, Any]:
        rocs, prs, f1s, baccs = [], [], [], []
        iso_oof = np.zeros_like(probs_arr)
        for tr_idx, te_idx in sgkf.split(df, y, groups):
            p_te = probs_arr[te_idx]
            rocs.append(roc_auc_score(y[te_idx], p_te))
            prs.append(average_precision_score(y[te_idx], p_te))
            f1s.append(f1_score(y[te_idx], (p_te >= 0.5).astype(int)))
            baccs.append(balanced_accuracy_score(y[te_idx], (p_te >= 0.5).astype(int)))
            iso = IsotonicRegression(out_of_bounds="clip").fit(probs_arr[tr_idx], y[tr_idx])
            iso_oof[te_idx] = iso.predict(p_te)
        cal_raw = CalibrationEvaluator.evaluate_binary_calibration(y, probs_arr, n_bins=10)
        cal_iso = CalibrationEvaluator.evaluate_binary_calibration(y, iso_oof, n_bins=10)
        return {
            "roc_auc": {"mean": round(float(np.mean(rocs)), 4), "std": round(float(np.std(rocs)), 4)},
            "pr_auc": {"mean": round(float(np.mean(prs)), 4), "std": round(float(np.std(prs)), 4)},
            "f1": {"mean": round(float(np.mean(f1s)), 4), "std": round(float(np.std(f1s)), 4)},
            "balanced_acc": {"mean": round(float(np.mean(baccs)), 4), "std": round(float(np.std(baccs)), 4)},
            "raw_brier": cal_raw["brier_score"],
            "raw_ece": cal_raw["expected_calibration_error"],
            "iso_brier": cal_iso["brier_score"],
            "iso_ece": cal_iso["expected_calibration_error"],
        }

    return {
        "n_flights_total": int(len(df)),
        "n_pre_maintenance_fault": int((y == 1).sum()),
        "n_post_maintenance_nominal": int((y == 0).sum()),
        "top_maintenance_categories": {k: int(v) for k, v in df[df["y"] == 1]["maint_label"].value_counts().head(8).items()},
        "statistical_biomarkers": stat_tests,
        "static_poh_redline": {"roc_auc": round(poh_roc, 4), "pr_auc": round(poh_pr, 4)},
        "raw_telemetry_models": {k: summarize_oof(v) for k, v in oof_raw_probs.items()},
        "physics_conditioned_models": {k: summarize_oof(v) for k, v in oof_phys_probs.items()},
    }


# ---------------------------------------------------------------------------
# 3B. REAL LiU-ICE HARDWARE ZERO-SHOT CROSS-DRIVE-CYCLE (FTP-75 -> WLTP)
# ---------------------------------------------------------------------------
def _parse_liu_label(fname: str) -> str:
    if "_NF" in fname:
        return "NF"
    if "_f_pic_" in fname:
        return "f_pic"
    if "_f_pim_" in fname:
        return "f_pim"
    if "_f_waf_" in fname:
        return "f_waf"
    if "_f_iml_" in fname:
        return "f_iml_leak"
    return "UNKNOWN"


def run_liuice_benchmark() -> Dict[str, Any]:
    R_AIR = 287.05
    VD_2L = 0.0020  # 2.0L 4-cylinder bench displacement

    ftp_files = sorted(glob.glob(str(ROOT / "trainingdata" / "ftp75city2_*.csv")))
    wltp_test_files = sorted(glob.glob(str(ROOT / "testdata" / "wltp_*.csv")))
    wltp_6mm = ROOT / "trainingdata" / "wltp_f_iml_6mm.csv"
    if wltp_6mm.exists():
        wltp_test_files.append(str(wltp_6mm))

    def load_with_physics(paths: List[str], stride: int = 10) -> pd.DataFrame:
        dfs = []
        for p in paths:
            fn = Path(p).name
            lbl = _parse_liu_label(fn)
            d = pd.read_csv(p).iloc[::stride].copy().reset_index(drop=True)
            d["file"] = fn
            d["fault_class"] = lbl
            # Active speed-density physical air mass base (kg/s)
            n_rps = d["engine_speed"] / (2.0 * math.pi)
            d["n_rps"] = n_rps
            d["sd_ideal_maf"] = (d["intake_manifold_pressure"] * VD_2L * (n_rps / 2.0)) / (R_AIR * np.maximum(240.0, d["intercooler_temperature"]))
            d["pressure_drop_ic_to_im"] = d["Intercooler_pressure"] - d["intake_manifold_pressure"]
            d["pressure_ratio_ic_amb"] = d["Intercooler_pressure"] / np.maximum(50000.0, d["ambient_pressure"])
            d["maf_to_fuel_ratio"] = d["air_mass_flow"] / np.maximum(1e-6, d["injected_fuel_mass"] * n_rps * 2.0)
            dfs.append(d)
        return pd.concat(dfs, ignore_index=True)

    df_ftp = load_with_physics(ftp_files, stride=10)
    df_wltp = load_with_physics(wltp_test_files, stride=10)

    # Fit ONLY the bounded dimensionless Speed-Density volumetric efficiency model on FTP-75 NF
    # (P_im/P_ic boost ratios are NOT extrapolated linearly from unboosted city cycle to highway WLTP!)
    ftp_nf = df_ftp[df_ftp["fault_class"] == "NF"]
    sd_X_cols = ["sd_ideal_maf", "n_rps", "intake_manifold_pressure", "throttle_position"]
    reg_maf = make_pipeline(StandardScaler(), Ridge(alpha=1.0)).fit(ftp_nf[sd_X_cols].values, ftp_nf["air_mass_flow"].values)

    raw_cols = [
        "Intercooler_pressure", "intercooler_temperature", "intake_manifold_pressure",
        "air_mass_flow", "engine_speed", "throttle_position", "wastegate_position",
        "injected_fuel_mass", "ambient_pressure", "ambient_temperature",
    ]

    for df_split in (df_ftp, df_wltp):
        df_split["ve_ratio"] = df_split["air_mass_flow"] / np.maximum(1e-5, df_split["sd_ideal_maf"])
        df_split["res_maf_sd"] = df_split["air_mass_flow"].values - reg_maf.predict(df_split[sd_X_cols].values)
        df_split["rel_res_maf_sd"] = df_split["res_maf_sd"] / np.maximum(0.003, np.abs(reg_maf.predict(df_split[sd_X_cols].values)))
        # Strictly within-range dimensionless physics ratios (bounded across NA <-> boosted regimes)
        df_split["thr_throttle_norm_pr"] = (df_split["intake_manifold_pressure"] / np.maximum(1e3, df_split["Intercooler_pressure"])) - (0.25 + 0.72 * np.clip(df_split["throttle_position"] / 100.0, 0.0, 1.0))

    res_cols = ["ve_ratio", "res_maf_sd", "rel_res_maf_sd", "pressure_drop_ic_to_im", "pressure_ratio_ic_amb", "thr_throttle_norm_pr", "maf_to_fuel_ratio"]
    for df_split in (df_ftp, df_wltp):
        g = df_split.groupby("file", sort=False)
        for rc in ("ve_ratio", "rel_res_maf_sd", "thr_throttle_norm_pr"):
            df_split[f"{rc}_rmean5"] = g[rc].transform(lambda s: s.rolling(5, min_periods=1).mean())
    phys_cols = raw_cols + res_cols + ["ve_ratio_rmean5", "rel_res_maf_sd_rmean5", "thr_throttle_norm_pr_rmean5"]

    # Task 1A: 4-Class Cross-Cycle Sensor Fault Isolation (Train FTP-75 -> Test WLTP, balanced sample weights)
    tr4 = df_ftp[df_ftp["fault_class"].isin(["NF", "f_pic", "f_pim", "f_waf"])].copy()
    te4 = df_wltp[df_wltp["fault_class"].isin(["NF", "f_pic", "f_pim", "f_waf"])].copy()
    le = LabelEncoder().fit(tr4["fault_class"].values)
    y_tr4 = le.transform(tr4["fault_class"].values)
    y_te4 = le.transform(te4["fault_class"].values)

    # Balanced weights handle single NF trajectory vs 6 each of fault trajectories in FTP-75
    cls_counts = np.bincount(y_tr4)
    samp_w = len(y_tr4) / (len(cls_counts) * cls_counts[y_tr4])

    cross_cycle = {}
    for feat_tag, fcols in [("Raw_Sensors_Only", raw_cols), ("With_MVEM_SpeedDensity_Physics", phys_cols)]:
        cross_cycle[feat_tag] = {}
        for m_name, mdl in [
            ("LogisticRegression", make_pipeline(StandardScaler(), LogisticRegression(max_iter=600, class_weight="balanced"))),
            ("RandomForest", RandomForestClassifier(n_estimators=150, class_weight="balanced", n_jobs=-1, random_state=42)),
            ("HistGradientBoosting", HistGradientBoostingClassifier(max_iter=150, max_depth=8, class_weight="balanced", random_state=42)),
        ]:
            mdl.fit(tr4[fcols].values, y_tr4)
            preds = mdl.predict(te4[fcols].values)
            cross_cycle[feat_tag][m_name] = {
                "accuracy": round(float(accuracy_score(y_te4, preds)), 4),
                "balanced_acc": round(float(balanced_accuracy_score(y_te4, preds)), 4),
                "macro_f1": round(float(f1_score(y_te4, preds, average="macro")), 4),
            }

    # Task 1B: Within-WLTP Leave-Files-Out (StratifiedGroupKFold on hardware turbo boost trajectories)
    # Combines WLTP files from trainingdata & testdata without duplicate NF if duplicated
    all_wltp_paths = sorted(set(glob.glob(str(ROOT / "trainingdata" / "wltp_*.csv")) + glob.glob(str(ROOT / "testdata" / "wltp_*.csv"))))
    df_wltp_all = load_with_physics(all_wltp_paths, stride=10)
    df_wltp_all["ve_ratio"] = df_wltp_all["air_mass_flow"] / np.maximum(1e-5, df_wltp_all["sd_ideal_maf"])
    df_wltp_all["res_maf_sd"] = df_wltp_all["air_mass_flow"].values - reg_maf.predict(df_wltp_all[sd_X_cols].values)
    df_wltp_all["rel_res_maf_sd"] = df_wltp_all["res_maf_sd"] / np.maximum(0.003, np.abs(reg_maf.predict(df_wltp_all[sd_X_cols].values)))
    df_wltp_all["thr_throttle_norm_pr"] = (df_wltp_all["intake_manifold_pressure"] / np.maximum(1e3, df_wltp_all["Intercooler_pressure"])) - (0.25 + 0.72 * np.clip(df_wltp_all["throttle_position"] / 100.0, 0.0, 1.0))
    gw = df_wltp_all.groupby("file", sort=False)
    for rc in ("ve_ratio", "rel_res_maf_sd", "thr_throttle_norm_pr"):
        df_wltp_all[f"{rc}_rmean5"] = gw[rc].transform(lambda s: s.rolling(5, min_periods=1).mean())
    w4 = df_wltp_all[df_wltp_all["fault_class"].isin(["NF", "f_pic", "f_pim", "f_waf"])].copy()
    yw4 = le.transform(w4["fault_class"].values)
    gw4 = w4["file"].values
    sgkf_w = StratifiedGroupKFold(n_splits=3)
    within_wltp = {}
    for feat_tag, fcols in [("Raw_Sensors_Only", raw_cols), ("With_MVEM_SpeedDensity_Physics", phys_cols)]:
        baccs, mf1s = [], []
        for tr, te in sgkf_w.split(w4[fcols].values, yw4, gw4):
            m = HistGradientBoostingClassifier(max_iter=150, max_depth=8, class_weight="balanced", random_state=42)
            m.fit(w4[fcols].values[tr], yw4[tr])
            pr = m.predict(w4[fcols].values[te])
            baccs.append(balanced_accuracy_score(yw4[te], pr))
            mf1s.append(f1_score(yw4[te], pr, average="macro", zero_division=0))
        within_wltp[feat_tag] = {
            "balanced_acc": {"mean": round(float(np.mean(baccs)), 4), "std": round(float(np.std(baccs)), 4)},
            "macro_f1": {"mean": round(float(np.mean(mf1s)), 4), "std": round(float(np.std(mf1s)), 4)},
        }

    # Task 2: ZERO-SHOT Unseen Physical Air Leak Detection (WLTP NF_2 vs wltp_f_iml_4mm / 6mm)
    iso_raw = make_pipeline(StandardScaler(), IsolationForest(n_estimators=150, random_state=42, n_jobs=-1))
    iso_raw.fit(ftp_nf[raw_cols].values)
    ftp_nf_updated = df_ftp[df_ftp["fault_class"] == "NF"]
    ve_mean = float(ftp_nf_updated["ve_ratio"].mean())
    ve_std = max(1e-4, float(ftp_nf_updated["ve_ratio"].std()))
    sd_res_mean = float(ftp_nf_updated["rel_res_maf_sd"].mean())
    sd_res_std = max(1e-4, float(ftp_nf_updated["rel_res_maf_sd"].std()))

    leak_eval = {}
    wltp_nf2 = df_wltp[df_wltp["file"] == "wltp_NF_2.csv"]
    for leak_name in ["wltp_f_iml_4mm.csv", "wltp_f_iml_6mm.csv"]:
        sub_l = df_wltp[df_wltp["file"] == leak_name]
        if sub_l.empty:
            continue
        comb = pd.concat([wltp_nf2, sub_l], ignore_index=True)
        y_l = (comb["file"] == leak_name).astype(int).values
        s_raw = -iso_raw.score_samples(comb[raw_cols].values)
        s_ve = np.abs((comb["ve_ratio"].values - ve_mean) / ve_std)
        s_sd_only = np.abs((comb["rel_res_maf_sd"].values - sd_res_mean) / sd_res_std)
        leak_eval[leak_name] = {
            "n_samples": int(len(comb)),
            "raw_isoforest_roc_auc": round(float(roc_auc_score(y_l, s_raw)), 4),
            "volumetric_eff_deviation_roc_auc": round(float(roc_auc_score(y_l, s_ve)), 4),
            "speed_density_maf_residual_roc_auc": round(float(roc_auc_score(y_l, s_sd_only)), 4),
            "speed_density_maf_residual_pr_auc": round(float(average_precision_score(y_l, s_sd_only)), 4),
        }

    return {
        "ftp_train_files": len(ftp_files),
        "ftp_train_rows": int(len(df_ftp)),
        "wltp_test_files": len(wltp_test_files),
        "wltp_test_rows": int(len(df_wltp)),
        "cross_cycle_sensor_isolation_ftp_to_wltp": cross_cycle,
        "within_wltp_groupkfold_sensor_isolation": within_wltp,
        "unseen_physical_intake_leak_zeroshot": leak_eval,
    }


# ---------------------------------------------------------------------------
# 3C. DOMAIN-ISOLATED ANOMALY CLEANUP + QUARANTINED C-MAPSS FD001 PROXY CHECK
# ---------------------------------------------------------------------------
def run_domain_isolation_and_cmapss() -> Dict[str, Any]:
    # 1. Domain Isolation Fix on anomaly_detection_model_ready.parquet
    ad_path = ROOT / "data" / "model_ready" / "anomaly_detection" / "anomaly_detection_model_ready.parquet"
    df_ad = pd.read_parquet(ad_path)
    num_cols = [c for c in df_ad.columns if pd.api.types.is_numeric_dtype(df_ad[c]) and c not in ("is_anomaly", "time_sec", "timestep", "random_seed", "is_synthetic")]

    # Pooled broken behavior (zero-fill 233 sparse cols)
    X_pool = df_ad[num_cols].fillna(0.0).values
    y_pool = df_ad["is_anomaly"].astype(int).values
    iso_pool = IsolationForest(n_estimators=100, random_state=42, n_jobs=-1).fit(X_pool[y_pool == 0])
    s_pool = -iso_pool.score_samples(X_pool)
    pooled_auc = float(roc_auc_score(y_pool, s_pool))

    # Fixed domain-isolated AERO_PISTON_TESTBED (drop missing schema cols instead of zero-fill!)
    sub_tp = df_ad[df_ad["source_domain"] == "AERO_PISTON_TESTBED"].copy()
    valid_cols = [c for c in num_cols if sub_tp[c].isna().mean() < 0.1]
    X_tp = sub_tp[valid_cols].dropna().values
    idx_clean = sub_tp[valid_cols].dropna().index
    y_tp = sub_tp.loc[idx_clean, "is_anomaly"].astype(int).values
    nom_tp = X_tp[y_tp == 0]
    # Fit strictly on first 70% nominal, test on remaining 30% nominal + all anomalies (zero test-set leak)
    n_tr = int(0.7 * len(nom_tp))
    iso_clean = make_pipeline(StandardScaler(), IsolationForest(n_estimators=150, random_state=42, n_jobs=-1))
    iso_clean.fit(nom_tp[:n_tr])
    eval_X = np.vstack([nom_tp[n_tr:], X_tp[y_tp == 1]])
    eval_y = np.concatenate([np.zeros(len(nom_tp) - n_tr), np.ones(int((y_tp == 1).sum()))])
    s_clean = -iso_clean.score_samples(eval_X)
    isolated_auc = float(roc_auc_score(eval_y, s_clean))
    isolated_pr = float(average_precision_score(eval_y, s_clean))

    # 2. Quarantined C-MAPSS FD001 Jet-Turbine Proxy RUL (RandomForest vs Ridge, unit-level NASA check)
    cm_dir = ROOT / "6. Turbofan Engine Degradation Simulation Data Set" / "CMAPSSData"
    cols_cm = ["unit", "cycle", "op1", "op2", "op3"] + [f"s{i}" for i in range(1, 22)]
    tr_cm = pd.read_csv(cm_dir / "train_FD001.txt", sep=r"\s+", header=None, names=cols_cm)
    te_cm = pd.read_csv(cm_dir / "test_FD001.txt", sep=r"\s+", header=None, names=cols_cm)
    rul_cm = pd.read_csv(cm_dir / "RUL_FD001.txt", header=None, names=["rul"])

    # Piece-wise linear RUL cap 125 cycles (standard literature convention)
    max_cyc = tr_cm.groupby("unit")["cycle"].transform("max")
    tr_cm["rul"] = np.minimum(125.0, max_cyc - tr_cm["cycle"])

    # Informative varying FD001 sensors (excluding constant/near-zero variance ones)
    var_s = [c for c in [f"s{i}" for i in range(1, 22)] if tr_cm[c].std() > 1e-4]
    feat_cm = var_s + [f"{c}_rm5" for c in var_s]
    for df_c in (tr_cm, te_cm):
        g = df_c.groupby("unit", sort=False)
        for c in var_s:
            df_c[f"{c}_rm5"] = g[c].transform(lambda s: s.rolling(5, min_periods=1).mean())

    te_last = te_cm.groupby("unit", as_index=False).last()
    from sklearn.ensemble import HistGradientBoostingRegressor
    reg = HistGradientBoostingRegressor(max_iter=200, max_depth=5, learning_rate=0.05, random_state=42)
    reg.fit(tr_cm[feat_cm].values, tr_cm["rul"].values)
    pred_rul = np.clip(reg.predict(te_last[feat_cm].values), 0.0, 150.0)
    true_rul = rul_cm["rul"].values

    return {
        "anomaly_domain_isolation": {
            "pooled_parquet_cols_with_nan": int((df_ad[num_cols].isna().sum() > 0).sum()),
            "pooled_zero_imputed_auc": round(pooled_auc, 4),
            "isolated_domain_valid_cols": len(valid_cols),
            "isolated_domain_roc_auc": round(isolated_auc, 4),
            "isolated_domain_pr_auc": round(isolated_pr, 4),
        },
        "quarantined_cmapss_fd001": {
            "status": "QUARANTINED_JET_PROXY_DISABLED_IN_AE330_RUNTIME",
            "test_units": int(len(true_rul)),
            "mae_cycles": round(float(mean_absolute_error(true_rul, pred_rul)), 2),
            "rmse_cycles": round(float(math.sqrt(mean_squared_error(true_rul, pred_rul))), 2),
        },
    }


def main():
    t0 = time.perf_counter()
    print("Running Exp 3a: FAA/UND NGAFID Real Piston Fleet (~600 flights)...")
    ngafid = run_ngafid_benchmark(max_per_class=300)

    print("Running Exp 3b: Real LiU-ICE Zero-Shot Drive-Cycle Transfer (FTP-75 -> WLTP)...")
    liuice = run_liuice_benchmark()

    print("Running Exp 3c: Domain-Isolated Anomaly Fix & Quarantined C-MAPSS FD001...")
    dom_cm = run_domain_isolation_and_cmapss()

    out = {
        "ngafid_real_fleet": ngafid,
        "liuice_real_hardware_transfer": liuice,
        "domain_and_cmapss": dom_cm,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
    }
    (OUT_DIR / "exp3_real_ngafid_and_liuice.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
    print(f"\nSaved {OUT_DIR / 'exp3_real_ngafid_and_liuice.json'}")


if __name__ == "__main__":
    main()
