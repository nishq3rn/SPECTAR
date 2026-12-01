# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Voice Assistant Architecture, Pipeline & Multi-Tier Execution Model
**Document ID:** `SPEC-DOC-182`  
**Classification:** Conversational AI Architecture & Pipeline Specification  
**Subsystem:** Voice Assistant Engine (`voice_assistant/` & `frontend/src/components/voice/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Architectural Pipeline

The SPECTAR Voice Assistant employs a hybrid client-server conversational architecture designed for low latency, deterministic execution, and complete isolation of safety-critical functions:

```text
Operator Microphone
       │
       ▼
[Web Speech API / Client VAD]
       │
       ▼ (Speech-To-Text Transcription)
Client Transcription Buffer ("SPECTAR, what is the oil pressure?")
       │
       ▼ (HTTP POST /api/v1/voice/query)
FastAPI Voice Gateway Router
       │
       ├──> Wake-Word & Intent Classifier (Regex, Semantic Patterns & Levenshtein Distance)
       │         └──> Extracted Intent: QUERY_SENSOR_VALUE
       │         └──> Extracted Entities: { "sensor": "oil_pressure", "unit": "bar" }
       │
       ├──> Conversation Context Store (Active Engine, Mission Profile, Prior Query)
       │
       ├──> Request & Safety Validator (Consequential? -> Flag confirmation needed)
       │
       ├──> Backend Tool Router & Execution
       │         ├──> TelemetryTool: fetch latest oil_pressure_bar from twin
       │         └──> Data Validation: 4.42 bar, nominal, timestamp 1763458920
       │
       ├──> Aerospace Engineering Response Generator
       │         └──> Text: "The current Austro AE330 oil pressure is 4.4 bar, within the nominal 2.5 to 6.5 bar range."
       │
       ▼ (JSON Response Payload)
Frontend Client Widget
       │
       ├──> Visual Update: Render Transcript & Response in Conversation Panel
       │
       └──> Web Speech Synthesis API: Professional voice readback with interrupt control
```

---

### 2. Subsystem Modular Breakdown

1. **`nlp/`:** Rule-based and semantic pattern intent classification, entity extraction, and syntax validation.
2. **`context/`:** Session-level state tracker holding the active engine ID (`AE330_UAV_001`), active mission profile, last mentioned sensor channel, and pending confirmations.
3. **`tools/`:** Registry of typed, read-only tools connecting directly to Phase 7 physics models, Phase 8 telemetry updates, Phase 9 diagnostics, and Phase 10 mission risk.
4. **`routing/`:** Permission validation and deterministic tool dispatching.
5. **`responses/`:** Natural language synthesis with engineering unit formatting, timestamp attribution, and uncertainty calibration.
6. **`commands/`:** Application action router with two-phase commit confirmation for state-changing commands.
7. **`api/`:** REST endpoints mounted under `/api/v1/voice`.
