"""
PROJECT SPECTAR - Mission Reliability & Operational Risk API Endpoints
Version 1 REST API for mission profile management, real-time risk assessment,
power margins, fuel endurance, and report generation.
"""

from fastapi import APIRouter, HTTPException, Query, Body, status
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field

from mission_reliability.services.mission_service import default_mission_service
from mission_reliability.profiles.mission_profile import MissionProfile
from mission_reliability.profiles.mission_segment import MissionSegmentType, SegmentRequirements
from mission_reliability.profiles.profile_validator import default_profile_validator
from mission_reliability.fuel.fuel_consumption import default_fuel_integrator
from mission_reliability.fuel.endurance_estimator import default_endurance_estimator
from mission_reliability.performance.power_margin import default_power_margin_calculator
from mission_reliability.scenarios.scenario_manager import default_scenario_manager
from mission_reliability.scenarios.scenario_comparator import default_scenario_comparator
from diagnostics.services.health_service import default_health_service
from diagnostics.services.diagnostic_service import default_diagnostic_service

router = APIRouter(prefix="/mission", tags=["mission"])


class AssessMissionRequest(BaseModel):
    mission_id: str = Field(default="MALE_UAV_PATROL_01")
    engine_id: str = Field(default="AE330_TEST_01")
    timestamp: float = Field(default=0.0)
    current_fuel_flow_lph: float = Field(default=0.0)
    total_fuel_consumed_l: float = Field(default=0.0)
    degraded_sensors: Optional[List[str]] = None
    dataset_domain: str = Field(default="AERO_PISTON")


class FuelAnalysisRequest(BaseModel):
    flow_rates_lph: List[float] = Field(default_factory=list)
    time_points_s: List[float] = Field(default_factory=list)
    fuel_capacity_l: Optional[float] = None
    initial_fuel_l: Optional[float] = None
    burn_rate_lph: Optional[float] = None
    reserve_allowance_l: float = Field(default=15.0)


class PowerMarginRequest(BaseModel):
    required_power_kw: float = Field(default=85.0)
    altitude_m: float = Field(default=2000.0)
    ambient_temp_c: float = Field(default=15.0)
    power_derating_fraction: float = Field(default=0.0)


class ScenarioCompareRequest(BaseModel):
    mission_id: str = Field(default="MALE_UAV_PATROL_01")
    scenario_ids: List[str] = Field(default_factory=lambda: ["BASELINE_HEALTHY", "MODERATE_THERMAL_DEGRADATION", "OIL_PRESSURE_EMERGENCY"])


@router.get("/profiles")
async def list_mission_profiles():
    """Lists all available mission profiles configured in the system."""
    profiles = default_mission_service.list_profiles()
    return {
        "status": "SUCCESS",
        "count": len(profiles),
        "profiles": profiles,
    }


@router.get("/profiles/{mission_id}")
async def get_mission_profile(mission_id: str):
    """Retrieves full specification for a given mission profile ID."""
    profile = default_mission_service.get_profile(mission_id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mission profile '{mission_id}' not found.",
        )
    return {
        "status": "SUCCESS",
        "mission_id": mission_id,
        "profile": profile.to_dict(),
    }


@router.post("/profiles", status_code=status.HTTP_201_CREATED)
async def create_mission_profile(profile_data: Dict[str, Any] = Body(...)):
    """Registers and stores a new or updated mission profile."""
    validation = default_profile_validator.validate_dict(profile_data)
    if not validation.is_valid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "Mission profile schema validation failed.",
                "errors": validation.errors,
                "warnings": validation.warnings,
            },
        )
    profile = MissionProfile.from_dict(profile_data)
    default_mission_service.register_profile(profile)
    return {
        "status": "SUCCESS",
        "mission_id": profile.mission_id,
        "message": f"Mission profile '{profile.mission_id}' successfully registered.",
        "warnings": validation.warnings,
    }


@router.post("/assess")
async def assess_mission(req: AssessMissionRequest):
    """
    Evaluates mission feasibility, operational risk, segment power margins,
    and uncertainty bounds against current engine health and diagnostics.
    """
    degraded_set = set(req.degraded_sensors) if req.degraded_sensors else None
    result = default_mission_service.assess_mission(
        mission_id=req.mission_id,
        engine_id=req.engine_id,
        timestamp=req.timestamp,
        current_fuel_flow_lph=req.current_fuel_flow_lph,
        total_fuel_consumed_l=req.total_fuel_consumed_l,
        degraded_sensors=degraded_set,
        dataset_domain=req.dataset_domain,
    )
    return {
        "status": "SUCCESS",
        "assessment": result.to_dict(),
    }


