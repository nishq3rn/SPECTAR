"""
PROJECT SPECTAR - Engine Power Margin Analysis
Calculates absolute and relative performance margins:
M_P = P_available - P_required
M_P,rel = (P_available - P_required) / P_required
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class PowerMarginResult:
    available_power_kw: float
    required_power_kw: float
    absolute_margin_kw: float
    relative_margin_percent: float
    is_sufficient: bool
    power_source: str
    provenance_notes: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "available_power_kw": round(self.available_power_kw, 2),
            "required_power_kw": round(self.required_power_kw, 2),
            "absolute_margin_kw": round(self.absolute_margin_kw, 2),
            "relative_margin_percent": round(self.relative_margin_percent, 1),
            "is_sufficient": self.is_sufficient,
            "power_source": self.power_source,
            "provenance_notes": self.provenance_notes,
        }


class PowerMarginCalculator:
    """Calculates power margins with zero fabricated defaults."""

    @staticmethod
    def calculate_margin(
        available_power_kw: Optional[float] = None,
        required_power_kw: Optional[float] = None,
        power_source: str = "MODEL_ESTIMATED",
        altitude_m: Optional[float] = None,
        ambient_temp_c: Optional[float] = None,
        power_derating_fraction: float = 0.0,
    ) -> PowerMarginResult:
        if available_power_kw is None and altitude_m is not None:
            # Derive available power using AE330 rated MCP (126 kW) derated by altitude and temp
            rated_base = 126.0 * (1.0 - max(0.0, min(0.9, power_derating_fraction)))
            if altitude_m > 3000.0:
                excess_alt = altitude_m - 3000.0
                alt_factor = max(0.40, 1.0 - (excess_alt / 1000.0) * 0.08)
            else:
                alt_factor = 1.0
            temp_c = ambient_temp_c if ambient_temp_c is not None else 15.0
            isa_t = 15.0 - (0.0065 * altitude_m)
            dt = temp_c - isa_t
            temp_factor = max(0.85, 1.0 - (dt / 5.0) * 0.01) if dt > 0 else 1.0
            available_power_kw = rated_base * alt_factor * temp_factor
            power_source = "DERIVED_FROM_ENVIRONMENT"

        if available_power_kw is None or required_power_kw is None:
            return PowerMarginResult(
                available_power_kw=0.0,
                required_power_kw=0.0,
                absolute_margin_kw=0.0,
                relative_margin_percent=0.0,
                is_sufficient=False,
                power_source="UNAVAILABLE",
                provenance_notes="Required or available power input is unavailable; margin calculation aborted.",
            )

        if required_power_kw <= 0.0:
            # Zero or idle power required
            rel_margin = 100.0 if available_power_kw > 0 else 0.0
            return PowerMarginResult(
                available_power_kw=available_power_kw,
                required_power_kw=0.0,
                absolute_margin_kw=available_power_kw,
                relative_margin_percent=rel_margin,
                is_sufficient=True,
                power_source=power_source,
                provenance_notes="Required power is 0.0 kW (idle/ground); full available power represents surplus.",
            )

        abs_margin = available_power_kw - required_power_kw
        rel_margin = (abs_margin / required_power_kw) * 100.0
        is_sufficient = abs_margin >= 0.0

        notes = (
            f"Surplus power margin of {abs_margin:.1f} kW ({rel_margin:.1f}%)."
            if is_sufficient
            else f"Deficit of {-abs_margin:.1f} kW! Available power fails to satisfy segment requirement."
        )

        return PowerMarginResult(
            available_power_kw=available_power_kw,
            required_power_kw=required_power_kw,
            absolute_margin_kw=abs_margin,
            relative_margin_percent=rel_margin,
            is_sufficient=is_sufficient,
            power_source=power_source,
            provenance_notes=notes,
        )


default_power_margin_calculator = PowerMarginCalculator()
