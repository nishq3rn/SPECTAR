"""
Project SPECTAR - Master Synthetic Data Generation Pipeline
Phase 4: Physics-Based Engine Simulation Foundation

Executes the official 9 simulation scenarios for the Austro AE330 aero-diesel engine,
validates thermodynamic and mathematical consistency, exports model-ready Parquet and CSV
datasets under data/synthetic/, and updates the Phase 4 manifest registries under data/manifests/.
"""

import sys
import logging
from typing import Dict, Any

from digital_twin.simulation.reference_engine import ReferenceEngineAE330
from digital_twin.simulation.scenario_generator import ScenarioGenerator
from digital_twin.simulation.simulation_runner import SimulationRunner
from digital_twin.simulation.synthetic_data_exporter import SyntheticDataExporter
from digital_twin.simulation.simulation_validator import SimulationValidator

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("spectar.simulation.pipeline")


def run_synthetic_generation_pipeline(base_dir: str = ".") -> Dict[str, Any]:
    """Runs the full simulation suite across all 9 standard scenarios."""
    logger.info("Initializing SPECTAR Physics-Based Simulation Pipeline (Austro AE330 Baseline)...")

    engine = ReferenceEngineAE330()
    runner = SimulationRunner(engine=engine, model_version="1.0.0")
    exporter = SyntheticDataExporter(base_dir=base_dir)
    validator = SimulationValidator()

    scenarios = ScenarioGenerator.get_standard_scenarios()
    logger.info(f"Loaded {len(scenarios)} benchmark scenarios for execution.")

    validation_results = {}
    total_records = 0

    for scenario in scenarios:
        # Run simulation
        df = runner.run_scenario(scenario, random_seed=42)
        total_records += len(df)

        # Validate outputs
        val_res = validator.validate_scenario_dataframe(df, scenario.scenario_id)
        validation_results[scenario.scenario_id] = val_res

        logger.info(
            f"Validation for {scenario.scenario_id}: Status={val_res['status']}, "
            f"PowerErr={val_res['power_error_max_w']:.4f}W, "
            f"MaxCHT={val_res['max_cht_c']}C, MinOilP={val_res['min_oil_pressure_bar']}bar"
        )

        if val_res["status"] != "PASSED":
            logger.error(f"Scenario {scenario.scenario_id} failed physical validation!")
            for chk, ok in val_res["checks"].items():
                if not ok:
                    logger.error(f"  Check failed: {chk}")

        # Export scenario files
        exporter.export_scenario_data(scenario, df, random_seed=42)

    # Export all Phase 4 manifests
    exporter.export_all_manifests()

    logger.info(f"Simulation pipeline complete. Generated {total_records} records across {len(scenarios)} scenarios.")
    return {
        "scenarios_executed": len(scenarios),
        "total_records_generated": total_records,
        "validation_results": validation_results,
    }


if __name__ == "__main__":
    results = run_synthetic_generation_pipeline()
    print("Execution complete. Validation Summary:")
    for sc_id, v in results["validation_results"].items():
        print(f"  {sc_id}: {v['status']} (Records: {v['total_records']}, MaxCHT: {v['max_cht_c']} C, MinOilP: {v['min_oil_pressure_bar']} bar)")
