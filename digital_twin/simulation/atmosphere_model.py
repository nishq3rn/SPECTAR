"""
Project SPECTAR - Atmospheric Environment Model
Phase 4: Physics-Based Engine Simulation Foundation

Implements the International Standard Atmosphere (ISA) model (ICAO / US Standard 1976)
governing ambient temperature, pressure, air density, speed of sound, and viscosity
from sea level through the tropopause (0 to 11,000 m / 36,089 ft).
"""

from typing import Dict, Any, Optional
import numpy as np


class ISAAtmosphereModel:
    """Standard atmospheric environmental solver with temperature lapse and ISA deviation."""

    # Standard Sea-Level Constants (ISA 1976)
    T0_K: float = 288.15  # Sea-level standard temperature (15.0 °C)
    P0_PA: float = 101325.0  # Sea-level standard pressure (1.01325 bar)
    RHO0_KG_M3: float = 1.2250  # Sea-level standard air density
    L_K_PER_M: float = 0.0065  # Troposphere temperature lapse rate (6.5 K / 1000 m)
    H_TROPOPAUSE_M: float = 11000.0  # Altitude of tropopause
    T_TROPOPAUSE_K: float = 216.65  # Temperature in tropopause (-56.5 °C)
    R_GAS: float = 287.058  # Specific gas constant for dry air (J/(kg*K))
    G0: float = 9.80665  # Standard gravitational acceleration (m/s^2)
    GAMMA_AIR: float = 1.40  # Specific heat ratio of dry air
    SUTHERLAND_S: float = 110.4  # Sutherland constant (K)
    SUTHERLAND_MU0: float = 1.716e-5  # Dynamic viscosity reference (Pa*s)

    def __init__(self, delta_t_isa_k: float = 0.0):
        """
        Args:
            delta_t_isa_k: Temperature deviation from standard day in Kelvin (e.g. +30 K for ISA+30 hot day).
        """
        self.delta_t_isa_k = float(delta_t_isa_k)

    def evaluate(self, altitude_m: float, delta_t_isa_k: Optional[float] = None) -> Dict[str, float]:
        """
        Calculates atmospheric state at the given geometric altitude.

        Args:
            altitude_m: Altitude above Mean Sea Level in meters.
            delta_t_isa_k: Optional temperature deviation override in Kelvin.

        Returns:
            Dictionary containing temperature (K and °C), pressure (Pa and bar),
            density (kg/m^3), speed of sound (m/s), and dynamic viscosity (Pa*s).
        """
        h = max(0.0, float(altitude_m))
        dt_isa = self.delta_t_isa_k if delta_t_isa_k is None else float(delta_t_isa_k)

        if h <= self.H_TROPOPAUSE_M:
            # Troposphere: linear temperature lapse
            t_isa = self.T0_K - self.L_K_PER_M * h
            p_pa = self.P0_PA * (1.0 - (self.L_K_PER_M * h) / self.T0_K) ** (self.G0 / (self.R_GAS * self.L_K_PER_M))
        else:
            # Lower Stratosphere: isothermal layer
            t_isa = self.T_TROPOPAUSE_K
            p_trop = self.P0_PA * (1.0 - (self.L_K_PER_M * self.H_TROPOPAUSE_M) / self.T0_K) ** (
                self.G0 / (self.R_GAS * self.L_K_PER_M)
            )
            delta_h = h - self.H_TROPOPAUSE_M
            p_pa = p_trop * np.exp(-(self.G0 * delta_h) / (self.R_GAS * self.T_TROPOPAUSE_K))

        # Apply ISA temperature offset to ambient temperature
        t_amb_k = t_isa + dt_isa
        t_amb_c = t_amb_k - 273.15

        # Density from ideal gas law: rho = P / (R * T)
        rho_kg_m3 = p_pa / (self.R_GAS * t_amb_k)

        # Speed of sound: a = sqrt(gamma * R * T)
        a_sound_mps = np.sqrt(self.GAMMA_AIR * self.R_GAS * t_amb_k)

        # Dynamic viscosity via Sutherland's formula
        mu_pa_s = self.SUTHERLAND_MU0 * ((t_amb_k / self.T0_K) ** 1.5) * (self.T0_K + self.SUTHERLAND_S) / (
            t_amb_k + self.SUTHERLAND_S
        )

        return {
            "altitude_m": h,
            "altitude_ft": h * 3.28084,
            "ambient_temp_k": t_amb_k,
            "ambient_temp_c": t_amb_c,
            "ambient_pressure_pa": p_pa,
            "ambient_pressure_bar": p_pa / 100000.0,
            "air_density_kg_m3": rho_kg_m3,
            "density_ratio_sigma": rho_kg_m3 / self.RHO0_KG_M3,
            "speed_of_sound_mps": a_sound_mps,
            "dynamic_viscosity_pa_s": mu_pa_s,
        }
