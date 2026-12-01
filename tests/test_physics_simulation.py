"""
PROJECT SPECTAR - Phase 4 Automated Test Suite
Physics-Based Engine Simulation, Reference Engine AE330,
Submodel Mechanics, Fault Injections, Sensor Observations, and Manifest Integrity.
"""

import math
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from digital_twin.simulation.reference_engine import ReferenceEngineAE330
from digital_twin.simulation.atmosphere_model import ISAAtmosphereModel
from digital_twin.simulation.intake_model import IntakeModel
from digital_twin.simulation.combustion_model import CombustionModel
from digital_twin.simulation.friction_model import FrictionModel
from digital_twin.simulation.thermal_model import ThermalModel
from digital_twin.simulation.lubrication_model import LubricationModel
from digital_twin.simulation.propeller_model import PropellerModel
from digital_twin.simulation.fault_models import FaultInjectionEngine, FaultConfig
from digital_twin.simulation.sensor_models import SensorMeasurementModel
from digital_twin.simulation.scenario_generator import ScenarioGenerator, SimulationScenario
from digital_twin.simulation.simulation_runner import SimulationRunner
from digital_twin.simulation.simulation_validator import SimulationValidator


@pytest.fixture
def engine_spec():
    return ReferenceEngineAE330()


@pytest.fixture
def atmo_model():
    return ISAAtmosphereModel()


# ==============================================================================
# 1. Reference Engine Specification Tests
# ==============================================================================

def test_reference_engine_ae330_spec(engine_spec):
    """Verify certified EASA TCDS E.200 Issue 12 geometric and operating constants."""
    assert engine_spec.name == "Austro Engine E4P / AE330"
    assert engine_spec.displacement_m3 == pytest.approx(1991e-6, abs=1e-5)
    assert engine_spec.num_cylinders == 4
    assert engine_spec.bore_m == pytest.approx(0.083, abs=1e-4)
    assert engine_spec.stroke_m == pytest.approx(0.092, abs=1e-4)
    assert engine_spec.compression_ratio == 18.0
    assert engine_spec.takeoff_power_w == 132000.0
    assert engine_spec.takeoff_rpm == 3880.0
    assert engine_spec.idle_rpm == 890.0
    assert engine_spec.gearbox_ratio == 1.69
    # Displacement geometry consistency
    calc_disp = engine_spec.num_cylinders * (math.pi / 4.0) * (engine_spec.bore_m ** 2) * engine_spec.stroke_m
    assert engine_spec.displacement_m3 == pytest.approx(calc_disp, rel=1e-3)


# ==============================================================================
# 2. Atmospheric Submodel Tests (ISA 1976)
# ==============================================================================

def test_isa_atmosphere_sea_level(atmo_model):
    """Verify standard sea level properties according to ISA 1976."""
    sl = atmo_model.evaluate(altitude_m=0.0, delta_t_isa_k=0.0)
    assert sl["ambient_temp_k"] == pytest.approx(288.15, abs=0.01)
    assert sl["ambient_pressure_pa"] == pytest.approx(101325.0, abs=1.0)
    assert sl["air_density_kg_m3"] == pytest.approx(1.225, abs=0.005)
    assert float(sl["speed_of_sound_mps"]) == pytest.approx(340.29, abs=0.1)


def test_isa_atmosphere_altitude_lapse(atmo_model):
    """Verify tropospheric lapse rate (-6.5 K/km) and barometric lapse."""
    alt_3000 = atmo_model.evaluate(altitude_m=3000.0, delta_t_isa_k=0.0)
    expected_temp = 288.15 - 0.0065 * 3000.0  # 268.65 K
    assert alt_3000["ambient_temp_k"] == pytest.approx(expected_temp, abs=0.01)
    assert alt_3000["ambient_pressure_pa"] < 101325.0
    assert alt_3000["air_density_kg_m3"] < 1.225


def test_isa_atmosphere_hot_day_offset(atmo_model):
    """Verify ISA + 30 K temperature offset impacts density."""
    std = atmo_model.evaluate(altitude_m=1000.0, delta_t_isa_k=0.0)
    hot = atmo_model.evaluate(altitude_m=1000.0, delta_t_isa_k=30.0)
    assert hot["ambient_temp_k"] == pytest.approx(std["ambient_temp_k"] + 30.0, abs=0.01)
    assert hot["air_density_kg_m3"] < std["air_density_kg_m3"]


# ==============================================================================
# 3. Intake and Speed-Density Submodel Tests
# ==============================================================================

