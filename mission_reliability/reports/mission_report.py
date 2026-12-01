"""
PROJECT SPECTAR - Mission Reliability Report Data Contract
Structured schema for exportable, auditable mission reliability reports.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import time


@dataclass
class MissionReport:
    """Comprehensive, auditable mission reliability and operational risk report."""
    report_id: str
    generated_at: str
    mission_info: Dict[str, Any]
    engine_health_summary: Dict[str, Any]
    mission_relevant_analysis: Dict[str, Any]
    risk_contributors: List[Dict[str, Any]]
    reliability_analysis: Dict[str, Any]
    final_assessment: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "report_id": self.report_id,
            "generated_at": self.generated_at,
            "mission_info": self.mission_info,
            "engine_health_summary": self.engine_health_summary,
            "mission_relevant_analysis": self.mission_relevant_analysis,
            "risk_contributors": self.risk_contributors,
            "reliability_analysis": self.reliability_analysis,
            "final_assessment": self.final_assessment,
        }

    def to_markdown(self) -> str:
        lines = [
            f"# PROJECT SPECTAR — MISSION HEALTH & RELIABILITY REPORT",
            f"**Report ID:** `{self.report_id}`  ",
            f"**Generated:** {self.generated_at}  ",
            f"**Mission ID:** `{self.mission_info.get('mission_id', 'UNKNOWN')}`  ",
            f"**Platform:** `{self.mission_info.get('platform_id', 'UNKNOWN')}`  ",
            f"**Engine Configuration:** `{self.mission_info.get('engine_config_id', 'UNKNOWN')}`  ",
            "",
            "---",
            "",
            "## 1. Executive Assessment State",
            f"- **State:** `{self.final_assessment.get('assessment_state', 'UNKNOWN')}`",
            f"- **Rationale:** {self.final_assessment.get('state_rationale', 'N/A')}",
            f"- **Operational Risk Category:** `{self.final_assessment.get('risk_category', 'UNKNOWN')}`",
            f"- **Uncertainty Level:** `{self.final_assessment.get('uncertainty_level', 'UNKNOWN')}`",
            "",
            "## 2. Engine Health Summary",
            f"- **Health Index (EHI):** {self.engine_health_summary.get('health_index', 'N/A')}",
            f"- **Subsystem State:** `{self.engine_health_summary.get('overall_state', 'N/A')}`",
            f"- **Diagnostic Summary:** {self.engine_health_summary.get('diagnostic_summary', 'N/A')}",
            "",
            "## 3. Flight Segment Performance & Power Margins",
            f"- **Minimum Power Margin:** {self.mission_relevant_analysis.get('power_margin_summary', {}).get('minimum_margin_kw', 'N/A')} kW",
            f"- **Most Constrained Segment:** {self.mission_relevant_analysis.get('power_margin_summary', {}).get('most_constrained_segment', 'N/A')}",
            "",
            "## 4. Fuel & Endurance Analysis",
            f"- **Endurance Metrics:** {self.mission_relevant_analysis.get('fuel_endurance_summary', {}).get('endurance_metrics', {})}",
            "",
            "## 5. Active Risk Contributors",
        ]
        if self.risk_contributors:
            for rc in self.risk_contributors:
                lines.append(f"- **{rc.get('title', 'Unknown')}** ({rc.get('related_subsystem', 'General')}): {rc.get('potential_mission_relevance', 'N/A')}")
        else:
            lines.append("- *No elevated risk contributors active.*")

        lines.extend([
            "",
            "## 6. Actionable Operational Recommendations",
        ])
        recs = self.final_assessment.get("actionable_recommendations", [])
        if recs:
            for r in recs:
                lines.append(f"- {r}")
        else:
            lines.append("- *Continue nominal flight profile monitoring.*")

        lines.append("")
        return "\n".join(lines)
