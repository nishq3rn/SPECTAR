"""
PROJECT SPECTAR - Thermodynamic Heat Balance & First Law Audit
Verifies energy conservation across shaft work, heat rejection, and exhaust enthalpy.
"""

from typing import Dict, Any


class HeatBalanceModel:
    """Audits First-Law thermodynamic energy conservation across the engine control volume."""

    @staticmethod
    def audit_energy_balance(
        q_dot_fuel_w: float,
        p_brake_w: float,
        p_fric_w: float,
        q_rad_out_w: float,
        q_exhaust_w: float,
    ) -> Dict[str, Any]:
        """
        Energy Balance Verification:
        Q_fuel = P_brake + Q_rad (coolant/oil) + Q_exhaust + Q_unaccounted (convection/radiation)
        """
        if q_dot_fuel_w <= 10.0:
            return {"status": "ZERO_FUEL_INJECTION", "residual_w": 0.0, "closure_error_pct": 0.0}

        accounted_energy = p_brake_w + q_rad_out_w + q_exhaust_w
        unaccounted_energy = q_dot_fuel_w - accounted_energy
        closure_error_pct = (abs(unaccounted_energy) / q_dot_fuel_w) * 100.0

        return {
            "q_dot_fuel_w": q_dot_fuel_w,
            "p_brake_w": p_brake_w,
            "p_fric_w": p_fric_w,
            "q_rad_out_w": q_rad_out_w,
            "q_exhaust_w": q_exhaust_w,
            "q_unaccounted_w": unaccounted_energy,
            "closure_error_pct": round(closure_error_pct, 2),
            "is_conserved": closure_error_pct <= 10.0,
        }
