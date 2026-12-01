"""
PROJECT SPECTAR - Fuel System and Energy Release Tests
Verifies Jet A-1 fuel flow conversion, FADEC maps, equivalence ratio, and BSFC calculations.
"""

import pytest
from physics.engine.engine_parameters import EngineParameters
from physics.fuel.fuel_model import FuelSystemModel
from physics.fuel.fuel_energy import FuelEnergyModel


def test_fuel_mass_volumetric_conversion():
    params = EngineParameters()
    fuel_model = FuelSystemModel(params)

    # 36.0 L/h of Jet A-1 (840 kg/m3) -> 36 * 840 / 3600000 = 0.0084 kg/s
    m_dot = fuel_model.volumetric_to_mass_flow(36.0, density_kg_m3=840.0)
    assert pytest.approx(m_dot, rel=1e-3) == 0.0084

    # Reverse conversion
    v_lph = fuel_model.mass_flow_to_volumetric(m_dot, density_kg_m3=840.0)
    assert pytest.approx(v_lph, rel=1e-3) == 36.0


def test_expected_fuel_flow_easa_ratings():
    params = EngineParameters()
    fuel_model = FuelSystemModel(params)

    # Ground idle (0% throttle, 890 RPM, 1.0 bar MAP)
    ff_idle = fuel_model.calculate_expected_fuel_flow(throttle_pct=0.0, rpm=890.0, map_bar=1.0)
    assert 2.5 <= ff_idle <= 3.2  # EASA warm idle spec: ~2.8 L/h

    # Full takeoff power (100% throttle, 3880 RPM, 3.10 bar MAP)
    ff_takeoff = fuel_model.calculate_expected_fuel_flow(throttle_pct=100.0, rpm=3880.0, map_bar=3.10)
    assert 36.0 <= ff_takeoff <= 40.5  # EASA takeoff rating: ~38.5 L/h


def test_equivalence_ratio_lean_diesel():
    params = EngineParameters()
    fuel_model = FuelSystemModel(params)

    # Cruise condition: 0.050 kg/s air, 0.002 kg/s fuel -> AFR = 25.0
    lambda_val, phi = fuel_model.calculate_equivalence_ratio(m_dot_fuel_kg_s=0.002, m_dot_air_kg_s=0.050)
    # AFR stoich = 14.5 -> phi = 14.5 / 25.0 = 0.58 (lean combustion)
    assert pytest.approx(phi, rel=1e-2) == 0.58
    assert phi < 0.82  # Below FADEC smoke limit


def test_efficiency_and_bsfc_best_economy():
    params = EngineParameters()
    energy_model = FuelEnergyModel(params)

    # Best-economy cruise: 75 kW brake power with 19.0 L/h Jet A-1 (~0.00443 kg/s)
    m_dot_f = (19.0 * 840.0) / 3600000.0
    eta_th, bsfc = energy_model.calculate_efficiency_and_bsfc(brake_power_w=75000.0, m_dot_fuel_kg_s=m_dot_f)

    # Certified Austro AE330 best-economy BSFC ~ 215 g/(kW*h), eta_th ~ 39%
    assert 205.0 < bsfc < 235.0
    assert 0.35 < eta_th < 0.42
