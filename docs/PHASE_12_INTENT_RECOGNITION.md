# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Natural Language Understanding, Intent Registry & Entity Extraction
**Document ID:** `SPEC-DOC-185`  
**Classification:** Natural Language Processing & Aerospace Ontology  
**Subsystem:** Voice Assistant NLP Engine (`voice_assistant/nlp/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Canonical Intent Registry

The SPECTAR NLU engine classifies natural language utterances into 12 canonical intent categories:

| Intent ID | Example Spoken Utterance | Target Subsystem | Consequential? |
|---|---|---|---|
| `QUERY_ENGINE_STATUS` | *"What is the current engine status?"* | Engine Health Index (EHI) | No |
| `QUERY_SENSOR_VALUE` | *"What is the oil pressure?"* | Telemetry Twin State | No |
| `QUERY_SENSOR_QUALITY` | *"Are all sensors working properly?"* | Stream Quality Gating | No |
| `QUERY_DIGITAL_TWIN` | *"Show digital twin residuals."* | MVEM Physics Observer | No |
| `QUERY_FAULT_DIAGNOSIS` | *"Has any anomaly been detected?"* | Multi-Source Fusion | No |
| `QUERY_PREDICTIVE_TRENDS`| *"Is the temperature trend increasing?"*| Prognostic Drift | No |
| `QUERY_MISSION_RISK` | *"What are the main mission-risk contributors?"* | Mission Assessment | No |
| `QUERY_HISTORICAL_EVENTS`| *"Show previous operational events."* | Event Repository | No |
| `COMMAND_NAVIGATION` | *"Open live monitoring page."* | Frontend Router | No |
| `COMMAND_REPLAY_CONTROL` | *"Start telemetry replay."* | Replay Controller | **YES (Requires Confirmation)** |
| `CONFIRM_ACTION` | *"Yes, proceed."* | Two-Phase Commit | Context Dependent |
| `CANCEL_ACTION` | *"No, cancel."* | Two-Phase Commit | No |

---

### 2. Entity Extraction Mappings

Canonical mappings normalize colloquial engineering phrases into exact telemetry keys:
- `rpm`, `crankshaft speed` $\rightarrow$ `engine_speed_rpm`
- `map`, `manifold pressure`, `boost` $\rightarrow$ `manifold_pressure_bar`
- `cht`, `cylinder head temp` $\rightarrow$ `cylinder_head_temperature_c`
- `egt`, `exhaust gas temp` $\rightarrow$ `exhaust_gas_temperature_c`
- `oil pressure` $\rightarrow$ `oil_pressure_bar`
- `oil temp` $\rightarrow$ `oil_temperature_c`
- `coolant` $\rightarrow$ `coolant_temperature_c`
- `fuel flow`, `burn rate` $\rightarrow$ `fuel_flow_lph`
