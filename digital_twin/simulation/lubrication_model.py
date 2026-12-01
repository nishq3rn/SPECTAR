"""
Project SPECTAR - Lubrication Hydraulic & Oil Pressure Model
Phase 4: Physics-Based Engine Simulation Foundation

Models positive-displacement oil pump flow, viscosity-temperature dependency (SAE 5W-40),
bearing hydraulic resistance, pressure relief valve regulation, and lubrication degradation.
"""

from typing import Dict, Any, Optional
import numpy as np
from digital_twin.simulation.reference_engine import ReferenceEngineAE330


class LubricationModel:
    """Calculates lubrication oil viscosity, gallery pressure, relief valve bypass, and pump delivery."""

    def __init__(self, engine: Optional[ReferenceEngineAE330] = None):
        self.engine = engine or ReferenceEngineAE330()

        # Positive-displacement pump displacement (m^3 per crank revolution)
        self.pump_disp_m3_per_rev = 6.2e-6  # 6.2 cm^3 per revolution
        self.bearing_resistance_m_inv3 = 4.5e10  # Geometric hydraulic flow resistance of main & rod bearings
        self.relief_valve_crack_bar = 6.2  # Relief valve cracking pressure set-point (bar)
        self.relief_valve_slope = 0.5  # Relief valve opening stiffness (bar / (m^3/s))

        # Vogel viscosity parameters for SAE 5W-40 Synthetic Aero Diesel Engine Oil
        # mu(T) = A * exp(B / (T_K - C)) in Pa*s
        self.vogel_a = 0.00018  # Pa*s
        self.vogel_b = 850.0  # Kelvin
        self.vogel_c = 180.0  # Kelvin

    def compute_oil_viscosity(self, t_oil_k: float) -> float:
        """Calculates dynamic viscosity (Pa*s) as a function of oil temperature."""
        t_clamped = max(240.0, float(t_oil_k))
        mu = self.vogel_a * np.exp(self.vogel_b / max(10.0, t_clamped - self.vogel_c))
        # Clamp between 0.003 Pa*s (hot 140 C) and 0.8 Pa*s (sub-zero cold start)
        return float(np.clip(mu, 0.003, 0.800))

    def evaluate_lubrication(
        self,
        crank_rpm: float,
        t_oil_k: float,
        oil_loss_factor: float = 0.0,
        relief_valve_stuck_open: bool = False,
    ) -> Dict[str, float]:
        """
        Calculates oil pressure, pump volumetric delivery, and lubrication health state.

        Args:
            crank_rpm: Crankshaft speed in RPM.
            t_oil_k: Oil temperature in Kelvin.
            oil_loss_factor: Hydraulic loss factor (0.0 = healthy, 1.0 = total pressure loss).
            relief_valve_stuck_open: If True, simulates spring failure / stuck open relief valve.
        """
        rpm = max(100.0, crank_rpm)
        rev_per_sec = rpm / 60.0

        # 1. Pump volumetric delivery rate (m^3/s)
        vol_flow_pump = self.pump_disp_m3_per_rev * rev_per_sec * max(0.05, 1.0 - oil_loss_factor)

        # 2. Dynamic viscosity
        viscosity_pa_s = self.compute_oil_viscosity(t_oil_k)

        # 3. Unregulated gallery pressure across bearings (Hagen-Poiseuille)
        # Delta P = R_bearings * mu * Q
        p_unregulated_pa = self.bearing_resistance_m_inv3 * viscosity_pa_s * vol_flow_pump
        p_unregulated_bar = p_unregulated_pa / 100000.0

        # 4. Pressure relief valve behavior
        if relief_valve_stuck_open:
            # Massive bypass to sump, pressure collapses to ~1.2 bar
            p_gallery_bar = float(np.clip(p_unregulated_bar * 0.25, 0.8, 1.5))
            relief_bypassing = True
        else:
            if p_unregulated_bar > self.relief_valve_crack_bar:
                # Regulated to relief pressure ceiling
                excess = p_unregulated_bar - self.relief_valve_crack_bar
                p_gallery_bar = float(self.relief_valve_crack_bar + 0.15 * np.log1p(excess))
                relief_bypassing = True
            else:
                p_gallery_bar = float(p_unregulated_bar)
                relief_bypassing = False

        # Apply hydraulic loss reduction
        p_gallery_bar = float(np.clip(p_gallery_bar * (1.0 - oil_loss_factor), 0.2, 7.5))

        return {
            "oil_viscosity_pa_s": viscosity_pa_s,
            "pump_delivery_lpm": vol_flow_pump * 60000.0,  # Litres per minute
            "unregulated_pressure_bar": p_unregulated_bar,
            "oil_pressure_bar": p_gallery_bar,
            "oil_pressure_pa": p_gallery_bar * 100000.0,
            "relief_valve_active": float(relief_bypassing),
        }
