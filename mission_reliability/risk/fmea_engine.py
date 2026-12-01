"""
PROJECT SPECTAR - Aerospace FMEA (Failure Mode and Effects Analysis) Engine
Maps engine failure modes to local and mission effects, detection methods, and mitigations.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class FMEAEntry:
    failure_mode_id: str
    subsystem: str
    failure_description: str
    potential_local_effect: str
    potential_mission_effect: str
    detection_method: str
    supporting_evidence: str
    mitigation_action: str
    criticality_rank: int       # 1 (Negligible) to 5 (Catastrophic)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "failure_mode_id": self.failure_mode_id,
            "subsystem": self.subsystem,
            "failure_description": self.failure_description,
            "potential_local_effect": self.potential_local_effect,
            "potential_mission_effect": self.potential_mission_effect,
            "detection_method": self.detection_method,
            "supporting_evidence": self.supporting_evidence,
            "mitigation_action": self.mitigation_action,
            "criticality_rank": self.criticality_rank,
        }


class FMEAEngine:
    """Aerospace FMEA table and query engine for Austro AE330 aero-piston UAV engines."""

    def __init__(self):
        self.entries: Dict[str, FMEAEntry] = {
            "FAULT_OIL_PRESS_LOSS": FMEAEntry(
                failure_mode_id="FAULT_OIL_PRESS_LOSS",
                subsystem="LUBRICATION",
                failure_description="Lubrication oil delivery pressure loss / relief valve bypass.",
                potential_local_effect="Loss of crankshaft and conrod journal hydrodynamic oil film; metal-on-metal friction.",
                potential_mission_effect="Catastrophic engine seizure in-flight; complete loss of thrust; forced landing/ditching.",
                detection_method="Oil pressure transducer SENS_OIL_01 + delivery index ratio.",
                supporting_evidence="P_oil < 1.50 bar with N > 1500 RPM; delivery index < 2.0 bar/kRPM.",
                mitigation_action="Throttle back immediately; select nearest emergency airfield; prepare forced landing.",
                criticality_rank=5,
            ),
            "FAULT_COOLANT_LEAK": FMEAEntry(
                failure_mode_id="FAULT_COOLANT_LEAK",
                subsystem="COOLING",
                failure_description="Cooling liquid loss or pressure cap breach.",
                potential_local_effect="Coolant fluid depletion; localized boiling steam pockets in cylinder head jackets.",
                potential_mission_effect="Thermal runaway; cylinder head warping; piston crown seizure.",
                detection_method="Coolant temperature rate-of-change + CHT divergence.",
                supporting_evidence="T_coolant > 105 C residual breach followed by rapid CHT divergence.",
                mitigation_action="Execute immediate precautionary descent; divert to nearest recovery strip.",
                criticality_rank=5,
            ),
            "FAULT_RAD_FOULING": FMEAEntry(
                failure_mode_id="FAULT_RAD_FOULING",
                subsystem="COOLING",
                failure_description="Radiator heat exchanger external clogging or internal scale fouling.",
                potential_local_effect="Reduced heat rejection coefficient (UA); elevated coolant temperature under climb.",
                potential_mission_effect="Restricts sustained high-power climb; requires lower cruise power setting.",
                detection_method="Observer coolant temperature residual r_Tcoolant > +8.0 C.",
                supporting_evidence="Positive coolant temperature drift correlating with engine power.",
                mitigation_action="Step-climb with cooling intervals; increase airspeed to boost ram air airflow.",
                criticality_rank=3,
            ),
            "FAULT_INTAKE_RESTRICTION": FMEAEntry(
                failure_mode_id="FAULT_INTAKE_RESTRICTION",
                subsystem="INDUCTION",
                failure_description="Air filter particulate saturation or induction duct icing.",
                potential_local_effect="Pressure drop across induction tract; negative manifold absolute pressure residual.",
                potential_mission_effect="Loss of maximum takeoff power; reduced rate of climb; potential inability to clear terrain.",
                detection_method="MAP observer residual delta P_map < -0.25 bar.",
                supporting_evidence="Discrepancy between commanded throttle boost and actual intake plenum pressure.",
                mitigation_action="Engage alternate air door; verify MAP response; derate altitude profile.",
                criticality_rank=3,
            ),
            "FAULT_INJECTOR_COKING": FMEAEntry(
                failure_mode_id="FAULT_INJECTOR_COKING",
                subsystem="FUEL",
                failure_description="Common-rail fuel injector nozzle orifice carbon deposit buildup.",
                potential_local_effect="Impaired fuel atomization; combustion delay on affected cylinder.",
                potential_mission_effect="Increased Brake Specific Fuel Consumption (BSFC); range deficit; cylinder head thermal stress.",
                detection_method="EGT dispersion spread + fuel flow residual.",
                supporting_evidence="Single-cylinder EGT discrepancy > 45 C; elevated fuel burn rate.",
                mitigation_action="Monitor fuel consumption closely; maintain cruise power; schedule injector overhaul.",
                criticality_rank=3,
            ),
            "FAULT_GOVERNOR_HUNTING": FMEAEntry(
                failure_mode_id="FAULT_GOVERNOR_HUNTING",
                subsystem="MECHANICAL",
                failure_description="Constant-speed propeller governor servo valve cavitation or pilot valve stiction.",
                potential_local_effect="Periodic oscillatory speed hunting (1-3 Hz) around commanded RPM setpoint.",
                potential_mission_effect="Thrust perturbation; aircraft pitch oscillations; degraded optical sensor imaging.",
                detection_method="RPM coefficient of variation CV_rpm > 2.2% with periodic spectral peak.",
                supporting_evidence="Sustained sinusoidal speed fluctuation with amplitude > 80 RPM.",
                mitigation_action="Adjust propeller speed setpoint away from resonant hunting band.",
                criticality_rank=2,
            ),
            "FAULT_SENSOR_DROPOUT_OR_STUCK": FMEAEntry(
                failure_mode_id="FAULT_SENSOR_DROPOUT_OR_STUCK",
                subsystem="INSTRUMENTATION",
                failure_description="Transducer wiring fault, open circuit, ADC freeze, or telemetry packet loss.",
                potential_local_effect="Loss of direct observability on affected engine channel.",
                potential_mission_effect="Degrades FADEC / diagnostic confidence; increases mission epistemic uncertainty.",
                detection_method="Sensor quality gate: zero variance or out-of-bounds voltage.",
                supporting_evidence="Channel quality monitor flags status as STUCK_VALUE, MISSING, or OUT_OF_BOUNDS.",
                mitigation_action="Quarantine channel; failover to analytical observer estimate from digital twin.",
                criticality_rank=2,
            ),
        }

    def get_entry(self, failure_mode_id: str) -> Optional[FMEAEntry]:
        return self.entries.get(failure_mode_id)

    def list_all_entries(self) -> List[FMEAEntry]:
        return list(self.entries.values())


default_fmea_engine = FMEAEngine()
