#!/usr/bin/env python3
"""
SPECTAR Research Experiment Suite 1:
1. True First-Law Energy Conservation Audit of DigitalTwinCore RK4 ODE States
   (both dynamic transient @ 112.5s and near-equilibrium @ 600s, plus Plant ThermalModel audit)
2. 35-Flight Dynamic AE330 Benchmark Comparing:
   - Static Certified Redlines (EASA TCDS E.200)
   - SPECTAR Existing Algebraic ExpectedBehaviourModel (Uncalibrated Cross-Module Audit)
   - Plant-Calibrated Algebraic Surrogate MVEM (Calibrated Alg-MVEM, nominal-only ridge degree-2)
   - Availability-Gated 3-Node Closed-Loop EKF Thermal Observer (Thermal-EKF, +/-6% plant-model mismatch)
   Evaluated under FULL_AE330_SENSORS and SPARSE_NO_MAP_NO_COOLANT profiles.
All outputs saved strictly under research_paper/results/.
"""

import json
import math
import time
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, average_precision_score

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from physics.digital_twin.twin_core import DigitalTwinCore
from physics.digital_twin.expected_behaviour import ExpectedBehaviourModel
from physics.engine.engine_parameters import EngineParameters
from physics.engine.engine_state import EngineInputs
from physics.thermodynamics.heat_balance import HeatBalanceModel
from digital_twin.simulation.reference_engine import ReferenceEngineAE330
from digital_twin.simulation.fault_models import FaultConfig, FaultInjectionEngine
from digital_twin.simulation.engine_dynamics import EngineDynamicSimulator
from digital_twin.simulation.thermal_model import ThermalModel
from digital_twin.simulation.lubrication_model import LubricationModel

OUT_DIR = ROOT / "research_paper" / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. TRUE FIRST-LAW THERMODYNAMIC CONSERVATION AUDIT ON ODE STATES
# ---------------------------------------------------------------------------
def run_true_first_law_audit() -> Dict[str, Any]:
    """
    Runs DigitalTwinCore ODEs dynamically and evaluates true First-Law energy
    closure directly from ODE state variables (never hardcoded power constants).
    """
    params = EngineParameters()
    cases = [
        ("Takeoff (100% thr, SL, 112.5s)", 100.0, 45.0, 15.0, 1.01325, 450),
        ("Cruise (75% thr, 2000m, 112.5s)", 75.0, 50.0, 2.0, 0.7950, 450),
        ("High-Power Climb (90% thr, 1500m, 112.5s)", 90.0, 42.0, 5.25, 0.8456, 450),
        ("Cruise Near-Steady (75% thr, 2000m, 600s)", 75.0, 50.0, 2.0, 0.7950, 2400),
    ]
    rows = []
    for name, th, ias, tamb, pamb, n_steps in cases:
        twin = DigitalTwinCore(params=params)
        inp = EngineInputs(
            throttle_pct=th,
            propeller_pitch_deg=16.0,
            target_rpm=params.takeoff_rpm,
            ambient_temperature_c=tamb,
            ambient_pressure_bar=pamb,
            indicated_airspeed_mps=ias,
        )
        dt = 0.25
        for _ in range(n_steps):
            out = twin.step_simulation(inp, dt)
        st = out.state
        su = twin.state_updater

        omega = (2.0 * math.pi * st.engine_speed_rpm) / 60.0
        q_fuel = su.fuel_model.volumetric_to_mass_flow(st.fuel_flow_lph, 20.0) * params.lhv_j_kg
        p_ind = st.indicated_torque_nm * omega
        t_fric, _, _ = su.losses_model.calculate_losses(
            st.engine_speed_rpm, st.manifold_pressure_bar * 30.0, st.manifold_pressure_bar, st.oil_temperature_c
        )
        p_fric = t_fric * omega
        p_brake = max(0.0, p_ind - p_fric)

        ram_air = max(0.25, ias / 45.0)
        thermostat = max(0.05, min(1.0, (st.coolant_temperature_c - 75.0) / 15.0))
        q_rad = thermostat * (params.radiator_heat_transfer_coeff * ram_air * params.radiator_area_m2 * 20.0) * (st.coolant_temperature_c - tamb)
        q_block = 15.0 * (st.coolant_temperature_c - tamb)
        q_exh = 0.35 * q_fuel
        dcht_dt, dcool_dt, doil_dt = su.thermal_model.calculate_derivatives(
            st.cylinder_head_temperature_c, st.coolant_temperature_c, st.oil_temperature_c,
            q_fuel, t_fric, st.engine_speed_rpm, tamb, ram_air
        )
        q_stored = (
            params.head_capacitance_j_k * dcht_dt
            + params.coolant_capacitance_j_k * dcool_dt
            + params.oil_capacitance_j_k * doil_dt
        )
        balance = HeatBalanceModel.audit_energy_balance(
            q_dot_fuel_w=q_fuel,
            p_brake_w=p_brake,
            p_fric_w=p_fric,
            q_rad_out_w=q_rad + q_block + q_stored,
            q_exhaust_w=q_exh,
        )
        rows.append({
            "case": name,
            "final_rpm": round(st.engine_speed_rpm, 1),
            "final_map_bar": round(st.manifold_pressure_bar, 3),
            "final_fuel_lph": round(st.fuel_flow_lph, 2),
            "final_cht_c": round(st.cylinder_head_temperature_c, 2),
            "final_coolant_c": round(st.coolant_temperature_c, 2),
            "final_oil_c": round(st.oil_temperature_c, 2),
            "q_fuel_kw": round(q_fuel / 1000.0, 2),
            "p_brake_kw": round(p_brake / 1000.0, 2),
            "p_fric_kw": round(p_fric / 1000.0, 2),
            "q_rad_block_kw": round((q_rad + q_block) / 1000.0, 2),
            "q_exh_kw": round(q_exh / 1000.0, 2),
            "q_stored_kw": round(q_stored / 1000.0, 2),
            "unaccounted_kw": round(balance["q_unaccounted_w"] / 1000.0, 2),
            "closure_error_pct": balance["closure_error_pct"],
            "within_10pct_gate": balance["is_conserved"],
        })
    return {"cases": rows}


