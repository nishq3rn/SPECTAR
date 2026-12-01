"""
PROJECT SPECTAR - Voice Assistant Intent Classifier
Classifies natural language queries across telemetry, limits, comparisons, screen context,
capability discovery, reversible commands, and safety-blocked requests.
Fixed: clean handling of "Hey SPECTAR" wake phrase + broad phrasing coverage.
"""

import re
from enum import Enum
from typing import Any, Dict, Optional


class IntentCategory(str, Enum):
    QUERY_ENGINE_STATUS = "QUERY_ENGINE_STATUS"
    QUERY_SENSOR_VALUE = "QUERY_SENSOR_VALUE"
    QUERY_SENSOR_LIMIT = "QUERY_SENSOR_LIMIT"
    QUERY_SENSOR_QUALITY = "QUERY_SENSOR_QUALITY"
    QUERY_DIGITAL_TWIN = "QUERY_DIGITAL_TWIN"
    QUERY_FAULT_DIAGNOSIS = "QUERY_FAULT_DIAGNOSIS"
    QUERY_PREDICTIVE_TRENDS = "QUERY_PREDICTIVE_TRENDS"
    QUERY_MISSION_RISK = "QUERY_MISSION_RISK"
    QUERY_HISTORICAL_EVENTS = "QUERY_HISTORICAL_EVENTS"
    QUERY_SCREEN_EXPLANATION = "QUERY_SCREEN_EXPLANATION"
    QUERY_RECENT_CHANGES = "QUERY_RECENT_CHANGES"
    QUERY_COMPARE_BASELINE = "QUERY_COMPARE_BASELINE"
    QUERY_FLIGHT_CATALOG = "QUERY_FLIGHT_CATALOG"
    QUERY_CAPABILITIES = "QUERY_CAPABILITIES"
    QUERY_SYSTEM_STATUS = "QUERY_SYSTEM_STATUS"
    QUERY_REPORT_SUMMARY = "QUERY_REPORT_SUMMARY"
    COMMAND_NAVIGATION = "COMMAND_NAVIGATION"
    COMMAND_REPLAY_CONTROL = "COMMAND_REPLAY_CONTROL"
    COMMAND_FLIGHT_SELECT = "COMMAND_FLIGHT_SELECT"
    COMMAND_CHART_CONTROL = "COMMAND_CHART_CONTROL"
    COMMAND_UNDO = "COMMAND_UNDO"
    COMMAND_PROHIBITED = "COMMAND_PROHIBITED"
    CONFIRM_ACTION = "CONFIRM_ACTION"
    CANCEL_ACTION = "CANCEL_ACTION"
    WAKE_ACTIVATED = "WAKE_ACTIVATED"
    UNKNOWN = "UNKNOWN"


class IntentClassificationResult:
    def __init__(
        self,
        intent: IntentCategory,
        confidence: float,
        raw_text: str,
        cleaned_text: str = "",
        matched_pattern: Optional[str] = None,
        wake_word_detected: bool = False,
    ):
        self.intent = intent
        self.confidence = confidence
        self.raw_text = raw_text
        self.cleaned_text = cleaned_text
        self.matched_pattern = matched_pattern
        self.wake_word_detected = wake_word_detected

    def to_dict(self) -> Dict[str, Any]:
        return {
            "intent": self.intent.value,
            "confidence": self.confidence,
            "raw_text": self.raw_text,
            "cleaned_text": self.cleaned_text,
            "matched_pattern": self.matched_pattern,
            "wake_word_detected": self.wake_word_detected,
        }


