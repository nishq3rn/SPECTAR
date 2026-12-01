# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Existing System Review & Voice Assistant Capability Integration Audit
**Document ID:** `SPEC-DOC-181`  
**Classification:** Conversational AI Architecture & System Integration Audit  
**Subsystem:** Voice Assistant Engine (`voice_assistant/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary

This audit establishes the integration baseline for **Phase 12: Voice Assistant, Natural-Language Engine Intelligence and Controlled Voice-Command Integration** within PROJECT SPECTAR.

The goal of Phase 12 is to provide a hands-free, natural-language speech interface allowing UAV flight engineers and ground station operators to query real-time powerplant states, inspect physics residuals, examine fault hypotheses, review mission risks, and execute verified application commands through voice.

---

### 2. Subsystem Capabilities Available for Voice Tool-Routing

| Domain | Underlying Backend Service | Key Endpoints / Methods | Information Available for Voice Delivery |
|---|---|---|---|
| **Telemetry** | `telemetry.twin_integration.twin_update_service` | `/api/v1/telemetry/latest`, `/status` | Engine Speed (RPM), Manifold Pressure, CHT, EGT, Oil Press/Temp, Coolant Temp, Fuel Flow, Sensor Quality. |
| **Digital Twin** | `physics.engine.engine_state.EngineOutputs` | `/api/v1/telemetry/latest` | Mean Value Engine Model expected values ($\hat{y}_i$), innovation residuals ($r_i$), z-scores ($z_i$), state version. |
| **Diagnostics** | `diagnostics.services.diagnostic_service` | `/api/v1/diagnostics/latest`, `/hypotheses`, `/alerts` | Active fault hypotheses, confidence levels, lifecycle states (`DETECTED`...`CLEARED`), alert counts, evidence polarity. |
| **Engine Health** | `diagnostics.services.health_service` | `/api/v1/diagnostics/latest`, `/explain/{id}` | Composite Health Index ($0–100$), degradation velocity ($d(EHI)/dt$), subsystem health scores, automated engineering narrative. |
| **Mission Risk** | `mission_reliability.services.mission_service` | `/api/v1/mission/latest`, `/risk-contributors` | Overall feasibility score ($0–100$), decision recommendation (`GO`/`RTB`), power margin surplus (kW), fuel endurance (hours). |
| **Historical** | `telemetry.storage.event_repository` | `/api/v1/telemetry/events`, `/history` | Operational event audit trail, severity levels (`INFO`, `WARNING`, `CRITICAL`), snapshot trajectories. |
| **Navigation** | Frontend Router (`App.tsx`) | Client-side tab selection | Page switching: `overview`, `live-telemetry`, `digital-twin`, `engine-health`, `fault-diagnosis`, `predictive-analysis`, `mission-reliability`, `historical-data`, `reports`, `settings`. |
| **Replay Control**| `telemetry.sources.recorded_replay` | `/api/v1/replay/start`, `/pause`, `/stop` | Replay control requiring **explicit user confirmation** before execution. |

---

### 3. Voice Identity & Ground Rules

1. **Assistant Name:** `SPECTAR`
2. **Wake Phrase:** `"SPECTAR"` (exact phrase, case-insensitive).
3. **Tone:** Professional aerospace engineer—concise, calm, evidence-driven, units-aware, and candid about measurement uncertainty or sensor dropout.
4. **Safety Separation:** Read-only queries execute instantly; state-changing commands (e.g. starting/stopping replay) require **mandatory confirmation**.
5. **No Hallucination:** The assistant never fabricates telemetry values, RUL countdowns, or certification clearances. If data is unavailable, it explicitly states so.