# ---------------------------------------------------------------------------
# 2. CLOSED-LOOP 3-NODE EKF THERMAL OBSERVER (WITH MISSINGNESS MASKING)
# ---------------------------------------------------------------------------
class ThermalEKFObserver:
    """
    Discrete 3-node Extended Kalman Filter tracking x = [T_cht_K, T_cool_K, T_oil_K]^T
    governed by the AE330 lumped-capacitance thermal ODEs with realistic parametric
    mismatch (+/-6% across conductances/capacitances) and unknown ambient prior bias.
    """

    def __init__(self, mismatch_seed: int = 0, dt: float = 0.5):
        import dataclasses
        rng = np.random.default_rng(7000 + mismatch_seed)
        base_eng = ReferenceEngineAE330()
        # Apply honest structural/parametric mismatch so observer != simulator oracle
        self.engine = dataclasses.replace(
            base_eng,
            head_mass_kg=base_eng.head_mass_kg * float(rng.uniform(0.94, 1.06)),
            coolant_mass_kg=base_eng.coolant_mass_kg * float(rng.uniform(0.94, 1.06)),
            oil_mass_kg=base_eng.oil_mass_kg * float(rng.uniform(0.94, 1.06)),
        )

        self.thermal = ThermalModel(self.engine)
        self.thermal.k_comb_to_head *= float(rng.uniform(0.95, 1.05))
        self.thermal.k_head_to_coolant *= float(rng.uniform(0.94, 1.06))
        self.thermal.base_radiator_effectiveness *= float(rng.uniform(0.94, 1.06))
        self.thermal.k_oil_to_coolant *= float(rng.uniform(0.94, 1.06))
        self.lubrication = LubricationModel(self.engine)
        self.lubrication.pump_disp_m3_per_rev *= float(rng.uniform(0.95, 1.05))
        self.lubrication.bearing_resistance_m_inv3 *= float(rng.uniform(0.95, 1.05))
        self.load_bias_egt = float(rng.uniform(0.95, 1.05))

        self.dt = dt
        self.x = np.array([420.0, 355.0, 375.0], dtype=float)  # Kelvin
        self.P = np.diag([4.0, 2.5, 2.5])
        # Discrete process covariance aligned with 0.5s model-mismatch + sub-second unmodeled dynamics
        self.Q = np.diag([0.20, 0.08, 0.10]) * dt
        # Measurement variances grounded in SensorMeasurementModel (+ slight parametric bias allowance)
        self.R_full = np.array([1.20 ** 2, 0.65 ** 2, 0.85 ** 2], dtype=float)
        self.initialized = False

    def reset(self, t_cht_c: Optional[float], t_cool_c: Optional[float], t_oil_c: Optional[float], t_amb_c: float = 15.0):
        self.x = np.array([
            (t_cht_c + 273.15) if (t_cht_c is not None and math.isfinite(t_cht_c)) else (t_amb_c + 273.15 + 145.0),
            (t_cool_c + 273.15) if (t_cool_c is not None and math.isfinite(t_cool_c)) else (t_amb_c + 273.15 + 68.0),
            (t_oil_c + 273.15) if (t_oil_c is not None and math.isfinite(t_oil_c)) else (t_amb_c + 273.15 + 95.0),
        ], dtype=float)
        self.P = np.diag([9.0, 6.0, 6.0])
        self.initialized = True

    def _f(
        self, x_k: np.ndarray, t_amb_k: float, ias_mps: float, rho_air: float, p_brake_kw: float, p_fric_w: float, egt_k: float
    ) -> np.ndarray:
        res = self.thermal.compute_thermal_derivatives(
            t_cht_k=float(x_k[0]),
            t_cool_k=float(x_k[1]),
            t_oil_k=float(x_k[2]),
            t_amb_k=t_amb_k,
            airspeed_mps=ias_mps,
            air_density_kg_m3=rho_air,
            p_brake_kw=p_brake_kw,
            p_fric_w=p_fric_w,
            avg_egt_k=egt_k,
            radiator_fouling_factor=0.0,
            coolant_leak_factor=0.0,
        )
        return np.array([res["d_cht_dt_k_per_s"], res["d_cool_dt_k_per_s"], res["d_oil_dt_k_per_s"]], dtype=float)

    def _jacobian_fd(
        self, x_k: np.ndarray, dt: float, t_amb_k: float, ias_mps: float, rho_air: float, p_brake_kw: float, p_fric_w: float, egt_k: float
    ) -> np.ndarray:
        eps = 1e-2
        F = np.eye(3)
        f0 = self._f(x_k, t_amb_k, ias_mps, rho_air, p_brake_kw, p_fric_w, egt_k)
        for j in range(3):
            xp = x_k.copy()
            xp[j] += eps
            fp = self._f(xp, t_amb_k, ias_mps, rho_air, p_brake_kw, p_fric_w, egt_k)
            F[:, j] += dt * (fp - f0) / eps
        return F

    def step(
        self,
        dt: float,
        rpm: float,
        fuel_lph: Optional[float],
        amb_t_c: float,
        amb_p_bar: float,
        ias_mps: Optional[float],
        egt_avg_c: Optional[float],
        meas_cht_c: Optional[float],
        meas_cool_c: Optional[float],
        meas_oil_c: Optional[float],
        throttle_pct: Optional[float],
    ) -> Dict[str, Any]:
        if not self.initialized:
            self.reset(meas_cht_c, meas_cool_c, meas_oil_c, amb_t_c)

        t_amb_k = amb_t_c + 273.15
        rho_air = (amb_p_bar * 100000.0) / (287.05 * max(210.0, t_amb_k))
        ias = float(ias_mps) if (ias_mps is not None and math.isfinite(ias_mps)) else 45.0

        # Estimate mechanical power inputs without leaking faulted brake torque or requiring MAP
        eff_fuel = float(fuel_lph) if (fuel_lph is not None and math.isfinite(fuel_lph)) else (3.0 + 34.0 * (max(0.0, min(100.0, throttle_pct or 50.0)) / 100.0) ** 1.15)
        m_dot_f = (max(0.0, eff_fuel) / 3600000.0) * 810.0
        q_chem_kw = (m_dot_f * 42800000.0) / 1000.0
        # Nominal diesel brake thermal efficiency (~0.355 at high load)
        eta_b = 0.31 + 0.05 * min(1.0, eff_fuel / 35.0)
        p_brake_kw = max(8.0, min(135.0, q_chem_kw * eta_b))
        # Friction power approximation (~11-18% proportional to RPM^2)
        p_fric_w = 4500.0 + 13500.0 * ((max(800.0, rpm) / 3880.0) ** 1.65)
        egt_k = (float(egt_avg_c) + 273.15) if (egt_avg_c is not None and math.isfinite(egt_avg_c)) else (t_amb_k + 450.0 + 250.0 * (p_brake_kw / 132.0))

        # Heun sub-step integration
        n_sub = max(1, int(math.ceil(dt / 0.1)))
        sub_dt = dt / n_sub
        x_pred = self.x.copy()
        for _ in range(n_sub):
            k1 = self._f(x_pred, t_amb_k, ias, rho_air, p_brake_kw, p_fric_w, egt_k)
            k2 = self._f(x_pred + sub_dt * k1, t_amb_k, ias, rho_air, p_brake_kw, p_fric_w, egt_k)
            x_pred = x_pred + 0.5 * sub_dt * (k1 + k2)

        F = self._jacobian_fd(self.x, dt, t_amb_k, ias, rho_air, p_brake_kw, p_fric_w, egt_k)
        P_pred = F @ self.P @ F.T + self.Q

        y_vec_k = [
            (float(meas_cht_c) + 273.15) if (meas_cht_c is not None and math.isfinite(meas_cht_c)) else None,
            (float(meas_cool_c) + 273.15) if (meas_cool_c is not None and math.isfinite(meas_cool_c)) else None,
            (float(meas_oil_c) + 273.15) if (meas_oil_c is not None and math.isfinite(meas_oil_c)) else None,
        ]
        avail_idx = [i for i, v in enumerate(y_vec_k) if v is not None]
        innov_z = np.full(3, np.nan)

        if avail_idx:
            H = np.zeros((len(avail_idx), 3))
            y_avail = np.zeros(len(avail_idx))
            R_sub = np.zeros((len(avail_idx), len(avail_idx)))
            for r_i, c_i in enumerate(avail_idx):
                H[r_i, c_i] = 1.0
                y_avail[r_i] = y_vec_k[c_i]
                R_sub[r_i, r_i] = self.R_full[c_i]

            nu = y_avail - H @ x_pred
            S = H @ P_pred @ H.T + R_sub
            for r_i, c_i in enumerate(avail_idx):
                innov_z[c_i] = float(nu[r_i] / math.sqrt(max(1e-6, S[r_i, r_i])))

            # Bounded Huber-like innovation gain damping prevents fault energy absorption
            gate = np.array([min(1.0, 1.8 / max(1e-6, abs(innov_z[c_i]))) if abs(innov_z[c_i]) > 1.8 else 1.0 for c_i in avail_idx])
            K = P_pred @ H.T @ np.linalg.inv(S)
            K_eff = K * gate[None, :]
            self.x = x_pred + K @ (nu * gate)
            I = np.eye(3)
            self.P = (I - K_eff @ H) @ P_pred @ (I - K_eff @ H).T + K_eff @ R_sub @ K_eff.T
        else:
            self.x = x_pred
            self.P = P_pred

        # Analytical Oil Pressure & EGT expectation from observer's own physics sub-models
        lub_exp = self.lubrication.evaluate_lubrication(rpm, self.x[2], oil_loss_factor=0.0, relief_valve_stuck_open=False)
        exp_oilp = float(lub_exp["oil_pressure_bar"])
        # Nominal diesel lambda curve with RPM/fuel load & expected EGT (with +-5% observer plant mismatch)
        lambda_nom = max(1.35, min(3.6, 3.2 - 1.65 * min(1.0, p_brake_kw / 132.0)))
        t_im_est_k = t_amb_k + 12.0 + 38.0 * min(1.0, p_brake_kw / 132.0)
        exp_egt_c = float(self.thermal.compute_steady_egt(t_im_est_k, lambda_nom, p_brake_kw * self.load_bias_egt)["avg_egt_c"])

        max_abs_z = float(np.nanmax(np.abs(innov_z))) if avail_idx else 0.0
        return {
            "pred_cht_c": float(x_pred[0] - 273.15),
            "pred_cool_c": float(x_pred[1] - 273.15),
            "pred_oil_c": float(x_pred[2] - 273.15),
            "pred_oilp_bar": exp_oilp,
            "pred_egt_c": exp_egt_c,
            "z_cht": None if np.isnan(innov_z[0]) else float(innov_z[0]),
            "z_cool": None if np.isnan(innov_z[1]) else float(innov_z[1]),
            "z_oil": None if np.isnan(innov_z[2]) else float(innov_z[2]),
            "max_abs_thermal_z": max_abs_z,
        }


