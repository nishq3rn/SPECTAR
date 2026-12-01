"""
PROJECT SPECTAR - Diagnostic Evidence Collector
Ingests inputs from Telemetry Quality (Phase 8), Physics Digital Twin (Phase 7),
and ML Models (Phase 6) to construct unified DiagnosticEvidenceItem streams.
"""

from typing import Dict, List, Optional, Any
import logging
from .evidence_schema import (
    DiagnosticEvidenceItem,
    EvidenceSourceType,
    EvidencePolarity,
)
from .evidence_provenance import ProvenanceBuilder
from telemetry.quality.sensor_quality import ChannelQualityReport, QualityStatus
from physics.engine.engine_state import EngineOutputs, EngineState
from ml.models.base_model import PredictionOutput

logger = logging.getLogger("spectar.diagnostics.collector")


class EvidenceCollector:
    """Extracts atomic diagnostic evidence items from disparate subsystems."""

    def __init__(self):
        # Physical residual thresholds for evidence generation
        self.residual_thresholds = {
            "coolant_temperature_c": {"threshold": 6.0, "fault": "FAULT_RAD_FOULING", "polarity": EvidencePolarity.SUPPORTING},
            "oil_temperature_c": {"threshold": 8.0, "fault": "FAULT_OIL_OVERHEAT", "polarity": EvidencePolarity.SUPPORTING},
            "oil_pressure_bar": {"threshold": -0.60, "fault": "FAULT_OIL_PRESS_LOSS", "polarity": EvidencePolarity.SUPPORTING},
            "manifold_pressure_bar": {"threshold": -0.20, "fault": "FAULT_INTAKE_RESTRICTION", "polarity": EvidencePolarity.SUPPORTING},
            "fuel_flow_lph": {"threshold": 1.50, "fault": "FAULT_INJECTOR_COKING", "polarity": EvidencePolarity.SUPPORTING},
        }

    def collect_from_sensor_quality(
        self,
        quality_reports: Dict[str, ChannelQualityReport],
        timestamp: float,
        domain: str = "AERO_PISTON",
    ) -> List[DiagnosticEvidenceItem]:
        """Gathers evidence of sensor dropouts, spikes, stuck values, and calibration bias."""
        items: List[DiagnosticEvidenceItem] = []
        for channel, report in quality_reports.items():
            sens_id = getattr(report, "sensor_id", f"SENS_{channel.upper()}")
            val = report.observed_value if report.observed_value is not None else 0.0
            reason = report.anomaly_reason or report.status.value

            if report.status in (QualityStatus.OUT_OF_BOUNDS, QualityStatus.STUCK_VALUE, QualityStatus.MISSING):
                prov = ProvenanceBuilder.from_sensor_quality(
                    sensor_id=sens_id,
                    channel=channel,
                    raw_value=val,
                    timestamp=timestamp,
                    domain=domain,
                )
                items.append(
                    DiagnosticEvidenceItem.create(
                        target_fault="FAULT_SENSOR_DROPOUT_OR_STUCK",
                        source_type=EvidenceSourceType.SENSOR_QUALITY,
                        polarity=EvidencePolarity.SUPPORTING,
                        confidence=0.95,
                        weight=0.35,
                        description=(
                            f"Channel {channel} reported quality status {report.status.value}: {reason}"
                        ),
                        provenance=prov,
                    )
                )
            elif report.status in (QualityStatus.SUSPECT_SPIKE, QualityStatus.EXCESSIVE_NOISE):
                prov = ProvenanceBuilder.from_sensor_quality(
                    sensor_id=sens_id,
                    channel=channel,
                    raw_value=val,
                    timestamp=timestamp,
                    domain=domain,
                )
                items.append(
                    DiagnosticEvidenceItem.create(
                        target_fault="FAULT_SENSOR_DRIFT",
                        source_type=EvidenceSourceType.SENSOR_QUALITY,
                        polarity=EvidencePolarity.SUPPORTING,
                        confidence=0.60,
                        weight=0.20,
                        description=f"Suspect transient spike or high rate of change on channel {channel}.",
                        provenance=prov,
                    )
                )
        return items

    def collect_from_physics_twin(
        self,
        twin_outputs: EngineOutputs,
        domain: str = "AERO_PISTON",
    ) -> List[DiagnosticEvidenceItem]:
        """Gathers evidence from physics observer residuals and thermodynamic discrepancies."""
        items: List[DiagnosticEvidenceItem] = []
        ts = twin_outputs.timestamp_s
        residuals = twin_outputs.residuals or {}
        z_scores = twin_outputs.normalized_z_residuals or {}
        state_dict = twin_outputs.state.to_dict()

        for var, rule in self.residual_thresholds.items():
            if var not in residuals:
                continue
            res = residuals[var]
            z = z_scores.get(var, 0.0)
            thresh = rule["threshold"]

            # Check if residual breaches threshold (positive or negative)
            is_breach = False
            if thresh > 0 and res > thresh:
                is_breach = True
            elif thresh < 0 and res < thresh:
                is_breach = True

            if is_breach:
                # Scale confidence by z-score (2.0 sigma -> 0.60, 4.0 sigma -> 0.95)
                conf = min(0.98, max(0.50, abs(z) / 4.0))
                obs_val = state_dict.get(var, 0.0)
                exp_val = obs_val - res

                prov = ProvenanceBuilder.from_physics_residual(
                    variable_name=var,
                    observed_value=obs_val,
                    expected_value=exp_val,
                    residual=res,
                    z_score=z,
                    timestamp=ts,
                    domain=domain,
                )
                items.append(
                    DiagnosticEvidenceItem.create(
                        target_fault=rule["fault"],
                        source_type=EvidenceSourceType.PHYSICS_RESIDUAL,
                        polarity=rule["polarity"],
                        confidence=conf,
                        weight=0.40,
                        description=(
                            f"Physics residual breach on {var}: observed={obs_val:.2f}, "
                            f"expected={exp_val:.2f}, residual={res:.2f} (z-score={z:.2f})."
                        ),
                        provenance=prov,
                    )
                )
            else:
                # If residual is close to zero, it is CONFLICTING evidence against that fault!
                if abs(z) < 1.0:
                    obs_val = state_dict.get(var, 0.0)
                    exp_val = obs_val - res
                    prov = ProvenanceBuilder.from_physics_residual(
                        variable_name=var,
                        observed_value=obs_val,
                        expected_value=exp_val,
                        residual=res,
                        z_score=z,
                        timestamp=ts,
                        domain=domain,
                    )
                    items.append(
                        DiagnosticEvidenceItem.create(
                            target_fault=rule["fault"],
                            source_type=EvidenceSourceType.PHYSICS_RESIDUAL,
                            polarity=EvidencePolarity.CONFLICTING,
                            confidence=0.75,
                            weight=0.25,
                            description=f"Physics residual normal on {var} (z-score={z:.2f}), contradicts fault.",
                            provenance=prov,
                        )
                    )

        # Check special physical limit: Oil delivery ratio collapse
        oil_p = state_dict.get("oil_pressure_bar", 3.0)
        rpm = state_dict.get("engine_speed_rpm", 2000.0)
        if rpm > 1200.0:
            delivery_ratio = oil_p / (rpm / 1000.0)
            if delivery_ratio < 2.0:  # Below minimum hydrodynamic film threshold
                prov = ProvenanceBuilder.from_physics_residual(
                    variable_name="oil_delivery_ratio",
                    observed_value=delivery_ratio,
                    expected_value=2.80,
                    residual=delivery_ratio - 2.80,
                    z_score=-3.5,
                    timestamp=ts,
                    domain=domain,
                )
                items.append(
                    DiagnosticEvidenceItem.create(
                        target_fault="FAULT_OIL_PRESS_LOSS",
                        source_type=EvidenceSourceType.PHYSICS_RESIDUAL,
                        polarity=EvidencePolarity.SUPPORTING,
                        confidence=0.96,
                        weight=0.45,
                        description=(
                            f"Critical oil delivery index collapse: {delivery_ratio:.2f} bar/kRPM "
                            f"(limit: >= 2.0 bar/kRPM at {rpm:.0f} RPM)."
                        ),
                        provenance=prov,
                    )
                )

        return items

    def collect_from_ai_predictions(
        self,
        predictions: Dict[str, PredictionOutput],
        features: Dict[str, float],
        timestamp: float,
        domain: str = "AERO_PISTON",
    ) -> List[DiagnosticEvidenceItem]:
        """Gathers evidence from ML anomaly detection and fault classification models."""
        items: List[DiagnosticEvidenceItem] = []

        # Fault Classifier
        if "FAULT_CLASSIFICATION" in predictions:
            pred = predictions["FAULT_CLASSIFICATION"]
            predicted_class = getattr(pred, "predicted_class", None) or str(pred.prediction)
            probs = getattr(pred, "probabilities", None) or getattr(pred, "scores", {}) or {}
            conf = getattr(pred, "confidence", None)
            if conf is None:
                if probs and predicted_class in probs:
                    conf = float(probs[predicted_class])
                elif probs and "confidence" in probs:
                    conf = float(probs["confidence"])
                elif probs:
                    conf = float(max(probs.values()))
                else:
                    conf = 0.85

            # Map predicted class to taxonomy fault codes
            class_to_fault_map = {
                "INTAKE_RESTRICTION": "FAULT_INTAKE_RESTRICTION",
                "INJECTOR_COKING": "FAULT_INJECTOR_COKING",
                "RADIATOR_FOULING": "FAULT_RAD_FOULING",
                "OIL_PRESSURE_LOSS": "FAULT_OIL_PRESS_LOSS",
                "PROPELLER_GOVERNOR_HUNTING": "FAULT_GOVERNOR_HUNTING",
                "SENSOR_MEASUREMENT_FAULT": "FAULT_SENSOR_DRIFT",
                "FAULT_INTAKE_RESTRICTION": "FAULT_INTAKE_RESTRICTION",
                "FAULT_INJECTOR_COKING": "FAULT_INJECTOR_COKING",
                "FAULT_RAD_FOULING": "FAULT_RAD_FOULING",
                "FAULT_OIL_PRESS_LOSS": "FAULT_OIL_PRESS_LOSS",
                "FAULT_GOVERNOR_HUNTING": "FAULT_GOVERNOR_HUNTING",
                "FAULT_SENSOR_DRIFT": "FAULT_SENSOR_DRIFT",
            }

            if predicted_class in class_to_fault_map:
                target_fault = class_to_fault_map[predicted_class]
                prov = ProvenanceBuilder.from_ai_model(
                    model_id=pred.model_id,
                    model_version=pred.model_version,
                    task_id="FAULT_CLASSIFICATION",
                    feature_vector=features,
                    prediction_confidence=conf,
                    timestamp=timestamp,
                    domain=domain,
                )
                items.append(
                    DiagnosticEvidenceItem.create(
                        target_fault=target_fault,
                        source_type=EvidenceSourceType.AI_FAULT_CLASSIFIER,
                        polarity=EvidencePolarity.SUPPORTING,
                        confidence=conf,
                        weight=0.25,
                        description=(
                            f"AI Fault Classifier ({pred.model_id}) predicted {predicted_class} "
                            f"with confidence {conf:.1%}."
                        ),
                        provenance=prov,
                    )
                )

        # Anomaly Detector
        if "ANOMALY_DETECTION" in predictions:
            pred = predictions["ANOMALY_DETECTION"]
            is_anomaly = getattr(pred, "is_anomaly", None)
            if is_anomaly is None:
                is_anomaly = bool(pred.prediction == 1 or pred.prediction is True or (pred.anomaly_score is not None and pred.anomaly_score > 0.5))

            if is_anomaly:
                conf = getattr(pred, "confidence", None)
                if conf is None:
                    scores = getattr(pred, "scores", {}) or {}
                    if scores:
                        conf = float(max(scores.values()))
                    else:
                        conf = 0.80
                score = pred.anomaly_score if pred.anomaly_score is not None else 0.70
                prov = ProvenanceBuilder.from_ai_model(
                    model_id=pred.model_id,
                    model_version=pred.model_version,
                    task_id="ANOMALY_DETECTION",
                    feature_vector=features,
                    prediction_confidence=conf,
                    timestamp=timestamp,
                    domain=domain,
                )
                items.append(
                    DiagnosticEvidenceItem.create(
                        target_fault="GENERAL_ANOMALY",
                        source_type=EvidenceSourceType.AI_ANOMALY_DETECTOR,
                        polarity=EvidencePolarity.SUPPORTING,
                        confidence=conf,
                        weight=0.15,
                        description=(
                            f"AI Anomaly Detector ({pred.model_id}) flagged out-of-family behavior "
                            f"(anomaly score: {score:.3f})."
                        ),
                        provenance=prov,
                    )
                )

        return items


default_evidence_collector = EvidenceCollector()
