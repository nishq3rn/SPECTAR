"""
PROJECT SPECTAR - Diagnostics & Engine Health API Endpoints
Version 1 REST API for intelligent fault diagnosis, health assessment, and evidence exploration.
"""

from fastapi import APIRouter, HTTPException, Query, Body
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field

from diagnostics.services.diagnostic_service import default_diagnostic_service
from diagnostics.services.health_service import default_health_service
from diagnostics.taxonomy.fault_registry import default_fault_registry
from physics.engine.engine_state import EngineOutputs, EngineState

router = APIRouter(prefix="/diagnostics", tags=["diagnostics"])


class EvaluateDiagnosticRequest(BaseModel):
    engine_id: str = Field(default="AE330_TEST_01")
    timestamp: float = Field(default=0.0)
    domain: str = Field(default="AERO_PISTON")
    observed_values: Dict[str, float] = Field(default_factory=dict)
    ground_truth_faults: Optional[List[str]] = None


@router.get("/latest")
async def get_latest_diagnostics(engine_id: str = Query(default="AE330_TEST_01")):
    """Returns the latest engine health assessment, active hypotheses, and alerts."""
    assessment = default_health_service.get_latest_assessment(engine_id)
    active_hyps = default_diagnostic_service.get_active_hypotheses()
    active_alerts = default_diagnostic_service.get_active_alerts()

    if not assessment:
        # Check database fallback
        db_assessment = default_health_service.history_repo.get_latest_assessment(engine_id)
        if not db_assessment:
            return {
                "status": "NO_ASSESSMENT_DATA",
                "engine_id": engine_id,
                "message": "No real-time diagnostic assessments recorded yet for this engine.",
                "active_hypotheses": [],
                "active_alerts": [],
            }
        return {
            "status": "SUCCESS",
            "engine_id": engine_id,
            "assessment": db_assessment,
            "active_hypotheses": [h.to_dict() for h in active_hyps],
            "active_alerts": [a.to_dict() for a in active_alerts],
        }

    return {
        "status": "SUCCESS",
        "engine_id": engine_id,
        "assessment": assessment.to_dict(),
        "active_hypotheses": [h.to_dict() for h in active_hyps],
        "active_alerts": [a.to_dict() for a in active_alerts],
    }


@router.get("/history")
async def get_diagnostic_history(
    engine_id: str = Query(default="AE330_TEST_01"),
    limit: int = Query(default=100, ge=1, le=1000),
):
    """Returns historical health index trajectory and subsystem trend."""
    history = default_health_service.get_history(engine_id=engine_id, limit=limit)
    return {
        "status": "SUCCESS",
        "engine_id": engine_id,
        "record_count": len(history),
        "history": history,
    }


@router.get("/hypotheses")
async def get_fault_hypotheses(engine_id: str = Query(default="AE330_TEST_01")):
    """Returns all active diagnostic fault hypotheses."""
    active = default_diagnostic_service.get_active_hypotheses()
    if not active:
        # Fallback to database
        db_hyps = default_health_service.history_repo.get_active_hypotheses(engine_id)
        return {
            "status": "SUCCESS",
            "engine_id": engine_id,
            "active_hypotheses_count": len(db_hyps),
            "hypotheses": db_hyps,
        }
    return {
        "status": "SUCCESS",
        "engine_id": engine_id,
        "active_hypotheses_count": len(active),
        "hypotheses": [h.to_dict() for h in active],
    }


@router.get("/alerts")
async def get_diagnostic_alerts():
    """Returns all open diagnostic alerts."""
    alerts = default_diagnostic_service.get_active_alerts()
    return {
        "status": "SUCCESS",
        "alert_count": len(alerts),
        "alerts": [a.to_dict() for a in alerts],
    }


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(alert_id: str):
    """Acknowledges an active diagnostic alert."""
    success = default_diagnostic_service.alert_mgr.acknowledge_alert(alert_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Alert ID {alert_id} not found.")
    return {"status": "SUCCESS", "alert_id": alert_id, "action": "ACKNOWLEDGED"}


@router.get("/taxonomy")
async def get_fault_taxonomy():
    """Returns the verified aero-piston fault taxonomy directory."""
    faults = default_fault_registry.list_all()
    return {
        "status": "SUCCESS",
        "total_fault_modes": len(faults),
        "taxonomy": [f.to_dict() for f in faults],
    }


@router.get("/explain/{engine_id}")
async def explain_health(engine_id: str):
    """Generates an explainable narrative of the latest engine health assessment."""
    explanation = default_health_service.explain_latest_assessment(engine_id)
    if not explanation:
        raise HTTPException(
            status_code=404, detail=f"No assessment found to explain for engine {engine_id}."
        )
    return {"status": "SUCCESS", "explanation": explanation}


@router.post("/evaluate")
async def evaluate_diagnostics(payload: EvaluateDiagnosticRequest):
    """On-demand diagnostic evaluation for a provided observation state."""
    # Synthesize twin outputs
    state = EngineState.create_ground_idle(timestamp_s=payload.timestamp)
    # Apply observed overrides
    for k, v in payload.observed_values.items():
        if hasattr(state, k):
            setattr(state, k, v)

    # Compute physical innovation residuals and normalized z-scores
    nominal_baselines = {
        "coolant_temperature_c": (80.0, 2.5),
        "oil_pressure_bar": (2.65, 0.35),
        "oil_temperature_c": (85.0, 3.0),
        "cylinder_head_temperature_c": (135.0, 4.0),
        "manifold_pressure_bar": (1.25, 0.05),
        "engine_speed_rpm": (2100.0, 50.0),
        "fuel_mass_flow_kgh": (22.0, 1.2),
        "rail_pressure_bar": (1450.0, 25.0),
        "vibration_rms_g": (1.50, 0.20),
    }

    residuals = {}
    z_scores = {}
    for param, val in payload.observed_values.items():
        if param in nominal_baselines:
            base_mean, base_std = nominal_baselines[param]
            diff = float(val) - base_mean
            residuals[param] = diff
            z_scores[param] = diff / (base_std if base_std > 0 else 1.0)

    twin_outputs = EngineOutputs(
        timestamp_s=payload.timestamp,
        state=state,
        residuals=residuals,
        normalized_z_residuals=z_scores,
    )

    diag_result = default_diagnostic_service.evaluate_frame(
        engine_id=payload.engine_id,
        timestamp=payload.timestamp,
        twin_outputs=twin_outputs,
        features=payload.observed_values,
        dataset_domain=payload.domain,
        ground_truth_faults=payload.ground_truth_faults,
    )

    assessment = default_health_service.assess_and_record(
        engine_id=payload.engine_id,
        timestamp=payload.timestamp,
        twin_outputs=twin_outputs,
        active_hypotheses=default_diagnostic_service.get_active_hypotheses(),
        dataset_domain=payload.domain,
    )

    return {
        "status": "SUCCESS",
        "diagnostic_cycle": diag_result,
        "health_assessment": assessment.to_dict(),
    }