# ---------------------------------------------------------------------------
# 3. NOMINAL CALIBRATION FOR FAIR ALGEBRAIC SURROGATE MVEM BASELINE
# ---------------------------------------------------------------------------
def fit_calibrated_algebraic_mvem() -> Dict[str, Any]:
    """
    Fits a static degree-2 polynomial steady-state baseline strictly on
    48 independent nominal settled points (zero fault data) so the algebraic
    comparator is well-conditioned across altitudes, throttles, and delta-ISA.
    """
    ref = ReferenceEngineAE330()
    X_rows, y_cht, y_cool, y_oil, y_egt, y_oilp, y_map = [], [], [], [], [], [], []
    for alt in (100.0, 1000.0, 2200.0, 3500.0):
        for th in (35.0, 55.0, 75.0, 95.0):
            for disa in (-8.0, 6.0, 20.0):
                ias = 35.0 + 0.17 * th
                sim = EngineDynamicSimulator(ref, FaultInjectionEngine([]), delta_t_isa_k=disa, random_seed=int(alt + th + disa + 50))
                sim.set_settled_operating_point(alt, ias, th)
                for _ in range(180):
                    _, m, _ = sim.step(0.5, alt, ias, th)
                X_rows.append([th, m["ambient_pressure_bar"], m["ambient_temp_c"], m["engine_rpm"], ias])
                y_cht.append(m["cht_avg_c"])
                y_cool.append(m["coolant_temp_c"])
                y_oil.append(m["oil_temperature_c"])
                y_egt.append(m["egt_avg_c"])
                y_oilp.append(m["oil_pressure_bar"])
                y_map.append(m["manifold_pressure_bar"])

    X = np.array(X_rows)
    models = {}
    stds = {}
    for name, y in [("cht", y_cht), ("cool", y_cool), ("oil", y_oil), ("egt", y_egt), ("oilp", y_oilp), ("map", y_map)]:
        pipe = make_pipeline(StandardScaler(), PolynomialFeatures(2), Ridge(alpha=15.0))
        pipe.fit(X, np.array(y))
        resid = np.array(y) - pipe.predict(X)
        models[name] = pipe
        stds[name] = max(float(np.std(resid) * 1.5), {"cht": 6.5, "cool": 3.0, "oil": 4.0, "egt": 35.0, "oilp": 0.25, "map": 0.18}[name])
    return {"models": models, "stds": stds}


