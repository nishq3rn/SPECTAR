"""
PROJECT SPECTAR - Strongly-Typed Engine Parameters
Provides high-performance numeric access to Austro AE330 certified engine parameters.
"""

import math
from typing import Optional
from .engine_configuration import EngineConfiguration


class EngineParameters:
    """Strongly-typed parameter registry for Austro Engine AE330."""

    def __init__(self, config: Optional[EngineConfiguration] = None):
        self.config = config or EngineConfiguration()

        # Engine Metadata
        self.manufacturer: str = self.config.metadata.get("manufacturer", "Austro Engine GmbH")
        self.model: str = self.config.metadata.get("model", "E4P / AE330")
        self.certification: str = self.config.metadata.get("certification", "EASA.E.200")

        # Geometry
        geom = self.config.geometry
        self.num_cylinders: int = int(geom.get("num_cylinders", 4))
        self.bore_m: float = float(geom.get("bore_m", 0.083))
        self.stroke_m: float = float(geom.get("stroke_m", 0.092))
        self.displacement_m3: float = float(geom.get("displacement_m3", 0.001991))
        self.compression_ratio: float = float(geom.get("compression_ratio", 18.0))
        self.connecting_rod_length_m: float = float(geom.get("connecting_rod_length_m", 0.145))
        self.piston_area_m2: float = (math.pi / 4.0) * (self.bore_m ** 2)

        # Ratings & Operating Speeds
        ratings = self.config.ratings
        self.takeoff_power_w: float = float(ratings.get("takeoff_power_w", 132000.0))
        self.takeoff_power_kw: float = self.takeoff_power_w / 1000.0
        self.takeoff_rpm: float = float(ratings.get("takeoff_rpm", 3880.0))
        self.max_continuous_power_w: float = float(ratings.get("max_continuous_power_w", 126000.0))
        self.max_continuous_rpm: float = float(ratings.get("max_continuous_rpm", 3880.0))
        self.idle_rpm: float = float(ratings.get("idle_rpm", 890.0))
        self.gearbox_ratio: float = float(ratings.get("gearbox_reduction_ratio", 1.690))
        self.propeller_takeoff_rpm: float = self.takeoff_rpm / self.gearbox_ratio

        # Rotational Inertia
        iner = self.config.inertia
        self.engine_inertia_kg_m2: float = float(iner.get("engine_rotational_inertia_kg_m2", 0.185))
        self.propeller_inertia_kg_m2: float = float(iner.get("propeller_inertia_kg_m2", 1.250))
        self.reflected_propeller_inertia_kg_m2: float = self.propeller_inertia_kg_m2 / (self.gearbox_ratio ** 2)
        self.total_effective_inertia_kg_m2: float = self.engine_inertia_kg_m2 + self.reflected_propeller_inertia_kg_m2
        self.effective_inertia_kg_m2: float = self.total_effective_inertia_kg_m2

        # Fuel Characteristics
        fuel = self.config.fuel
        self.primary_fuel: str = fuel.get("primary_fuel", "Jet A-1")
        self.lhv_j_kg: float = float(fuel.get("lower_heating_value_j_kg", 43100000.0))
        self.lhv_mj_kg: float = self.lhv_j_kg / 1e6
        self.fuel_density_ref_kg_m3: float = float(fuel.get("fuel_density_kg_m3_at_15c", 840.0))
        self.fuel_thermal_expansion: float = float(fuel.get("fuel_thermal_expansion_coeff", -0.00087))
        self.stoich_afr: float = float(fuel.get("stoichiometric_air_fuel_ratio", 14.50))

        # Operational & Statutory Certification Limits
        limits = self.config.limits
        self.max_coolant_temp_c: float = float(limits.get("max_coolant_temp_c", 105.0))
        self.min_coolant_temp_c: float = float(limits.get("min_coolant_temp_c", -30.0))
        self.max_oil_temp_c: float = float(limits.get("max_oil_temp_c", 140.0))
        self.min_oil_temp_takeoff_c: float = float(limits.get("min_oil_temp_takeoff_c", 50.0))
        self.max_cht_c: float = float(limits.get("max_cht_c", 250.0))
        self.max_egt_c: float = float(limits.get("max_egt_c", 850.0))
        self.min_oil_pressure_idle_bar: float = float(limits.get("min_oil_pressure_idle_bar", 0.90))
        self.min_oil_pressure_normal_bar: float = float(limits.get("min_oil_pressure_normal_bar", 2.50))
        self.max_oil_pressure_normal_bar: float = float(limits.get("max_oil_pressure_normal_bar", 6.00))
        self.max_oil_pressure_cold_bar: float = float(limits.get("max_oil_pressure_cold_bar", 6.50))
        self.max_manifold_pressure_bar: float = float(limits.get("max_manifold_pressure_bar", 3.10))

        # Thermal Capacitance & Conductance Parameters
        therm = self.config.thermal
        self.head_capacitance_j_k: float = float(therm.get("cylinder_head_heat_capacity_j_k", 45000.0))
        self.coolant_capacitance_j_k: float = float(therm.get("coolant_jacket_heat_capacity_j_k", 60000.0))
        self.oil_capacitance_j_k: float = float(therm.get("oil_sump_heat_capacity_j_k", 35000.0))
        self.head_to_coolant_conductance_w_k: float = float(therm.get("head_to_coolant_conductance_w_k", 850.0))
        self.oil_to_coolant_conductance_w_k: float = float(therm.get("oil_to_coolant_cooler_conductance_w_k", 320.0))
        self.radiator_heat_transfer_coeff: float = float(therm.get("radiator_air_heat_transfer_coeff_w_m2_k", 120.0))
        self.radiator_area_m2: float = float(therm.get("radiator_frontal_area_m2", 0.125))

    def get_mean_piston_speed(self, rpm: float) -> float:
        """Returns mean piston speed Sp = 2 * Stroke * (N / 60) in m/s."""
        return 2.0 * self.stroke_m * (rpm / 60.0)

    def get_fuel_density(self, temp_c: float) -> float:
        """Calculates temperature-dependent Jet A-1 fuel density in kg/m3."""
        # Density drops linearly with temperature above 15 °C
        delta_t = temp_c - 15.0
        rho = self.fuel_density_ref_kg_m3 * (1.0 + self.fuel_thermal_expansion * delta_t)
        return max(750.0, min(890.0, rho))
