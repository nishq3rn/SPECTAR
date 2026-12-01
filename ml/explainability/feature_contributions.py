"""
PROJECT SPECTAR - Natural Engineering Explanation Synthesizer
Translates statistical feature attributions into flight-crew-readable technical advisories.
"""

from typing import Dict, List, Optional, Any


class EngineeringExplainer:
    """Generates natural aerospace engineering explanation text from prediction metadata."""

    @classmethod
    def synthesize_explanation(
        cls,
        task: str,
        predicted_state: str,
        top_features: List[Dict[str, Any]],
        confidence: Optional[float] = None,
    ) -> str:
        """Synthesizes human-readable engineering narrative."""
        conf_str = f" (Confidence: {confidence*100:.1f}%)" if confidence is not None else ""

        if not top_features:
            return f"State classified as {predicted_state}{conf_str} based on aggregated telemetry profile."

        lead_feat = top_features[0].get("feature", "Unknown")
        lead_val = top_features[0].get("observed", top_features[0].get("observed_value", 0.0))

        # Specialized domain templates
        if "INTAKE" in predicted_state or "TURBO" in predicted_state or "boost" in lead_feat:
            return (
                f"Classified as {predicted_state}{conf_str}: Manifold pressure / boost ratio index "
                f"exhibits abnormal depression ({lead_feat} = {lead_val:.2f}) relative to expected throttle demand."
            )
        elif "INJECTOR" in predicted_state or "EGT" in lead_feat or "cht_spread" in lead_feat:
            return (
                f"Classified as {predicted_state}{conf_str}: Significant multi-cylinder thermal dispersion "
                f"detected ({lead_feat} = {lead_val:.2f}), indicating localized fuel injection delivery imbalance."
            )
        elif "RADIATOR" in predicted_state or "FOULING" in predicted_state or "coolant" in lead_feat:
            return (
                f"Classified as {predicted_state}{conf_str}: Coolant temperature heat rejection gradient "
                f"is abnormal ({lead_feat} = {lead_val:.2f}), forecasting radiator core or thermostat degradation."
            )
        elif "OIL" in predicted_state or "oil_pressure" in lead_feat:
            return (
                f"Classified as {predicted_state}{conf_str}: Lubrication delivery pressure per 1000 RPM "
                f"has collapsed ({lead_feat} = {lead_val:.2f}), indicating severe pump volumetric loss or relief valve bypass."
            )
        elif "GOVERNOR" in predicted_state or "HUNTING" in predicted_state or "rpm_stability" in lead_feat:
            return (
                f"Classified as {predicted_state}{conf_str}: Propeller governor speed hunting detected "
                f"({lead_feat} = {lead_val:.3f}), indicating servo-valve stiction or pitch control oscillation."
            )
        elif predicted_state == "NOMINAL":
            return (
                f"Engine operating state is NOMINAL{conf_str}: All thermal, mechanical, and pressure features "
                f"conform to certified Austro AE330 baseline envelopes."
            )
        else:
            return (
                f"Classified as {predicted_state}{conf_str}: Primary driving feature is {lead_feat} "
                f"(observed: {lead_val:.2f})."
            )
