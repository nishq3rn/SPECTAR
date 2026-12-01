"""
PROJECT SPECTAR - Failure Data Validation & Empirical Population Auditor
Validates whether empirical failure-time, run-to-failure, or fleet censoring records exist
for the target engine before enabling statistical survival models.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class FailureDataValidationResult:
    is_valid_for_statistical_survival: bool
    dataset_name: str
    target_engine_match: bool
    sample_size: int
    censoring_ratio: float
    constant_hazard_defensible: bool
    unsupported_reasons: List[str]
    engineering_recommendation: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid_for_statistical_survival": self.is_valid_for_statistical_survival,
            "dataset_name": self.dataset_name,
            "target_engine_match": self.target_engine_match,
            "sample_size": self.sample_size,
            "censoring_ratio": round(self.censoring_ratio, 2),
            "constant_hazard_defensible": self.constant_hazard_defensible,
            "unsupported_reasons": self.unsupported_reasons,
            "engineering_recommendation": self.engineering_recommendation,
        }


class FailureDataValidator:
    """Verifies empirical failure dataset criteria before executing survival models."""

    @staticmethod
    def validate_dataset(
        dataset_domain: str,
        has_run_to_failure_records: bool = False,
        observed_sample_count: int = 0,
    ) -> FailureDataValidationResult:
        domain_upper = dataset_domain.upper()
        reasons = []

        is_target_aero = "AERO_PISTON" in domain_upper or "GA" in domain_upper or "AVIATION" in domain_upper

        if not is_target_aero:
            reasons.append(
                f"Domain '{dataset_domain}' is not an aero-piston engine. Cross-domain survival models "
                f"(e.g. turbofan or automotive) cannot establish aviation reliability."
            )

        if not has_run_to_failure_records:
            reasons.append(
                "Dataset lacks verified run-to-failure lifecycle trajectories or component overhaul tear-down records."
            )

        if observed_sample_count < 30:
            reasons.append(
                f"Sample size ({observed_sample_count}) is below minimum statistical significance threshold (N >= 30)."
            )

        is_valid = len(reasons) == 0

        recommendation = (
            "Empirical survival estimation permitted."
            if is_valid
            else "Use Condition-Based Health Indicators and Qualitative FMEA Risk Assessment instead of unvalidated statistical survival curves."
        )

        return FailureDataValidationResult(
            is_valid_for_statistical_survival=is_valid,
            dataset_name=dataset_domain,
            target_engine_match=is_target_aero,
            sample_size=observed_sample_count,
            censoring_ratio=1.0 if not has_run_to_failure_records else 0.20,
            constant_hazard_defensible=False,
            unsupported_reasons=reasons,
            engineering_recommendation=recommendation,
        )

    @staticmethod
    def validate_exponential_parameters(lambda_per_hour: float):
        class ParamValidationResult:
            def __init__(self, is_valid: bool, errors: List[str]):
                self.is_valid = is_valid
                self.errors = errors
        if lambda_per_hour <= 0.0:
            return ParamValidationResult(is_valid=False, errors=["Failure rate lambda must be strictly positive."])
        return ParamValidationResult(is_valid=True, errors=[])


default_failure_data_validator = FailureDataValidator()