def test_intake_model_volumetric_efficiency(engine_spec, atmo_model):
    intake = IntakeModel(engine_spec)
    # Volumetric efficiency bounds
    eta_vol = intake.compute_volumetric_efficiency(p_im_pa=180000.0, crank_rpm=2400.0)
    assert 0.50 <= eta_vol <= 1.00

    # Induction state at moderate throttle
    amb_state = atmo_model.evaluate(altitude_m=1000.0)
    state = intake.evaluate_induction(
        ambient_state=amb_state,
        crank_rpm=2400.0,
        throttle_pct=75.0,
    )
    assert state["manifold_pressure_bar"] > 1.0  # Turbo boost present
    assert state["manifold_temp_k"] < state["t_comp_out_k"]  # CAC cools charge
    assert state["mass_air_flow_kg_s"] > 0.02
    assert state["volumetric_efficiency"] > 0.60


def test_intake_restriction_fault(engine_spec, atmo_model):
    intake = IntakeModel(engine_spec)
    amb_state = atmo_model.evaluate(altitude_m=1000.0)
    nominal = intake.evaluate_induction(
        ambient_state=amb_state, crank_rpm=3000.0, throttle_pct=80.0, intake_restriction_bar=0.0
    )
    restricted = intake.evaluate_induction(
        ambient_state=amb_state, crank_rpm=3000.0, throttle_pct=80.0, intake_restriction_bar=0.20
    )
    assert restricted["manifold_pressure_bar"] < nominal["manifold_pressure_bar"]
    assert restricted["mass_air_flow_kg_s"] < nominal["mass_air_flow_kg_s"]


# ==============================================================================
# 4. Combustion and Fuel Flow Submodel Tests
# ==============================================================================

def test_combustion_model_fuel_flow_and_lambda(engine_spec):
    combustion = CombustionModel(engine_spec)
    res = combustion.evaluate_combustion(
        m_dot_air_kg_s=0.165,
        crank_rpm=3880.0,
        throttle_pct=100.0,
    )
    # Full load fuel consumption should be ~38-40 L/h
    assert res["fuel_flow_lph"] == pytest.approx(39.2, abs=3.5)
    # Diesel combustion is lean: lambda > 1.15
    assert res["lambda_ratio"] > 1.15
    # Indicated efficiency should be ~0.38 - 0.46
    assert 0.38 <= res["indicated_thermal_efficiency"] <= 0.46
    assert res["indicated_torque_nm"] > 300.0


def test_combustion_cylinder_misfire_balance(engine_spec):
    combustion = CombustionModel(engine_spec)
    nominal = combustion.evaluate_combustion(
        m_dot_air_kg_s=0.095, crank_rpm=2400.0, throttle_pct=75.0
    )
    assert nominal["cyl_torques_nm"][0] == pytest.approx(nominal["cyl_torques_nm"][1], rel=1e-3)

    misfire = combustion.evaluate_combustion(
        m_dot_air_kg_s=0.095,
        crank_rpm=2400.0,
        throttle_pct=75.0,
        combustion_efficiencies=[0.05, 1.0, 1.0, 1.0],
    )
    assert misfire["cyl_torques_nm"][0] < nominal["cyl_torques_nm"][0] * 0.1
    assert misfire["indicated_torque_nm"] < nominal["indicated_torque_nm"]


# ==============================================================================
# 5. Friction and Mechanical Efficiency Tests
# ==============================================================================

def test_friction_model_fmep_quadratic(engine_spec):
    friction = FrictionModel(engine_spec)
    fmep_idle = friction.compute_fmep_bar(crank_rpm=1000.0)
    fmep_rated = friction.compute_fmep_bar(crank_rpm=3880.0)
    assert fmep_idle < fmep_rated
    assert 0.50 <= fmep_idle <= 1.20
    assert 1.80 <= fmep_rated <= 2.80


def test_brake_power_energy_conservation(engine_spec):
    friction = FrictionModel(engine_spec)
    res = friction.evaluate_brake_output(
        indicated_torque_nm=390.0,
        crank_rpm=3880.0,
        p_im_bar=2.45,
        p_em_bar=2.20,
        fuel_mass_flow_kg_s=0.009,
    )
    omega = 3880.0 * (2.0 * math.pi / 60.0)
    calc_power_w = res["brake_torque_nm"] * omega
    assert res["brake_power_w"] == pytest.approx(calc_power_w, rel=1e-4)
    assert 0.0 < res["mechanical_efficiency"] < 1.0
    assert 200.0 <= res["bsfc_g_per_kwh"] <= 320.0


# ==============================================================================
# 6. Thermal Submodel Dynamics Tests
# ==============================================================================