# ---------------------------------------------------------------------------
# 4. 35-FLIGHT DYNAMIC BENCHMARK (REDLINE vs UNCALIBRATED vs CAL-ALG vs EKF)
# ---------------------------------------------------------------------------
def build_flight_profile(rng: np.random.Generator, duration: float = 240.0) -> List[Tuple[float, float, float, float]]:
    alt_cruise = float(rng.uniform(800.0, 3600.0))
    th_cruise = float(rng.uniform(62.0, 88.0))
    th_desc = float(rng.uniform(35.0, 50.0))
    ias_c = float(rng.uniform(40.0, 54.0))
    return [
        (0.0, 120.0, 36.0, 60.0),
        (20.0, 200.0, 38.0, 94.0),
        (60.0, alt_cruise, 43.0, 86.0),
        (90.0, alt_cruise, ias_c, th_cruise),
        (170.0, alt_cruise, ias_c, th_cruise),
        (210.0, max(250.0, alt_cruise * 0.45), 39.0, th_desc),
        (duration, 180.0, 36.0, th_desc),
    ]


def interpolate_profile(profile: List[Tuple[float, float, float, float]], t: float) -> Tuple[float, float, float]:
    times = [p[0] for p in profile]
    return (
        float(np.interp(t, times, [p[1] for p in profile])),
        float(np.interp(t, times, [p[2] for p in profile])),
        float(np.interp(t, times, [p[3] for p in profile])),
    )


