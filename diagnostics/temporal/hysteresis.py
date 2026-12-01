"""
PROJECT SPECTAR - Dual-Threshold Hysteresis Filter
Implements Schmitt-trigger hysteresis to eliminate alarm chattering and boundary flicker.
"""

from typing import Dict


class HysteresisFilter:
    """Maintains bistable state using upper and lower trip thresholds."""

    def __init__(self, hysteresis_ratio: float = 0.85):
        self.hysteresis_ratio = hysteresis_ratio
        # Map: alert_key -> bool (is_active)
        self.active_states: Dict[str, bool] = {}

    def evaluate_upper_trip(
        self,
        alert_key: str,
        value: float,
        trigger_threshold: float,
        clear_threshold: float = None,
    ) -> bool:
        """
        For alarms that trip when value goes ABOVE threshold (e.g. overheating).
        Trip when value >= trigger_threshold.
        Clear when value < clear_threshold (default: trigger_threshold * hysteresis_ratio).
        """
        if clear_threshold is None:
            clear_threshold = trigger_threshold * self.hysteresis_ratio

        current_state = self.active_states.get(alert_key, False)
        if not current_state:
            if value >= trigger_threshold:
                self.active_states[alert_key] = True
                return True
            return False
        else:
            if value < clear_threshold:
                self.active_states[alert_key] = False
                return False
            return True

    def evaluate_lower_trip(
        self,
        alert_key: str,
        value: float,
        trigger_threshold: float,
        clear_threshold: float = None,
    ) -> bool:
        """
        For alarms that trip when value goes BELOW threshold (e.g. low oil pressure).
        Trip when value <= trigger_threshold.
        Clear when value > clear_threshold (default: trigger_threshold / hysteresis_ratio).
        """
        if clear_threshold is None:
            clear_threshold = trigger_threshold / self.hysteresis_ratio

        current_state = self.active_states.get(alert_key, False)
        if not current_state:
            if value <= trigger_threshold:
                self.active_states[alert_key] = True
                return True
            return False
        else:
            if value > clear_threshold:
                self.active_states[alert_key] = False
                return False
            return True

    def reset(self):
        self.active_states.clear()


default_hysteresis_filter = HysteresisFilter()