def test_thermal_model_derivatives(engine_spec):
    thermal = ThermalModel(engine_spec)
    # Check derivative signs under high load with head hotter than coolant
    derivs = thermal.compute_thermal_derivatives(
        t_cht_k=360.0,
        t_cool_k=300.0,
        t_oil_k=300.0,
        t_amb_k=288.15,
        airspeed_mps=50.0,
        air_density_kg_m3=1.225,
        p_brake_kw=100.0,
        p_fric_w=12000.0,
        avg_egt_k=900.0,
    )
    assert derivs["d_cht_dt_k_per_s"] > 0.0
    assert derivs["d_cool_dt_k_per_s"] > 0.0
    assert derivs["d_oil_dt_k_per_s"] > 0.0


def test_thermal_radiator_fouling_effect(engine_spec):
    thermal = ThermalModel(engine_spec)
    # Steady coolant derivative should be higher (less heat rejection) when fouled
    d_clean = thermal.compute_thermal_derivatives(
        t_cht_k=420.0,
        t_cool_k=360.0,
        t_oil_k=365.0,
        t_amb_k=288.15,
        airspeed_mps=45.0,
        air_density_kg_m3=1.225,
        p_brake_kw=80.0,
        p_fric_w=10000.0,
        avg_egt_k=850.0,
        radiator_fouling_factor=0.0,
    )["d_cool_dt_k_per_s"]
    d_fouled = thermal.compute_thermal_derivatives(
        t_cht_k=420.0,
        t_cool_k=360.0,
        t_oil_k=365.0,
        t_amb_k=288.15,
        airspeed_mps=45.0,
        air_density_kg_m3=1.225,
        p_brake_kw=80.0,
        p_fric_w=10000.0,
        avg_egt_k=850.0,
        radiator_fouling_factor=0.60,
    )["d_cool_dt_k_per_s"]
    assert d_fouled > d_clean


# ==============================================================================
# 7. Lubrication Hydraulics Submodel Tests
# ==============================================================================

def test_lubrication_viscosity_and_relief_valve(engine_spec):
    lube = LubricationModel(engine_spec)
    visc_cold = lube.compute_oil_viscosity(t_oil_k=293.15)  # 20 C
    visc_hot = lube.compute_oil_viscosity(t_oil_k=363.15)   # 90 C
    assert visc_cold > visc_hot

    # Relief valve regulation at high RPM with cold oil
    cold_pres = lube.evaluate_lubrication(crank_rpm=3880.0, t_oil_k=293.15, relief_valve_stuck_open=False)
    assert cold_pres["oil_pressure_bar"] <= 7.0
    assert bool(cold_pres["relief_valve_active"]) is True

    # Normal warm operating pressure within [2.5, 6.5] bar
    warm_pres = lube.evaluate_lubrication(crank_rpm=3880.0, t_oil_k=353.15, relief_valve_stuck_open=False)
    assert 2.5 <= warm_pres["oil_pressure_bar"] <= 6.5

    # Stuck open relief valve collapses oil pressure below 2.0 bar
    fault_pres = lube.evaluate_lubrication(crank_rpm=3880.0, t_oil_k=353.15, relief_valve_stuck_open=True, oil_loss_factor=0.7)
    assert fault_pres["oil_pressure_bar"] < 2.0


# ==============================================================================
# 8. Propeller and Airframe Submodel Tests
# ==============================================================================

def test_propeller_gearbox_and_power_demand(engine_spec):
    prop = PropellerModel(engine_spec)
    load = prop.compute_propeller_load(crank_rpm=3880.0, p_brake_w=120000.0, rho_amb_kg_m3=1.225, airspeed_mps=50.0)
    assert load["propeller_rpm"] == pytest.approx(3880.0 / 1.69, rel=1e-3)
    assert load["propeller_power_w"] > 50000.0

    demand = prop.compute_aircraft_power_demand(airspeed_mps=50.0, altitude_m=1000.0, rho_amb_kg_m3=1.225, p_brake_w=120000.0)
    assert demand["total_drag_n"] > 0.0
    assert demand["power_required_w"] > 0.0
    assert demand["power_reserve_kw"] > 0.0


# ==============================================================================
# 9. Fault Injection Engine Tests
# ==============================================================================

def test_fault_injection_progression():
    fault = FaultConfig(
        fault_id="INJECTOR_1_COKING",
        fault_type="PHYSICAL_ENGINE_FAULT",
        target_channel_or_component="cylinder_1",
        onset_time_sec=10.0,
        progression_type="LINEAR_RAMP",
        ramp_duration_sec=10.0,
        target_severity=1.0,
    )
    engine = FaultInjectionEngine([fault])

    # Before onset: nominal
    p_pre = engine.get_physical_fault_parameters(current_time_sec=5.0)
    assert p_pre["injector_scales"][0] == 1.0

    # During ramp: partial reduction
    p_mid = engine.get_physical_fault_parameters(current_time_sec=15.0)
    assert 0.60 < p_mid["injector_scales"][0] < 1.0

    # After ramp: full severity (40% coking drop)
    p_full = engine.get_physical_fault_parameters(current_time_sec=25.0)
    assert p_full["injector_scales"][0] == pytest.approx(0.60, abs=1e-3)


