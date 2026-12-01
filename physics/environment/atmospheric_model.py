"""
PROJECT SPECTAR - Atmospheric Environment Model (ICAO / ISA 1976)
Computes ambient static pressure, temperature, density, and sound speed as a function of altitude.
"""

import math
from dataclasses import dataclass
from typing import Optional


@dataclass
class AtmosphereState:
    """Atmospheric state at a specific flight geopotential altitude."""
    altitude_m: float
    pressure_pa: float
    pressure_bar: float
    temperature_k: float
    temperature_c: float
    density_kg_m3: float
    speed_of_sound_mps: float
    density_ratio_sigma: float
    isa_temp_offset_k: float = 0.0


class ISAAtmosphereModel:
    """Standard ISA 1976 troposphere and lower stratosphere reduction."""

    P0_PA: float = 101325.0
    T0_K: float = 288.15
    RHO0_KG_M3: float = 1.225
    LAPSE_RATE_K_M: float = 0.0065
    R_AIR_J_KG_K: float = 287.05
    G0_M_S2: float = 9.80665
    GAMMA: float = 1.40
    TROPOPAUSE_ALT_M: float = 11000.0

    @classmethod
    def calculate_properties(cls, altitude_m: float, delta_isa_k: float = 0.0) -> AtmosphereState:
        """Calculates standard atmospheric properties up to 18,000 m (UAV flight envelope)."""
        alt_clamped = max(0.0, min(18000.0, altitude_m))

        if alt_clamped <= cls.TROPOPAUSE_ALT_M:
            # Troposphere: constant lapse rate L = 0.0065 K/m
            t_isa_k = cls.T0_K - (cls.LAPSE_RATE_K_M * alt_clamped)
            exponent = cls.G0_M_S2 / (cls.R_AIR_J_KG_K * cls.LAPSE_RATE_K_M)
            p_pa = cls.P0_PA * ((t_isa_k / cls.T0_K) ** exponent)
        else:
            # Stratosphere base (11,000m to 18,000m): isothermal at -56.5 °C (216.65 K)
            t_tropo_k = cls.T0_K - (cls.LAPSE_RATE_K_M * cls.TROPOPAUSE_ALT_M)
            p_tropo_pa = cls.P0_PA * ((t_tropo_k / cls.T0_K) ** (cls.G0_M_S2 / (cls.R_AIR_J_KG_K * cls.LAPSE_RATE_K_M)))
            dh = alt_clamped - cls.TROPOPAUSE_ALT_M
            p_pa = p_tropo_pa * math.exp(-cls.G0_M_S2 * dh / (cls.R_AIR_J_KG_K * t_tropo_k))
            t_isa_k = t_tropo_k

        # Apply non-standard day temperature offset
        t_actual_k = max(180.0, t_isa_k + delta_isa_k)
        rho = p_pa / (cls.R_AIR_J_KG_K * t_actual_k)
        sound_speed = math.sqrt(cls.GAMMA * cls.R_AIR_J_KG_K * t_actual_k)

        return AtmosphereState(
            altitude_m=alt_clamped,
            pressure_pa=p_pa,
            pressure_bar=p_pa / 100000.0,
            temperature_k=t_actual_k,
            temperature_c=t_actual_k - 273.15,
            density_kg_m3=rho,
            speed_of_sound_mps=sound_speed,
            density_ratio_sigma=rho / cls.RHO0_KG_M3,
            isa_temp_offset_k=delta_isa_k,
        )

    @classmethod
    def pressure_to_altitude(cls, pressure_bar: float) -> float:
        """Inverts barometric formula to calculate pressure altitude in meters."""
        p_pa = max(1000.0, pressure_bar * 100000.0)
        exponent = (cls.R_AIR_J_KG_K * cls.LAPSE_RATE_K_M) / cls.G0_M_S2
        h = (cls.T0_K / cls.LAPSE_RATE_K_M) * (1.0 - ((p_pa / cls.P0_PA) ** exponent))
        return max(0.0, h)
