"""
Project SPECTAR - Label Quality & Prediction Feasibility Auditor.
Evaluates ground-truth fault labels, maintenance records, temporal onset definitions,
and assigns prediction feasibility ratings across aerospace diagnostic tasks.
"""

from typing import Dict, Any, List


PREDICTION_CAPABILITY_AUDIT = {
    "ngafid_fleet": {
        "label_source": "flight_header.csv maintenance descriptions & before_after tags",
        "label_type": "FLIGHT_LEVEL_POST_MAINTENANCE_TAG",
        "has_exact_onset_timestamp": False,
        "is_run_to_failure": False,
        "class_balance_notes": "Imbalanced: 10k intake gasket leak, 5k rocker cover leak, 670 engine rough, 643 engine failure.",
        "feasibility": {
            "anomaly_detection": "DIRECTLY_SUPPORTED - Substantial nominal flight profiles establish baseline envelope",
            "fault_classification": "PARTIALLY_SUPPORTED - Coarse flight-level classification; lacks millisecond fault onset",
            "fault_onset_detection": "NOT_SUPPORTED - Maintenance logged days/hours after flight, not on-sensor trigger",
            "fault_progression": "PARTIALLY_SUPPORTED - Multi-flight degradation visible in CHT/EGT trends across consecutive flights",
            "rul_estimation": "NOT_SUPPORTED - Maintenance performed preventatively, no run-to-catastrophic-failure",
            "mission_reliability": "PARTIALLY_SUPPORTED - Provides historical failure rates and thermal excursion frequencies",
        },
    },
    "liu_ice": {
        "label_source": "Deterministic filename fault tags and wltp_fault_time.txt",
        "label_type": "CALIBRATED_BENCH_FAULT_INJECTION",
        "has_exact_onset_timestamp": True,
        "is_run_to_failure": False,
        "class_balance_notes": "Balanced across leak sizes (4mm) and sensor scaling gains (-15% to +15%).",
        "feasibility": {
            "anomaly_detection": "DIRECTLY_SUPPORTED - Clean nominal runs (ftp75city2_NF, wltp_NF_2)",
            "fault_classification": "DIRECTLY_SUPPORTED - Distinct classes: intake leak, manifold sensor gain, intercooler sensor gain",
            "fault_onset_detection": "DIRECTLY_SUPPORTED - wltp_fault_time.txt records exact time of fault introduction",
            "fault_progression": "PARTIALLY_SUPPORTED - Step-function faults rather than continuous wear degradation",
            "rul_estimation": "NOT_SUPPORTED - No mechanical wear to failure",
            "mission_reliability": "NOT_SUPPORTED - Automotive test bench lacking flight profile context",
        },
    },
    "engine_fault_db": {
        "label_source": "Categorical integer column in EngineFaultDB_Final.csv",
        "label_type": "LAB_INDUCED_STEADY_STATE_FAULT",
        "has_exact_onset_timestamp": False,
        "is_run_to_failure": False,
        "class_balance_notes": "Well balanced: Normal (28.6%), Misfire (19.6%), AFR leak (26.8%), Sensor (25.0%).",
        "feasibility": {
            "anomaly_detection": "DIRECTLY_SUPPORTED - 16,000 clean baseline records",
            "fault_classification": "DIRECTLY_SUPPORTED - 4 discrete well-separated classes",
            "fault_onset_detection": "NOT_SUPPORTED - Shuffled or steady-state records without continuous time index",
            "fault_progression": "NOT_SUPPORTED - Discrete static operational states",
            "rul_estimation": "NOT_SUPPORTED - Zero wear progression",
            "mission_reliability": "NOT_SUPPORTED - Automotive stationary stand",
        },
    },
    "marine_engine": {
        "label_source": "Subdirectory classification and dataset_index.csv",
        "label_type": "BENCH_COMPONENT_DEGRADATION_LEVELS",
        "has_exact_onset_timestamp": True,
        "is_run_to_failure": False,
        "class_balance_notes": "Segmented by load levels (40%, 60%, 75%, 85%) across 4 fault modes.",
        "feasibility": {
            "anomaly_detection": "DIRECTLY_SUPPORTED - Reference_Data.csv provides clean healthy baselines",
            "fault_classification": "DIRECTLY_SUPPORTED - Injector nozzle, turbine degradation, air filter, cooler fouling",
            "fault_onset_detection": "PARTIALLY_SUPPORTED - Run-level induced state changes",
            "fault_progression": "DIRECTLY_SUPPORTED - Multi-stage severity percentages (40% to 85% load fouling)",
            "rul_estimation": "PARTIALLY_SUPPORTED - Fouling progression can support component life modeling",
            "mission_reliability": "NOT_SUPPORTED - Marine vessel operational envelope",
        },
    },
    "alfa_uav": {
        "label_source": "Processed flight directories & Dataflash autonomous logs",
        "label_type": "IN_FLIGHT_AUTONOMOUS_PROPULSION_FAILURE",
        "has_exact_onset_timestamp": True,
        "is_run_to_failure": False,
        "class_balance_notes": "47 flights: 18 engine failures, control surface failures, nominal flights.",
        "feasibility": {
            "anomaly_detection": "DIRECTLY_SUPPORTED - Normal autonomous flight segments",
            "fault_classification": "DIRECTLY_SUPPORTED - Engine power loss vs aileron/rudder/elevator failures",
            "fault_onset_detection": "DIRECTLY_SUPPORTED - Exact timestamp of autonomous failure injection",
            "fault_progression": "PARTIALLY_SUPPORTED - Rapid engine RPM rundown and loss of airspeed",
            "rul_estimation": "NOT_SUPPORTED - Sudden abrupt power cutoff",
            "mission_reliability": "DIRECTLY_SUPPORTED - Validates emergency return-to-base glide reachability",
        },
    },
    "3500_default": {
        "label_source": "MATLAB table class variables",
        "label_type": "INDUCED_MECHANICAL_FAULTS_WITH_NOISE",
        "has_exact_onset_timestamp": False,
        "is_run_to_failure": False,
        "class_balance_notes": "Evaluated across 4 explicit SNR noise levels (0 dB, 15 dB, 30 dB, 60 dB).",
        "feasibility": {
            "anomaly_detection": "DIRECTLY_SUPPORTED - Healthy vibration baseline under noise",
            "fault_classification": "DIRECTLY_SUPPORTED - Multiclass mechanical fault classification",
            "fault_onset_detection": "NOT_SUPPORTED - Windowed feature extractions",
            "fault_progression": "NOT_SUPPORTED - Static operating conditions",
            "rul_estimation": "NOT_SUPPORTED - No wear degradation trajectories",
            "mission_reliability": "NOT_SUPPORTED - Laboratory bench acoustic test",
        },
    },
    "nasa_cmapss": {
        "label_source": "Engine unit ID, cycle counter, and RUL_FD00x.txt targets",
        "label_type": "CONTINUOUS_RUN_TO_FAILURE_RUL",
        "has_exact_onset_timestamp": True,
        "is_run_to_failure": True,
        "class_balance_notes": "Hundreds of complete run-to-failure trajectories ending in catastrophic wear.",
        "feasibility": {
            "anomaly_detection": "DIRECTLY_SUPPORTED - Initial operating cycles represent healthy fleet baseline",
            "fault_classification": "PARTIALLY_SUPPORTED - Multi-fault operating conditions in FD002/FD004",
            "fault_onset_detection": "DIRECTLY_SUPPORTED - Inflection point where sensor drift begins",
            "fault_progression": "DIRECTLY_SUPPORTED - Monotonic exponential sensor degradation curves",
            "rul_estimation": "DIRECTLY_SUPPORTED - Gold standard benchmark for RUL prognostic models",
            "mission_reliability": "METHODOLOGICALLY_SUPPORTED - Demonstrates RUL hazard rate integration",
        },
    },
    "root_engine_dataset": {
        "label_source": "scenario and fault_type columns in engine_dataset.csv",
        "label_type": "CALIBRATED_1HZ_MISSION_SCENARIOS",
        "has_exact_onset_timestamp": True,
        "is_run_to_failure": False,
        "class_balance_notes": "Evenly split: 1,510 seconds per scenario (normal, misfire, high vib, low oil, overheat).",
        "feasibility": {
            "anomaly_detection": "DIRECTLY_SUPPORTED - 1,510 seconds of pristine Austro AE330 nominal loiter",
            "fault_classification": "DIRECTLY_SUPPORTED - 5 distinct aero-piston fault categories",
            "fault_onset_detection": "DIRECTLY_SUPPORTED - Injected at exactly t = 600 seconds",
            "fault_progression": "DIRECTLY_SUPPORTED - Progressive thermal and pressure drift from t=600 to 1510",
            "rul_estimation": "PARTIALLY_SUPPORTED - Critical threshold exceedance time can be extrapolated",
            "mission_reliability": "DIRECTLY_SUPPORTED - Full MALE UAV mission phases (taxi, climb, cruise, loiter)",
        },
    },
}


class LabelAuditor:
    """Audits target labels and prediction capabilities."""

    @staticmethod
    def get_audit(dataset_id: str) -> Dict[str, Any]:
        """Returns label quality and prediction feasibility profile for dataset."""
        return PREDICTION_CAPABILITY_AUDIT.get(dataset_id, {
            "label_source": "UNKNOWN",
            "label_type": "UNKNOWN",
            "has_exact_onset_timestamp": False,
            "is_run_to_failure": False,
            "class_balance_notes": "Unverified",
            "feasibility": {
                "anomaly_detection": "UNVERIFIED",
                "fault_classification": "UNVERIFIED",
                "fault_onset_detection": "UNVERIFIED",
                "fault_progression": "UNVERIFIED",
                "rul_estimation": "UNVERIFIED",
                "mission_reliability": "UNVERIFIED",
            },
        })