# ==============================================================================
# 10. Sensor Observation Model Tests
# ==============================================================================

def test_sensor_measurement_model_observation():
    sensor_model = SensorMeasurementModel(random_seed=42, add_noise=True)
    true_states = {
        "engine_rpm": 2400.0,
        "coolant_temp_c": 82.5,
        "oil_pressure_bar": 4.5,
    }
    observations = sensor_model.observe(true_states)

    assert abs(observations["engine_rpm"] - 2400.0) < 20.0
    assert abs(observations["coolant_temp_c"] - 82.5) < 3.0
    assert abs(observations["oil_pressure_bar"] - 4.5) < 0.2


# ==============================================================================
# 11. End-to-End Simulation Runner Short Run
# ==============================================================================

def test_simulation_runner_short_run():
    runner = SimulationRunner()
    # Create a 5-second test scenario
    test_scenario = SimulationScenario(
        scenario_id="TEST_RUNNER_SHORT",
        scenario_name="Test Short Run",
        description="5s unit test run",
        duration_sec=5.0,
        time_step_sec=1.0,
        flight_profile=[
            (0.0, 500.0, 40.0, 60.0),
            (2.0, 550.0, 42.0, 70.0),
            (5.0, 600.0, 45.0, 75.0),
        ],
        faults=[],
        delta_t_isa_k=0.0,
    )

    df_out = runner.run_scenario(test_scenario, random_seed=42)

    assert len(df_out) == 5
    assert "engine_rpm" in df_out.columns
    assert "engine_rpm_gt" in df_out.columns
    assert "brake_power_kw" in df_out.columns
    assert "brake_power_kw_gt" in df_out.columns
    assert "oil_pressure_bar_gt" in df_out.columns

    # Ground truth channels should have no NaNs
    assert not df_out["brake_power_kw_gt"].isna().any()
    assert not df_out["engine_rpm_gt"].isna().any()

    # Exact mathematical power conservation across the run
    for _, row in df_out.iterrows():
        omega = row["engine_rpm_gt"] * (2.0 * math.pi / 60.0)
        p_calc_kw = (row["brake_torque_nm_gt"] * omega) / 1000.0
        assert row["brake_power_kw_gt"] == pytest.approx(p_calc_kw, rel=1e-4)


# ==============================================================================
# 12. Phase 4 Manifests & Synthetic Datasets Integrity
# ==============================================================================

def test_phase_4_manifests_integrity():
    manifest_dir = Path("data/manifests")
    expected_manifests = [
        "data_gap_registry.csv",
        "reference_engine_registry.csv",
        "engine_parameter_registry.csv",
        "simulation_scenario_registry.csv",
        "fault_scenario_registry.csv",
        "synthetic_dataset_registry.csv",
        "simulation_execution_registry.csv",
    ]
    for mf in expected_manifests:
        p = manifest_dir / mf
        assert p.exists(), f"Manifest missing: {mf}"
        df = pd.read_csv(p)
        assert len(df) > 0, f"Manifest empty: {mf}"


def test_synthetic_scenarios_files_exist():
    synth_dir = Path("data/synthetic")
    assert synth_dir.exists()

    expected_scenarios = [
        "SCENARIO_01_NOMINAL_FLIGHT",
        "SCENARIO_02_HIGH_ALTITUDE_LOITER",
        "SCENARIO_03_HOT_DAY_ISA30_CLIMB",
        "SCENARIO_04_INJECTOR_COKING",
        "SCENARIO_05_CYLINDER_MISFIRE",
        "SCENARIO_06_RADIATOR_FOULING",
        "SCENARIO_07_OIL_PRESSURE_LOSS",
        "SCENARIO_08_INTAKE_RESTRICTION",
        "SCENARIO_09_EGT_SENSOR_DRIFT",
    ]

    for sc in expected_scenarios:
        sc_dir = synth_dir / sc
        assert sc_dir.exists(), f"Scenario dir missing: {sc}"
        parquet_file = sc_dir / f"{sc.lower()}.parquet"
        csv_file = sc_dir / f"{sc.lower()}.csv"
        meta_file = sc_dir / f"{sc.lower()}_metadata.json"

        assert parquet_file.exists(), f"Parquet missing: {parquet_file}"
        assert csv_file.exists(), f"CSV missing: {csv_file}"
        assert meta_file.exists(), f"Metadata missing: {meta_file}"

        # Quick validation of parquet row count and channels
        df = pd.read_parquet(parquet_file)
        assert len(df) >= 1600
        assert df.shape[1] == 102
