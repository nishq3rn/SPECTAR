"""
Project SPECTAR - Simulation Runner Orchestrator
Phase 4: Physics-Based Engine Simulation Foundation

Executes reproducible simulation scenarios, interpolates flight trajectory keypoints,
steps the dynamic engine plant, records ground truth and telemetry measurements,
and bundles full provenance metadata.
"""

from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd
import logging

from digital_twin.simulation.reference_engine import ReferenceEngineAE330
from digital_twin.simulation.fault_models import FaultInjectionEngine
from digital_twin.simulation.engine_dynamics import EngineDynamicSimulator
from digital_twin.simulation.scenario_generator import SimulationScenario, ScenarioGenerator

logger = logging.getLogger("spectar.simulation.runner")


class SimulationRunner:
    """Orchestrates scenario execution and time-series telemetry generation."""

    def __init__(self, engine: Optional[ReferenceEngineAE330] = None, model_version: str = "1.0.0"):
        self.engine = engine or ReferenceEngineAE330()
        self.model_version = model_version

    def interpolate_profile(self, profile: List[tuple], t: float) -> Tuple[float, float, float]:
        """Linearly interpolates (altitude_m, airspeed_mps, throttle_pct) at time t."""
        if not profile:
            return 1000.0, 45.0, 75.0

        times = [p[0] for p in profile]
        alts = [p[1] for p in profile]
        speeds = [p[2] for p in profile]
        throttles = [p[3] for p in profile]

        alt = float(np.interp(t, times, alts))
        speed = float(np.interp(t, times, speeds))
        th = float(np.interp(t, times, throttles))
        return alt, speed, th

    def run_scenario(self, scenario: SimulationScenario, random_seed: int = 42) -> pd.DataFrame:
        """
        Executes a single simulation scenario from t=0 to t=duration_sec.
        Returns a detailed pandas DataFrame with ground truth, measurements, and provenance tags.
        """
        logger.info(f"Running scenario: {scenario.scenario_id} ({scenario.scenario_name})")

        fault_engine = FaultInjectionEngine(scenario.faults)
        simulator = EngineDynamicSimulator(
            engine=self.engine,
            fault_engine=fault_engine,
            delta_t_isa_k=scenario.delta_t_isa_k,
            random_seed=random_seed,
        )

        # Set initial settled point
        init_alt, init_speed, init_th = self.interpolate_profile(scenario.flight_profile, 0.0)
        simulator.set_settled_operating_point(
            altitude_m=init_alt,
            airspeed_mps=init_speed,
            throttle_pct=init_th,
        )

        n_steps = int(np.round(scenario.duration_sec / scenario.time_step_sec))
        records = []

        dt = scenario.time_step_sec
        current_time = 0.0

        for step_idx in range(n_steps):
            alt_m, speed_mps, th_pct = self.interpolate_profile(scenario.flight_profile, current_time)

            gt, meas, meta = simulator.step(
                dt_sec=dt,
                altitude_m=alt_m,
                airspeed_mps=speed_mps,
                throttle_pct=th_pct,
            )

            # Build row dictionary with explicit separation between GT and Measured
            row = {
                # 1. Provenance Metadata
                "is_synthetic": 1,
                "provenance_category": "SYNTHETIC_FAULT_SCENARIOS" if meta["is_anomaly"] else "SYNTHETIC_PISTON_ENGINE_MEASUREMENTS",
                "simulation_id": f"SIM_{scenario.scenario_id}_{random_seed}",
                "scenario_id": scenario.scenario_id,
                "engine_model": self.engine.name,
                "model_version": self.model_version,
                "random_seed": random_seed,
                "time_sec": round(current_time, 2),
                "timestep_dt_sec": dt,
                "is_anomaly": meta["is_anomaly"],
                "fault_label": scenario.faults[0].fault_id if scenario.faults else "NOMINAL",
            }

            # 2. Measured Telemetry (Primary observed channels)
            for k, v in meas.items():
                row[k] = v

            # 3. Ground Truth States (with _gt suffix)
            for k, v in gt.items():
                row[f"{k}_gt"] = v

            records.append(row)
            current_time += dt

        df_out = pd.DataFrame(records)
        logger.info(f"Scenario {scenario.scenario_id} complete. Generated {len(df_out)} rows, {len(df_out.columns)} columns.")
        return df_out
