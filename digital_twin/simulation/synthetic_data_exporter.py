"""
Project SPECTAR - Synthetic Data Exporter & Artifact Registry
Phase 4: Physics-Based Engine Simulation Foundation

Exports validated simulation time series into versioned storage under data/synthetic/<scenario_id>/
and compiles the official Phase 4 machine-readable manifests under data/manifests/.
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
import pandas as pd

from digital_twin.simulation.scenario_generator import SimulationScenario

logger = logging.getLogger("spectar.simulation.exporter")


class SyntheticDataExporter:
    """Exports simulated time-series artifacts and compiles Phase 4 manifest registries."""

    def __init__(self, base_dir: str = "."):
        self.base_dir = base_dir
        self.synthetic_dir = os.path.join(base_dir, "data", "synthetic")
        self.manifest_dir = os.path.join(base_dir, "data", "manifests")

        os.makedirs(self.synthetic_dir, exist_ok=True)
        os.makedirs(self.manifest_dir, exist_ok=True)

        self.synthetic_dataset_records = []
        self.simulation_execution_records = []
        self.simulation_scenario_records = []
        self.fault_scenario_records = []

    def export_scenario_data(
        self,
        scenario: SimulationScenario,
        df: pd.DataFrame,
        random_seed: int = 42,
    ) -> Dict[str, str]:
        """
        Exports DataFrame to data/synthetic/<scenario_id>/ in both Parquet and CSV formats.
        """
        scenario_dir = os.path.join(self.synthetic_dir, scenario.scenario_id)
        os.makedirs(scenario_dir, exist_ok=True)

        parquet_path = os.path.join(scenario_dir, f"{scenario.scenario_id.lower()}.parquet")
        csv_path = os.path.join(scenario_dir, f"{scenario.scenario_id.lower()}.csv")
        json_path = os.path.join(scenario_dir, f"{scenario.scenario_id.lower()}_metadata.json")

        # Save files
        df.to_parquet(parquet_path, index=False)
        df.to_csv(csv_path, index=False)

        # Save metadata
        meta = {
            "scenario_id": scenario.scenario_id,
            "scenario_name": scenario.scenario_name,
            "description": scenario.description,
            "duration_sec": scenario.duration_sec,
            "time_step_sec": scenario.time_step_sec,
            "record_count": len(df),
            "column_count": len(df.columns),
            "delta_t_isa_k": scenario.delta_t_isa_k,
            "random_seed": random_seed,
            "has_fault": len(scenario.faults) > 0,
            "faults": [
                {
                    "fault_id": f.fault_id,
                    "fault_type": f.fault_type,
                    "target_component": f.target_channel_or_component,
                    "onset_time_sec": f.onset_time_sec,
                    "progression_type": f.progression_type,
                    "target_severity": f.target_severity,
                }
                for f in scenario.faults
            ],
        }
        with open(json_path, "w") as f_meta:
            json.dump(meta, f_meta, indent=2)

        parquet_size_mb = os.path.getsize(parquet_path) / (1024 * 1024)
        csv_size_mb = os.path.getsize(csv_path) / (1024 * 1024)

        logger.info(f"Exported {scenario.scenario_id}: Parquet={parquet_size_mb:.2f} MB, CSV={csv_size_mb:.2f} MB")

        # 1. Record in synthetic dataset registry
        self.synthetic_dataset_records.append({
            "scenario_id": scenario.scenario_id,
            "scenario_name": scenario.scenario_name,
            "file_path_parquet": parquet_path,
            "file_path_csv": csv_path,
            "record_count": len(df),
            "column_count": len(df.columns),
            "duration_sec": scenario.duration_sec,
            "sampling_rate_hz": round(1.0 / scenario.time_step_sec, 1),
            "file_size_parquet_mb": round(parquet_size_mb, 3),
            "file_size_csv_mb": round(csv_size_mb, 3),
            "is_anomaly": int(any(df["is_anomaly"] == 1)),
            "fault_count": len(scenario.faults),
        })

        # 2. Record in simulation execution registry
        self.simulation_execution_records.append({
            "simulation_id": f"SIM_{scenario.scenario_id}_{random_seed}",
            "scenario_id": scenario.scenario_id,
            "random_seed": random_seed,
            "status": "COMPLETED",
            "time_steps_evaluated": len(df),
            "simulated_duration_sec": scenario.duration_sec,
            "max_power_kw": round(float(df["brake_power_kw"].max()), 2),
            "max_cht_c": round(float(df["cht_avg_c"].max()), 2),
            "min_oil_pressure_bar": round(float(df["oil_pressure_bar"].min()), 3),
        })

        # 3. Record in simulation scenario registry
        self.simulation_scenario_records.append({
            "scenario_id": scenario.scenario_id,
            "scenario_name": scenario.scenario_name,
            "description": scenario.description,
            "duration_sec": scenario.duration_sec,
            "initial_altitude_m": scenario.initial_altitude_m,
            "initial_airspeed_mps": scenario.initial_airspeed_mps,
            "initial_throttle_pct": scenario.initial_throttle_pct,
            "delta_t_isa_k": scenario.delta_t_isa_k,
            "has_fault": len(scenario.faults) > 0,
        })

        # 4. Record in fault scenario registry
        for f in scenario.faults:
            self.fault_scenario_records.append({
                "scenario_id": scenario.scenario_id,
                "fault_id": f.fault_id,
                "fault_type": f.fault_type,
                "target_component": f.target_channel_or_component,
                "onset_time_sec": f.onset_time_sec,
                "progression_type": f.progression_type,
                "target_severity": f.target_severity,
                "bias_magnitude": f.bias_magnitude,
                "drift_rate_per_sec": f.drift_rate_per_sec,
            })

        return {"parquet": parquet_path, "csv": csv_path}

    def export_all_manifests(self):
        """Compiles and exports all Phase 4 synthetic manifests to data/manifests/."""
        logger.info("Exporting Phase 4 synthetic manifest registries to data/manifests/")

        # 1. synthetic_dataset_registry.csv
        pd.DataFrame(self.synthetic_dataset_records).to_csv(
            os.path.join(self.manifest_dir, "synthetic_dataset_registry.csv"), index=False
        )

        # 2. simulation_execution_registry.csv
        pd.DataFrame(self.simulation_execution_records).to_csv(
            os.path.join(self.manifest_dir, "simulation_execution_registry.csv"), index=False
        )

        # 3. simulation_scenario_registry.csv
        pd.DataFrame(self.simulation_scenario_records).to_csv(
            os.path.join(self.manifest_dir, "simulation_scenario_registry.csv"), index=False
        )

        # 4. fault_scenario_registry.csv
        pd.DataFrame(self.fault_scenario_records).to_csv(
            os.path.join(self.manifest_dir, "fault_scenario_registry.csv"), index=False
        )

        logger.info("Successfully exported Phase 4 synthetic manifest registries.")