@router.get("/latest")
async def get_latest_mission_assessment(
    mission_id: str = Query(default="MALE_UAV_PATROL_01"),
    engine_id: str = Query(default="AE330_TEST_01"),
):
    """Retrieves the most recent mission assessment for a given mission."""
    assessment = default_mission_service.get_latest_assessment(mission_id)
    if not assessment:
        # Compute on demand
        assessment = default_mission_service.assess_mission(
            mission_id=mission_id,
            engine_id=engine_id,
        )
    return {
        "status": "SUCCESS",
        "mission_id": mission_id,
        "assessment": assessment.to_dict(),
    }


@router.get("/risk-contributors")
async def get_risk_contributors(
    mission_id: str = Query(default="MALE_UAV_PATROL_01"),
    engine_id: str = Query(default="AE330_TEST_01"),
):
    """Returns active risk contributors and operational constraints for the mission."""
    assessment = default_mission_service.get_latest_assessment(mission_id)
    if not assessment:
        assessment = default_mission_service.assess_mission(mission_id=mission_id, engine_id=engine_id)
    
    return {
        "status": "SUCCESS",
        "mission_id": mission_id,
        "risk_category": assessment.risk_assessment.category.value,
        "composite_risk_score": assessment.risk_assessment.composite_score,
        "contributors": [c.to_dict() for c in assessment.risk_assessment.contributors],
        "operational_constraints": assessment.operational_constraints,
    }


@router.post("/fuel-analysis")
async def analyze_fuel_and_endurance(req: FuelAnalysisRequest):
    """
    Computes numerical fuel consumption integration and remaining endurance estimates.
    """
    integration_result = None
    if req.time_points_s and req.flow_rates_lph:
        if len(req.time_points_s) == len(req.flow_rates_lph):
            integration_result = default_fuel_integrator.integrate_time_series(
                time_points_s=req.time_points_s,
                flow_rates_lph=req.flow_rates_lph,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="time_points_s and flow_rates_lph must have identical lengths.",
            )

    endurance_result = None
    if req.initial_fuel_l is not None and req.burn_rate_lph is not None:
        endurance_result = default_endurance_estimator.estimate_endurance(
            current_fuel_quantity_l=req.initial_fuel_l,
            current_fuel_flow_lph=req.burn_rate_lph,
            fuel_capacity_l=req.fuel_capacity_l,
            reserve_allowance_l=req.reserve_allowance_l,
        )

    return {
        "status": "SUCCESS",
        "fuel_integration": integration_result,
        "endurance_estimate": endurance_result.to_dict() if endurance_result else None,
    }


@router.post("/power-margin")
async def compute_power_margin(req: PowerMarginRequest):
    """
    Computes absolute and relative engine power margins accounting for altitude,
    ambient temperature lapse, and health derating.
    """
    result = default_power_margin_calculator.calculate_margin(
        required_power_kw=req.required_power_kw,
        altitude_m=req.altitude_m,
        ambient_temp_c=req.ambient_temp_c,
        power_derating_fraction=req.power_derating_fraction,
    )
    return {
        "status": "SUCCESS",
        "power_margin": result.to_dict(),
    }


@router.post("/scenarios/compare")
async def compare_mission_scenarios(req: ScenarioCompareRequest):
    """
    Runs multi-scenario comparative evaluation across baseline, thermal deviation,
    oil emergency, and sensor starvation scenarios.
    """
    profile = default_mission_service.get_profile(req.mission_id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mission profile '{req.mission_id}' not found.",
        )

    scenarios = []
    for sc_id in req.scenario_ids:
        sc = default_scenario_manager.get_scenario(sc_id)
        if sc:
            scenarios.append(sc)
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Scenario '{sc_id}' not found in scenario catalog.",
            )

    comparison = default_scenario_comparator.compare_scenarios(profile=profile, scenarios=scenarios)
    return {
        "status": "SUCCESS",
        "mission_id": req.mission_id,
        "comparison": comparison,
    }


@router.get("/report/{mission_id}")
async def generate_mission_report(
    mission_id: str,
    engine_id: str = Query(default="AE330_TEST_01"),
):
    """
    Generates a structured, 6-section Mission Health & Operational Assessment Report.
    """
    report = default_mission_service.generate_report(mission_id=mission_id, engine_id=engine_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unable to generate report for mission profile '{mission_id}'.",
        )
    return {
        "status": "SUCCESS",
        "mission_id": mission_id,
        "report": report.to_dict(),
    }
