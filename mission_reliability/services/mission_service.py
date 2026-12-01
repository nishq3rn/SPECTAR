"""
PROJECT SPECTAR - Unified Mission Service
High-level service interface for mission profile management, real-time assessment,
scenario evaluation, and report generation.
"""

from typing import Dict, List, Optional, Any, Set
import logging
from pathlib import Path
import os
import glob
import sqlite3
import json

from backend.app.config.settings import settings
from mission_reliability.profiles.mission_profile import MissionProfile
from mission_reliability.profiles.profile_validator import ProfileValidator, default_profile_validator
from mission_reliability.assessment.mission_assessor import MissionAssessor, default_mission_assessor, MissionAssessmentResult
from mission_reliability.reports.report_generator import MissionReportGenerator, default_report_generator, MissionReport
from mission_reliability.scenarios.scenario_manager import ScenarioManager, default_scenario_manager, MissionScenario
from mission_reliability.scenarios.scenario_comparator import ScenarioComparator, default_scenario_comparator
from diagnostics.services.health_service import default_health_service
from diagnostics.services.diagnostic_service import default_diagnostic_service

logger = logging.getLogger("spectar.mission.service")


class MissionService:
    """Master service for Phase 10 Mission Reliability & Operational Risk Analysis."""

    def __init__(
        self,
        assessor: Optional[MissionAssessor] = None,
        report_generator: Optional[MissionReportGenerator] = None,
        scenario_manager: Optional[ScenarioManager] = None,
        scenario_comparator: Optional[ScenarioComparator] = None,
        db_path: Optional[str] = None,
    ):
        self.assessor = assessor or default_mission_assessor
        self.report_generator = report_generator or default_report_generator
        self.scenario_manager = scenario_manager or default_scenario_manager
        self.scenario_comparator = scenario_comparator or default_scenario_comparator
        self.db_path = db_path or settings.SPECTAR_SQLITE_PATH
        self.profiles: Dict[str, MissionProfile] = {}
        self.latest_assessments: Dict[str, MissionAssessmentResult] = {}
        self._ensure_tables()
        self._load_packaged_profiles()

    def _ensure_tables(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            # Mission Profiles
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS mission_profiles (
                    mission_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    platform_id TEXT NOT NULL,
                    engine_config_id TEXT NOT NULL,
                    version TEXT NOT NULL,
                    fuel_capacity_l REAL,
                    cruise_speed_kmh REAL,
                    total_duration_s REAL NOT NULL,
                    profile_json TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            # Mission Assessments
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS mission_assessments (
                    assessment_id TEXT PRIMARY KEY,
                    mission_id TEXT NOT NULL,
                    engine_id TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    state TEXT NOT NULL,
                    state_rationale TEXT NOT NULL,
                    risk_category TEXT NOT NULL,
                    power_margin_kw REAL,
                    assessment_json TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_mission_ass_ts ON mission_assessments(mission_id, timestamp);")

    def _load_packaged_profiles(self):
        profile_dirs = ["configs/mission_profiles"]
        for p_dir in profile_dirs:
            if not os.path.exists(p_dir):
                continue
            for f_path in glob.glob(os.path.join(p_dir, "*.yaml")):
                try:
                    prof = MissionProfile.load_from_yaml(f_path)
                    self.register_profile(prof)
                except Exception as e:
                    logger.warning(f"Failed to load mission profile from {f_path}: {e}")

    def register_profile(self, profile: MissionProfile):
        self.profiles[profile.mission_id] = profile
        if profile.mission_id == "MISSION_PATROL_001":
            self.profiles["MALE_UAV_PATROL_01"] = profile
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO mission_profiles (
                    mission_id, name, platform_id, engine_config_id, version,
                    fuel_capacity_l, cruise_speed_kmh, total_duration_s, profile_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile.mission_id,
                    profile.name,
                    profile.platform_id,
                    profile.engine_config_id,
                    profile.version,
                    profile.fuel_capacity_l,
                    profile.cruise_speed_kmh,
                    profile.total_planned_duration_s,
                    json.dumps(profile.to_dict()),
                ),
            )

    def get_profile(self, mission_id: str) -> Optional[MissionProfile]:
        if mission_id in self.profiles:
            return self.profiles[mission_id]

        if mission_id == "MALE_UAV_PATROL_01" and "MISSION_PATROL_001" in self.profiles:
            return self.profiles["MISSION_PATROL_001"]
        elif mission_id == "MISSION_PATROL_001" and "MALE_UAV_PATROL_01" in self.profiles:
            return self.profiles["MALE_UAV_PATROL_01"]

        # Check database
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT profile_json FROM mission_profiles WHERE mission_id = ?", (mission_id,))
            row = cursor.fetchone()
            if row:
                prof = MissionProfile.from_dict(json.loads(row["profile_json"]))
                self.profiles[mission_id] = prof
                return prof
        return None

    def list_profiles(self) -> List[Dict[str, Any]]:
        return [p.to_dict() for p in self.profiles.values()]

    def assess_mission(
        self,
        mission_id: str,
        engine_id: str = "AE330_TEST_01",
        timestamp: float = 0.0,
        current_fuel_flow_lph: float = 0.0,
        total_fuel_consumed_l: float = 0.0,
        degraded_sensors: Optional[Set[str]] = None,
        dataset_domain: str = "AERO_PISTON",
    ) -> MissionAssessmentResult:
        profile = self.get_profile(mission_id)
        if not profile:
            # Create a fallback placeholder profile
            profile = MissionProfile(
                mission_id=mission_id,
                name=f"Profile {mission_id}",
                platform_id="MALE_UAV_GENERIC",
                engine_config_id="CONFIG_AE330_BASELINE",
                version="1.0.0",
                segments=[],
            )

        # Retrieve Phase 9 health and diagnostic states
        health_assessment = default_health_service.get_latest_assessment(engine_id)
        active_hyps = default_diagnostic_service.get_active_hypotheses()

        result = self.assessor.assess_mission(
            profile=profile,
            engine_id=engine_id,
            timestamp=timestamp,
            health_assessment=health_assessment,
            active_hypotheses=active_hyps,
            current_fuel_flow_lph=current_fuel_flow_lph,
            total_fuel_consumed_l=total_fuel_consumed_l,
            degraded_sensors=degraded_sensors,
            dataset_domain=dataset_domain,
        )

        self.latest_assessments[mission_id] = result

        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO mission_assessments (
                    assessment_id, mission_id, engine_id, timestamp, state,
                    state_rationale, risk_category, power_margin_kw, assessment_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.assessment_id,
                    result.mission_id,
                    result.engine_id,
                    result.timestamp,
                    result.state.value,
                    result.state_rationale,
                    result.risk_assessment.category.value,
                    result.power_margin_summary.get("minimum_margin_kw"),
                    json.dumps(result.to_dict()),
                ),
            )

        return result

    def get_latest_assessment(self, mission_id: str) -> Optional[MissionAssessmentResult]:
        return self.latest_assessments.get(mission_id)

    def generate_report(self, mission_id: str, engine_id: str = "AE330_TEST_01") -> Optional[MissionReport]:
        profile = self.get_profile(mission_id)
        if not profile:
            return None

        assessment = self.get_latest_assessment(mission_id)
        if not assessment:
            assessment = self.assess_mission(mission_id=mission_id, engine_id=engine_id)

        health_assessment = default_health_service.get_latest_assessment(engine_id)
        return self.report_generator.generate_report(
            assessment=assessment,
            profile=profile,
            health_assessment=health_assessment,
        )


default_mission_service = MissionService()