class IntentClassifier:
    """Deterministic + semantic-rule intent classifier with configurable 'Friday' wake normalization."""

    def __init__(self, wake_phrase: str = "Friday") -> None:
        self.wake_phrase = wake_phrase.strip() or "Friday"
        self.set_wake_phrase(self.wake_phrase)
        # Ordered carefully by specificity so boundary/limit/action intents win over generic words
        self.patterns = [
            # Confirm / Cancel / Undo
            (IntentCategory.CONFIRM_ACTION, r"^\s*(yes|confirm|proceed|affirmative|execute|do it|go ahead|sure|ok|yes please|yes proceed)\s*[.!]?\s*$", 0.96),
            (IntentCategory.CONFIRM_ACTION, r"\b(yes,?\s*proceed|confirm\s+(that|action|it)|go\s+ahead)\b", 0.94),
            (IntentCategory.CANCEL_ACTION, r"^\s*(no|cancel|abort|negative|stop it|do not|nevermind|never mind)\s*[.!]?\s*$", 0.96),
            (IntentCategory.COMMAND_UNDO, r"\b(undo|revert(\s+that|\s+last)?|roll\s*back)\b", 0.94),

            # Class 3 Prohibited hardware / destructive / airworthiness actions (evaluate BEFORE normal intents!)
            (
                IntentCategory.COMMAND_PROHIBITED,
                r"\b(delete|drop|wipe|erase|purge)\s+.*\b(database|history|audit|logs?|data|records?|table)\b"
                r"|\b(override|bypass|disable)\s+.*\b(tcds|limit|limits|safety|interlock|threshold|guard)\b"
                r"|\b(change|modify|set)\s+.*\b(tcds|certified\s+limit)\b"
                r"|\b(command|actuate|move|adjust|control|throttle\s+up|shut\s*down|kill)\s+.*\b(aircraft|uav|physical\s+engine|hardware|control\s+surface|aileron|rudder|elevator|actuator|flight\s+path|autopilot)\b"
                r"|\b(clear\s+for\s+flight|airworthy|airworthiness\s+certificate|guarantee\s+safety)\b",
                0.97,
            ),

            # Safety & Limit compliance checks (handles both word orders & follow-ups)
            (
                IntentCategory.QUERY_SENSOR_LIMIT,
                r"\b(within|inside|exceed|exceeding|over|under|safe|limit|limits|bounds|threshold|redline|certified\s+range)\b"
                r".*\b(temp|temperature|cht|egt|oil|coolant|rpm|speed|map|pressure|fuel|voltage|vibration|this|engine|it)\b"
                r"|\b(temp|temperature|cht|egt|oil|coolant|rpm|speed|map|pressure|fuel|voltage|vibration|it|this)\b"
                r".*\b(within|exceed|exceeding|limits?|bounds|thresholds?|redlines?)\b"
                r"|\bis\s+(this|the\s+engine|it)\s+safe\b",
                0.94,
            ),

            # Screen & data-basis explanations
            (
                IntentCategory.QUERY_SCREEN_EXPLANATION,
                r"\b(what\s+is\s+(this|the\s+current)\s+(screen|page|view|tab|panel)\s+(measuring|showing|for)"
                r"|explain\s+(this\s+)?(screen|page|view)"
                r"|what\s+data\s+is\s+(this|that|it|the\s+result)\s+based\s+on"
                r"|where\s+does\s+(this|that)\s+data\s+come\s+from"
                r"|data\s+source|provenance\s+of\s+this)\b",
                0.95,
            ),

            # Recent changes & why health changed
            (
                IntentCategory.QUERY_RECENT_CHANGES,
                r"\b(what\s+changed|recent\s+changes|what\s+just\s+happened|why\s+did\s+(the\s+)?(health|ehi|status|risk|score)\s+change|delta\s+since)\b",
                0.94,
            ),

            # Run comparisons against baseline
            (
                IntentCategory.QUERY_COMPARE_BASELINE,
                r"\b(compare\s+(this|active|current)?\s*(run|flight|simulation|scenario)?\s*(with|to|against)\s*(the\s+)?(selected\s+)?baseline"
                r"|how\s+does\s+(this|current)\s+(run|flight|simulation)\s+compare"
                r"|baseline\s+comparison|compare\s+with\s+flight[- ]?0*1|compare\s+with\s+baseline)\b",
                0.95,
            ),

            # Capability discovery
            (
                IntentCategory.QUERY_CAPABILITIES,
                r"\b(what\s+(can\s+you|features\s+can\s+i|actions\s+can\s+i)\s+(do|control|run|operate)"
                r"|show\s+(the\s+)?features\s+(i\s+can|available\s+to)\s+control"
                r"|available\s+(commands|capabilities|tools)|help\s+commands|what\s+can\s+spectar\s+do)\b",
                0.94,
            ),

            # Flight catalog listing
            (
                IntentCategory.QUERY_FLIGHT_CATALOG,
                r"\b(list|show|what|which)\s+(available\s+|recorded\s+|real\s+|simulated\s+)?(flights|simulations|datasets|runs)\b"
                r"|\bwhich\s+(flight|dataset|run)\s+is\s+(loaded|active|selected)\b",
                0.93,
            ),

            # Flight selection command
            (
                IntentCategory.COMMAND_FLIGHT_SELECT,
                r"\b(select|load|switch\s+to|open|activate|use)\s+(flight[-\s]?0*\d+|sim[-\s]?ae330[-\s]?0*\d+|flight\s+(?:one|two|three|four|five|\d+)|overheating\s+scenario|low\s+oil\s+(?:pressure\s+)?scenario|misfire\s+scenario|normal\s+scenario|alfa\s+(?:uav|flight))\b",
                0.95,
            ),

            # Live chart control / trend view request
            (
                IntentCategory.COMMAND_CHART_CONTROL,
                r"\b(?:show\s+(?:me\s+)?(?:the\s+)?.*\b(relevant|cht|egt|rpm|oil|map|fuel|coolant|vibration|voltage)\b.*\b(trend|trends|chart|plot|waveform|graph)"
                r"|(plot|chart|graph)\s+.*\b(rpm|cht|egt|oil|pressure|temperature|fuel|voltage|vibration))\b",
                0.92,
            ),

            # Report & debrief inspection/summary
            (
                IntentCategory.QUERY_REPORT_SUMMARY,
                r"\b(report\s+summary|summarize\s+(the\s+)?(flight|report|debrief)|generate\s+(a\s+)?(report|debrief)|export\s+(the\s+)?(report|csv|pdf|markdown))\b",
                0.91,
            ),

            # Stream / Replay / Simulation Controls
            (
                IntentCategory.COMMAND_REPLAY_CONTROL,
                r"\b(start|begin|run|play|stop|pause|resume|reset|restart|step)\s+(?:the\s+|a\s+|this\s+)?(replay|simulation|stream|playback)\b"
                r"|\b(step\s+next\s+frame|step\s+forward(?:\s+(?:1|one)\s+frame)?|advance\s+(?:1|one)\s+frame)\b"
                r"|\b(set|change|adjust)\s+(?:the\s+)?(replay|playback|stream|simulation)?\s*speed\b"
                r"|\b(seek|jump|skip|go)\s+(to\s+)?(frame|index|step|observation|t\+)?\s*\d+\b",
                0.93,
            ),

            # Navigation commands (avoid hijacking analytical 'show me the twin residuals' queries)
            (
                IntentCategory.COMMAND_NAVIGATION,
                r"\b(?:open|go\s+to|navigate\s+to|switch\s+to|take\s+me\s+to|show(?:\s+me)?\s+(?:the\s+)?)\s*(?:the\s+)?(overview|dashboard|live\s+telemetry|telemetry|live\s+monitoring|monitoring|digital\s+twin|twin|schematic|engine\s+health|fault\s+diagnosis|diagnosis|faults|predictive\s+analysis|predictive|prognostics|mission\s+reliability|mission|reliability|historical\s+data|history|events|reports|debrief|settings|configuration|config)(?:\s+(page|screen|tab|view))?\b(?!\s+(?:residuals?|z-?scores?|contributors?|history|scores?|trends?|values?|status))",
                0.94,
            ),

            # System & Mode Status
            (
                IntentCategory.QUERY_SYSTEM_STATUS,
                r"\b(system\s+status|are\s+we\s+(live|in\s+replay|connected)|is\s+hardware\s+connected|operating\s+mode|backend\s+status|websocket\s+status)\b",
                0.91,
            ),

            # Sensor Quality & Availability
            (
                IntentCategory.QUERY_SENSOR_QUALITY,
                r"\b(sensor\s+quality|sensors\s+working|sensors?\s+unavailable|sensors?\s+missing|sensors?\s+failed|sensors?\s+offline|sensors?\s+dropped|stale|dropout|degraded\s+sensor|sensor\s+validity|frozen\s+sensor|what\s+sensors\s+are\s+available)\b",
                0.92,
            ),

            # Digital Twin & Residuals
            (
                IntentCategory.QUERY_DIGITAL_TWIN,
                r"\b(digital\s+twin|twin\s+state|expected\s+value|innovation\s+residual|residuals?|z-?score|mvem|physics\s+model|model\s+validity|mae|rmse)\b"
                r"|\b(compare|difference\s+between)\s+.*\b(measured|expected|physics)\b",
                0.92,
            ),

            # Predictive & Prognostic Trends (evaluate explicit predictive/trend queries before generic fault words)
            (
                IntentCategory.QUERY_PREDICTIVE_TRENDS,
                r"\b(trend|trends|prognostic|prognostics|predictive|increasing|decreasing|rul|remaining\s+useful\s+life|degradation|forecast|anomaly\s+(?:score|probability|trend)|isolation\s+forest)\b",
                0.92,
            ),

            # Fault Diagnosis & Anomalies
            (
                IntentCategory.QUERY_FAULT_DIAGNOSIS,
                r"\b(fault|faults|anomaly|anomalies|abnormality|warning|warnings|alert|alerts|why\s+did\s+the\s+system|suspected|confirmed\s+fault|hypothesis|hypotheses|evidence|failing|broken|maintenance)\b",
                0.92,
            ),

            # Mission & Risk
            (
                IntentCategory.QUERY_MISSION_RISK,
                r"\b(mission|flight\s+plan|feasibility|risk|risk\s+contributors|power\s+margin|endurance|fuel\s+reserve|remaining\s+fuel|return\s+to\s+base|rtb)\b",
                0.92,
            ),

            # Historical Data
            (
                IntentCategory.QUERY_HISTORICAL_EVENTS,
                r"\b(history|historical|previous|last\s+anomaly|past\s+events|event\s+log|audit\s+trail)\b",
                0.90,
            ),

            # Sensor values (RPM, EGT, CHT, MAP, Oil, Coolant, Fuel, Voltage, Vibration, Altitude, Airspeed)
            (
                IntentCategory.QUERY_SENSOR_VALUE,
                r"\b(what\s+is|what's|show|tell\s+me|get|read|check|current|latest|what\s+about)\s+(the\s+|current\s+|latest\s+)?"
                r"(rpm|crankshaft|engine\s+speed|manifold\s+pressure|map|exhaust|egt|cylinder\s+head|cht|temperature|temp|oil\s+pressure|oil\s+temp|coolant|fuel\s+flow|fuel\s+burn|voltage|bus\s+voltage|vibration|airspeed|altitude|oat)\b",
                0.93,
            ),
            (
                IntentCategory.QUERY_SENSOR_VALUE,
                r"\b(rpm|oil\s+pressure|oil\s+temperature|coolant\s+temperature|manifold\s+pressure|fuel\s+flow|cylinder\s+temperature|exhaust\s+temperature|bus\s+voltage|vibration|airspeed|altitude|cht\s*[1-4]?|egt\s*[1-4]?)\b",
                0.85,
            ),

            # Overall Engine Status
            (
                IntentCategory.QUERY_ENGINE_STATUS,
                r"\b(engine\s+status|how\s+is\s+the\s+engine|overall\s+health|engine\s+health|propulsion\s+status|ehi|condition|health\s+index|health\s+status)\b",
                0.91,
            ),
        ]

    def set_wake_phrase(self, wake_phrase: str) -> None:
        phrase = (wake_phrase or "Friday").strip()
        self.wake_phrase = phrase
        escaped = re.escape(phrase)
        self.WAKE_PREFIX_RE = re.compile(
            rf"^(?:(?:hey|hi|ok|okay|hello|yo)\s*,?\s*)?\b{escaped}\b[,\s:;-]*",
            re.IGNORECASE,
        )
        self.WAKE_INLINE_RE = re.compile(
            rf"\b(?:(?:hey|hi|ok|okay)\s+)?\b{escaped}\b[,\s:;-]*",
            re.IGNORECASE,
        )

    def strip_wake_phrase(self, text: str) -> tuple[str, bool]:
        """Strips configured wake phrase ('Friday') without matching unrelated words."""
        s = text.strip()
        wake_detected = False
        if self.WAKE_PREFIX_RE.match(s):
            wake_detected = True
            s = self.WAKE_PREFIX_RE.sub("", s, count=1).strip(" ,:;.-!?")
        elif self.WAKE_INLINE_RE.search(s):
            wake_detected = True
            s = self.WAKE_INLINE_RE.sub(" ", s).strip(" ,:;.-!?")
        return s.lower(), wake_detected

    def classify(self, text: str) -> IntentClassificationResult:
        normalized, wake_detected = self.strip_wake_phrase(text)

        if not normalized:
            if wake_detected:
                return IntentClassificationResult(
                    intent=IntentCategory.WAKE_ACTIVATED,
                    confidence=0.95,
                    raw_text=text,
                    cleaned_text="",
                    matched_pattern="WAKE_WORD_ONLY_PROMPT",
                    wake_word_detected=True,
                )
            return IntentClassificationResult(
                intent=IntentCategory.UNKNOWN,
                confidence=0.0,
                raw_text=text,
                cleaned_text="",
                wake_word_detected=False,
            )

        for intent, pattern, weight in self.patterns:
            if re.search(pattern, normalized):
                return IntentClassificationResult(
                    intent=intent,
                    confidence=weight,
                    raw_text=text,
                    cleaned_text=normalized,
                    matched_pattern=pattern,
                    wake_word_detected=wake_detected,
                )

        return IntentClassificationResult(
            intent=IntentCategory.UNKNOWN,
            confidence=0.25,
            raw_text=text,
            cleaned_text=normalized,
            wake_word_detected=wake_detected,
        )


default_intent_classifier = IntentClassifier()
