"""
Project SPECTAR - Simulation Scenario Definition Generator
Phase 4: Physics-Based Engine Simulation Foundation

Defines structured operating profiles across flight altitudes, ambient temperatures,
throttle demand profiles, and controlled fault injections.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from digital_twin.simulation.fault_models import FaultConfig


@dataclass
class SimulationScenario:
    """Complete specification of a simulation scenario."""
    scenario_id: str
    scenario_name: str
    description: str
    duration_sec: float
    time_step_sec: float = 0.10  # 10 Hz physics simulation rate
    initial_altitude_m: float = 1000.0
    initial_airspeed_mps: float = 45.0
    initial_throttle_pct: float = 75.0
    delta_t_isa_k: float = 0.0
    faults: List[FaultConfig] = field(default_factory=list)
    # Profile trajectories: functions or piecewise linear keypoints
    # [(time_sec, altitude_m, airspeed_mps, throttle_pct), ...]
    flight_profile: List[tuple] = field(default_factory=list)


class ScenarioGenerator:
    """Generates the official Phase 4 suite of nominal and fault simulation scenarios."""

    @staticmethod
    def get_standard_scenarios() -> List[SimulationScenario]:
        """Returns the curated suite of 9 benchmark scenarios."""
        scenarios = []

        # 1. NOMINAL FULL FLIGHT MISSION (Ground roll, climb, 10,000 ft cruise, descent)
        scenarios.append(
            SimulationScenario(
                scenario_id="SCENARIO_01_NOMINAL_FLIGHT",
                scenario_name="Nominal MALE UAV Flight Profile",
                description="Nominal multi-phase mission: ground roll, takeoff climb to 3,000 m (9,842 ft), cruise, and descent.",
                duration_sec=300.0,
                time_step_sec=0.10,
                initial_altitude_m=0.0,
                initial_airspeed_mps=15.0,
                initial_throttle_pct=100.0,
                flight_profile=[
                    (0.0, 0.0, 15.0, 100.0),      # Takeoff roll
                    (30.0, 300.0, 40.0, 100.0),    # Initial climb
                    (120.0, 3000.0, 48.0, 100.0),  # Top of climb (10,000 ft)
                    (130.0, 3000.0, 52.0, 75.0),   # Level off into cruise
                    (240.0, 3000.0, 52.0, 75.0),   # Cruise segment
                    (270.0, 1500.0, 45.0, 40.0),   # Descent
                    (300.0, 500.0, 38.0, 35.0),    # Approach
                ],
            )
        )

        # 2. HIGH ALTITUDE MALE LOITER (22,400 ft / 6,827 m)
        scenarios.append(
            SimulationScenario(
                scenario_id="SCENARIO_02_HIGH_ALTITUDE_LOITER",
                scenario_name="High Altitude MALE UAV Loiter",
                description="Long-duration high-altitude endurance loiter at 22,400 ft (6,828 m) in thin air, testing turbocharger capability.",
                duration_sec=200.0,
                time_step_sec=0.10,
                initial_altitude_m=6828.0,
                initial_airspeed_mps=42.0,
                initial_throttle_pct=72.0,
                flight_profile=[
                    (0.0, 6828.0, 42.0, 72.0),
                    (200.0, 6828.0, 42.0, 72.0),
                ],
            )
        )

        # 3. HOT DAY ISA+30 CLIMB (Extreme cooling stress case)
        scenarios.append(
            SimulationScenario(
                scenario_id="SCENARIO_03_HOT_DAY_ISA30_CLIMB",
                scenario_name="Hot Day (ISA+30) Sea-Level Climb",
                description="Full-power climb at sea level in +45 °C ambient environment, testing maximum engine and coolant thermal limits.",
                duration_sec=180.0,
                time_step_sec=0.10,
                initial_altitude_m=0.0,
                initial_airspeed_mps=38.0,
                initial_throttle_pct=100.0,
                delta_t_isa_k=30.0,  # ISA + 30 K (45 °C at sea level)
                flight_profile=[
                    (0.0, 0.0, 38.0, 100.0),
                    (180.0, 2000.0, 45.0, 100.0),
                ],
            )
        )

        # 4. INJECTOR 3 COKING PROGRESSION
        scenarios.append(
            SimulationScenario(
                scenario_id="SCENARIO_04_INJECTOR_COKING",
                scenario_name="Cylinder 3 Injector Nozzle Coking",
                description="Progressive 35% reduction in fuel mass delivery to cylinder 3 beginning at t=60s during steady cruise.",
                duration_sec=180.0,
                time_step_sec=0.10,
                initial_altitude_m=2500.0,
                initial_airspeed_mps=48.0,
                initial_throttle_pct=75.0,
                faults=[
                    FaultConfig(
                        fault_id="INJECTOR_3_COKING",
                        fault_type="PHYSICAL_ENGINE_FAULT",
                        target_channel_or_component="cylinder_3",
                        onset_time_sec=60.0,
                        progression_type="LINEAR_RAMP",
                        ramp_duration_sec=30.0,
                        target_severity=1.0,
                    )
                ],
                flight_profile=[
                    (0.0, 2500.0, 48.0, 75.0),
                    (180.0, 2500.0, 48.0, 75.0),
                ],
            )
        )

        # 5. CYLINDER 3 MISFIRE
        scenarios.append(
            SimulationScenario(
                scenario_id="SCENARIO_05_CYLINDER_MISFIRE",
                scenario_name="Cylinder 3 Intermittent/Severe Misfire",
                description="Sudden 90% loss of combustion efficiency in cylinder 3 at t=60s, causing localized EGT drop and vibration spike.",
                duration_sec=160.0,
                time_step_sec=0.10,
                initial_altitude_m=2000.0,
                initial_airspeed_mps=45.0,
                initial_throttle_pct=70.0,
                faults=[
                    FaultConfig(
                        fault_id="CYLINDER_3_MISFIRE",
                        fault_type="PHYSICAL_ENGINE_FAULT",
                        target_channel_or_component="cylinder_3",
                        onset_time_sec=60.0,
                        progression_type="STEP",
                        target_severity=1.0,
                    )
                ],
                flight_profile=[
                    (0.0, 2000.0, 45.0, 70.0),
                    (160.0, 2000.0, 45.0, 70.0),
                ],
            )
        )

        # 6. RADIATOR FOULING & COOLANT LOSS
        scenarios.append(
            SimulationScenario(
                scenario_id="SCENARIO_06_RADIATOR_FOULING",
                scenario_name="Cooling Radiator Aerodynamic Blockage",
                description="60% aerodynamic blockage of radiator cowl at t=50s leading to coolant temperature runaway towards redline.",
                duration_sec=180.0,
                time_step_sec=0.10,
                initial_altitude_m=1500.0,
                initial_airspeed_mps=45.0,
                initial_throttle_pct=85.0,
                faults=[
                    FaultConfig(
                        fault_id="RADIATOR_FOULING",
                        fault_type="PHYSICAL_ENGINE_FAULT",
                        target_channel_or_component="radiator",
                        onset_time_sec=50.0,
                        progression_type="LINEAR_RAMP",
                        ramp_duration_sec=40.0,
                        target_severity=1.0,
                    )
                ],
                flight_profile=[
                    (0.0, 1500.0, 45.0, 85.0),
                    (180.0, 1500.0, 45.0, 85.0),
                ],
            )
        )

        # 7. OIL PRESSURE RELIEF VALVE FAILURE
        scenarios.append(
            SimulationScenario(
                scenario_id="SCENARIO_07_OIL_PRESSURE_LOSS",
                scenario_name="Lubrication Relief Valve Failure / Leak",
                description="Oil pressure relief valve sticks open at t=50s causing rapid pressure collapse from 5.5 bar to 1.2 bar.",
                duration_sec=160.0,
                time_step_sec=0.10,
                initial_altitude_m=2000.0,
                initial_airspeed_mps=46.0,
                initial_throttle_pct=75.0,
                faults=[
                    FaultConfig(
                        fault_id="OIL_PRESSURE_LOSS",
                        fault_type="PHYSICAL_ENGINE_FAULT",
                        target_channel_or_component="lubrication",
                        onset_time_sec=50.0,
                        progression_type="STEP",
                        target_severity=1.0,
                    )
                ],
                flight_profile=[
                    (0.0, 2000.0, 46.0, 75.0),
                    (160.0, 2000.0, 46.0, 75.0),
                ],
            )
        )

        # 8. INTAKE AIR FILTER RESTRICTION
        scenarios.append(
            SimulationScenario(
                scenario_id="SCENARIO_08_INTAKE_RESTRICTION",
                scenario_name="Intake Air Cleaner Severe Restriction",
                description="Air cleaner restriction of 0.18 bar delta-P at t=60s, forcing turbocharger to work against vacuum.",
                duration_sec=180.0,
                time_step_sec=0.10,
                initial_altitude_m=3000.0,
                initial_airspeed_mps=48.0,
                initial_throttle_pct=80.0,
                faults=[
                    FaultConfig(
                        fault_id="INTAKE_RESTRICTION",
                        fault_type="PHYSICAL_ENGINE_FAULT",
                        target_channel_or_component="intake_filter",
                        onset_time_sec=60.0,
                        progression_type="LINEAR_RAMP",
                        ramp_duration_sec=30.0,
                        target_severity=1.0,
                    )
                ],
                flight_profile=[
                    (0.0, 3000.0, 48.0, 80.0),
                    (180.0, 3000.0, 48.0, 80.0),
                ],
            )
        )

        # 9. SENSOR-ONLY TRANSDUCER DRIFT (Healthy Engine, Faulty Sensor)
        scenarios.append(
            SimulationScenario(
                scenario_id="SCENARIO_09_EGT_SENSOR_DRIFT",
                scenario_name="EGT 3 Thermocouple Positive Sensor Drift",
                description="Transducer failure: EGT 3 drifts upwards at +0.6 °C/s starting at t=50s while the physical engine remains nominal.",
                duration_sec=180.0,
                time_step_sec=0.10,
                initial_altitude_m=2500.0,
                initial_airspeed_mps=48.0,
                initial_throttle_pct=75.0,
                faults=[
                    FaultConfig(
                        fault_id="EGT_3_SENSOR_DRIFT",
                        fault_type="SENSOR_MEASUREMENT_FAULT",
                        target_channel_or_component="egt_3_c",
                        onset_time_sec=50.0,
                        progression_type="LINEAR_RAMP",
                        drift_rate_per_sec=0.60,
                        target_severity=1.0,
                    )
                ],
                flight_profile=[
                    (0.0, 2500.0, 48.0, 75.0),
                    (180.0, 2500.0, 48.0, 75.0),
                ],
            )
        )

        return scenarios