def evaluate_dynamic_observers() -> Dict[str, Any]:
    rng = np.random.default_rng(2026)
    ref_engine = ReferenceEngineAE330()
    uncal_exp = ExpectedBehaviourModel()
    cal_alg = fit_calibrated_algebraic_mvem()
    dt = 0.5
    duration = 240.0

    fault_specs = [
        ("COOLANT_LEAK", "PHYSICAL_ENGINE_FAULT", "coolant", "LINEAR_RAMP", 0.0),
        ("RADIATOR_FOULING", "PHYSICAL_ENGINE_FAULT", "radiator", "LINEAR_RAMP", 0.0),
        ("CYLINDER_3_MISFIRE", "PHYSICAL_ENGINE_FAULT", "cylinder_3", "STEP", 0.0),
        ("INJECTOR_3_COKING", "PHYSICAL_ENGINE_FAULT", "cylinder_3", "LINEAR_RAMP", 0.0),
        ("OIL_PRESSURE_LOSS", "PHYSICAL_ENGINE_FAULT", "lubrication", "STEP", 0.0),
    ]

    flights = []
    # 10 nominal dynamic flights across cold/standard/hot days (-10 to +22 K ISA)
    for i in range(10):
        flights.append((f"DYN_NOM_{i:02d}", "NOMINAL", None, float(rng.uniform(-10.0, 22.0)), build_flight_profile(rng, duration), i + 100))
    # 25 faulted flights (5 per fault class)
    for i in range(25):
        fid, ftype, comp, prog, _ = fault_specs[i % len(fault_specs)]
        onset = float(rng.uniform(80.0, 130.0))
        sev = float(rng.uniform(0.60, 1.0))
        fc = FaultConfig(
            fault_id=fid,
            fault_type=ftype,
            target_channel_or_component=comp,
            onset_time_sec=onset,
            progression_type=prog,
            ramp_duration_sec=20.0 if prog == "LINEAR_RAMP" else 1.0,
            target_severity=sev,
        )
        disa = float(rng.uniform(0.0, 22.0)) if fid == "RADIATOR_FOULING" else float(rng.uniform(-8.0, 20.0))
        flights.append((f"DYN_FLT_{i:02d}_{fid}", fid, fc, disa, build_flight_profile(rng, duration), i + 200))

    modes = ["FULL_AE330_SENSORS", "SPARSE_NO_MAP_NO_COOLANT"]
    summary_by_mode = {}
    sample_trace = None
    ekf_step_times, cal_step_times = [], []
    t0_bench = time.perf_counter()

    for mode in modes:
        nom_far = {m: [] for m in ("redline", "uncal_mvem", "cal_alg", "thermal_ekf")}
        y_all, y_th = [], []
        scores_all = {m: [] for m in ("redline", "uncal_mvem", "cal_alg", "thermal_ekf")}
        scores_th = {m: [] for m in ("redline", "cal_alg", "thermal_ekf")}
        # Track pre-onset false alarm contamination & clean post-onset detection latency for cooling faults
        cool_ttd = {m: [] for m in ("redline", "cal_alg", "thermal_ekf")}
        pre_onset_fa_flights = {m: 0 for m in ("redline", "cal_alg", "thermal_ekf")}

        for f_idx, (f_name, f_class, fc, disa, prof, seed) in enumerate(flights):
            fault_eng = FaultInjectionEngine([fc] if fc else [])
            sim = EngineDynamicSimulator(ref_engine, fault_eng, delta_t_isa_k=disa, random_seed=seed)
            a0, s0, th0 = interpolate_profile(prof, 0.0)
            sim.set_settled_operating_point(a0, s0, th0)

            ekf = ThermalEKFObserver(mismatch_seed=f_idx, dt=dt)
            ekf.initialized = False

            n_steps = int(duration / dt)
            fp_nom = {m: 0 for m in nom_far}
            nom_tot = 0
            consec = {m: 0 for m in ("redline", "cal_alg", "thermal_ekf")}
            pre_onset_triggered = {m: False for m in ("redline", "cal_alg", "thermal_ekf")}
            det_t = {m: None for m in ("redline", "cal_alg", "thermal_ekf")}
            trace_recs = []

            for k in range(n_steps):
                t = k * dt
                alt, ias, th = interpolate_profile(prof, t)
                _, meas, meta = sim.step(dt, alt, ias, th)
                is_anom = int(meta["is_anomaly"])

                rpm = float(meas["engine_rpm"])
                amb_t = float(meas["ambient_temp_c"])
                amb_p = float(meas["ambient_pressure_bar"])
                cht = float(meas["cht_avg_c"])
                egt = float(meas["egt_avg_c"])
                oil_t = float(meas["oil_temperature_c"])
                oil_p = float(meas["oil_pressure_bar"])
                fuel = float(meas["fuel_flow_lph"])
                cool = None if mode == "SPARSE_NO_MAP_NO_COOLANT" else float(meas["coolant_temp_c"])

                # 1) Static Certified EASA TCDS E.200 Redlines (max continuous thresholds)
                s_red = max(
                    (cht - 195.0) / 15.0,
                    ((cool - 100.0) / 4.0) if cool is not None else -10.0,
                    (1.05 - oil_p) / 0.25 if rpm > 1200 else -10.0,
                    (oil_t - 139.0) / 8.0,
                )
                al_red = int(s_red >= 1.0)

                # 2) Existing Uncalibrated Cross-Module Algebraic ExpectedBehaviourModel
                uexp = uncal_exp.calculate_expected_state(th, amb_p, amb_t, current_rpm=rpm)
                z_uncal_th = max(
                    abs(cht - uexp["expected_cylinder_head_temperature_c"]) / 6.0,
                    abs(cool - uexp["expected_coolant_temperature_c"]) / 3.0 if cool is not None else 0.0,
                    abs(oil_t - uexp["expected_oil_temperature_c"]) / 3.5,
                )
                al_uncal = int(z_uncal_th >= 3.0)

                # 3) Plant-Calibrated Algebraic MVEM Surrogate
                tc0 = time.perf_counter()
                X_in = np.array([[th, amb_p, amb_t, rpm, ias]])
                p_cht = float(cal_alg["models"]["cht"].predict(X_in)[0])
                p_cool = float(cal_alg["models"]["cool"].predict(X_in)[0])
                p_oil = float(cal_alg["models"]["oil"].predict(X_in)[0])
                p_egt = float(cal_alg["models"]["egt"].predict(X_in)[0])
                p_oilp = float(cal_alg["models"]["oilp"].predict(X_in)[0])
                z_cal_th = max(
                    abs(cht - p_cht) / cal_alg["stds"]["cht"],
                    abs(cool - p_cool) / cal_alg["stds"]["cool"] if cool is not None else 0.0,
                    abs(oil_t - p_oil) / cal_alg["stds"]["oil"],
                )
                z_egt_c = abs(egt - p_egt) / cal_alg["stds"]["egt"]
                z_oilp_c = abs(oil_p - p_oilp) / cal_alg["stds"]["oilp"]
                s_cal_full = max(z_cal_th, z_egt_c, z_oilp_c)
                cal_step_times.append((time.perf_counter() - tc0) * 1e6)
                al_cal = int(z_cal_th >= 3.0)

                # 4) Closed-Loop 3-Node EKF Thermal Observer + Hydraulic/Multi-Cyl Physics Residuals
                te0 = time.perf_counter()
                eo = ekf.step(dt, rpm, fuel, amb_t, amb_p, ias, egt, cht, cool, oil_t, th)
                ekf_th_z = eo["max_abs_thermal_z"]
                z_oilp_ekf = abs(oil_p - eo["pred_oilp_bar"]) / 0.12
                egts = [float(meas[f"egt_{j}_c"]) for j in range(1, 5)]
                chts = [float(meas[f"cht_{j}_c"]) for j in range(1, 5)]
                z_cyl_spr = max((max(egts) - min(egts)) / 18.0, (max(chts) - min(chts)) / 8.0)
                s_ekf_full = max(ekf_th_z, z_oilp_ekf, z_cyl_spr)
                ekf_step_times.append((time.perf_counter() - te0) * 1e6)
                al_ekf = int(ekf_th_z >= 3.0)
                al_ekf_full = int(s_ekf_full >= 3.0)

                # Skip first 10s (settling buffer)
                if t >= 10.0:
                    if f_class == "NOMINAL":
                        nom_tot += 1
                        fp_nom["redline"] += al_red
                        fp_nom["uncal_mvem"] += al_uncal
                        fp_nom["cal_alg"] += al_cal
                        fp_nom["thermal_ekf"] += al_ekf
                    else:
                        if is_anom == 0:
                            consec["redline"] = consec["redline"] + 1 if al_red else 0
                            consec["cal_alg"] = consec["cal_alg"] + 1 if (s_cal_full >= 3.0) else 0
                            consec["thermal_ekf"] = consec["thermal_ekf"] + 1 if al_ekf_full else 0
                            for m_k in consec:
                                if consec[m_k] >= 3:
                                    pre_onset_triggered[m_k] = True
                        else:
                            consec["redline"] = consec["redline"] + 1 if al_red else 0
                            consec["cal_alg"] = consec["cal_alg"] + 1 if (s_cal_full >= 3.0) else 0
                            consec["thermal_ekf"] = consec["thermal_ekf"] + 1 if al_ekf_full else 0
                            for m_k in consec:
                                if det_t[m_k] is None and consec[m_k] >= 3 and not pre_onset_triggered[m_k]:
                                    det_t[m_k] = t - fc.onset_time_sec

                    y_all.append(is_anom)
                    scores_all["redline"].append(s_red)
                    scores_all["uncal_mvem"].append(z_uncal_th)
                    scores_all["cal_alg"].append(s_cal_full)
                    scores_all["thermal_ekf"].append(s_ekf_full)

                    if f_class in ("NOMINAL", "COOLANT_LEAK", "RADIATOR_FOULING"):
                        y_th.append(is_anom)
                        scores_th["redline"].append(s_red)
                        scores_th["cal_alg"].append(z_cal_th)
                        scores_th["thermal_ekf"].append(ekf_th_z)

                if f_name == "DYN_NOM_00" and mode == "FULL_AE330_SENSORS":
                    trace_recs.append({
                        "t": t, "th": th,
                        "cht_meas": round(cht, 2), "cool_meas": round(cool, 2), "oil_meas": round(oil_t, 2),
                        "cht_cal_alg": round(p_cht, 2), "cool_cal_alg": round(p_cool, 2),
                        "cht_ekf": round(eo["pred_cht_c"], 2), "cool_ekf": round(eo["pred_cool_c"], 2),
                        "z_cal_alg": round(z_cal_th, 3), "z_ekf": round(ekf_th_z, 3),
                    })

            if trace_recs and sample_trace is None:
                sample_trace = trace_recs

            if f_class == "NOMINAL":
                for m_k in nom_far:
                    nom_far[m_k].append(100.0 * fp_nom[m_k] / max(1, nom_tot))
            else:
                for m_k in pre_onset_fa_flights:
                    if pre_onset_triggered[m_k]:
                        pre_onset_fa_flights[m_k] += 1
                if f_class in ("COOLANT_LEAK", "RADIATOR_FOULING"):
                    for m_k in cool_ttd:
                        if det_t[m_k] is not None:
                            cool_ttd[m_k].append(det_t[m_k])

        yt = np.array(y_all)
        yt_th = np.array(y_th)
        summary_by_mode[mode] = {
            "nominal_flights": 10,
            "faulted_flights": 25,
            "nominal_thermal_far_pct": {
                m_k: {"mean": round(float(np.mean(v)), 2), "std": round(float(np.std(v)), 2)}
                for m_k, v in nom_far.items()
            },
            "faulted_pre_onset_false_alarm_flights": pre_onset_fa_flights,
            "all_faults_roc_auc": {
                m_k: round(float(roc_auc_score(yt, v)), 4) for m_k, v in scores_all.items()
            },
            "all_faults_pr_auc": {
                m_k: round(float(average_precision_score(yt, v)), 4) for m_k, v in scores_all.items()
            },
            "thermal_cooling_fault_roc_auc": {
                m_k: round(float(roc_auc_score(yt_th, v)), 4) for m_k, v in scores_th.items()
            },
            "thermal_cooling_fault_pr_auc": {
                m_k: round(float(average_precision_score(yt_th, v)), 4) for m_k, v in scores_th.items()
            },
            "clean_cooling_fault_ttd_sec": {
                m_k: {
                    "clean_detected": len(v),
                    "total": 10,
                    "mean": round(float(np.mean(v)), 2) if v else None,
                    "median": round(float(np.median(v)), 2) if v else None,
                }
                for m_k, v in cool_ttd.items()
            },
        }

    return {
        "observer_comparison": summary_by_mode,
        "timing_us": {
            "calibrated_alg_mvem_mean_us": round(float(np.mean(cal_step_times)), 2),
            "thermal_ekf_mean_us": round(float(np.mean(ekf_step_times)), 2),
            "ekf_throughput_hz": round(1e6 / float(np.mean(ekf_step_times)), 1),
        },
        "sample_nominal_trace": sample_trace,
        "elapsed_sec": round(time.perf_counter() - t0_bench, 2),
    }


def main():
    print("Running Exp 1a: True First-Law ODE Conservation Audit...")
    first_law = run_true_first_law_audit()
    print(json.dumps(first_law, indent=2))

    print("\nRunning Exp 1b: 35-Flight Dynamic Observer Comparison...")
    obs = evaluate_dynamic_observers()
    print(json.dumps({k: v for k, v in obs.items() if k != "sample_nominal_trace"}, indent=2))

    out = {"first_law_audit": first_law, **obs}
    (OUT_DIR / "exp1_observer_and_physics.json").write_text(json.dumps(out, indent=2))
    print(f"\nSaved {OUT_DIR / 'exp1_observer_and_physics.json'}")


if __name__ == "__main__":
    main()
