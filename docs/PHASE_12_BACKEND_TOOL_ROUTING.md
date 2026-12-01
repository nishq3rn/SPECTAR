# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Backend Tool-Routing Engine & Multi-Service Integration
**Document ID:** `SPEC-DOC-187`  
**Classification:** Service Orchestration & Tool Dispatching  
**Subsystem:** Tool Registry & Router (`voice_assistant/tools/` & `voice_assistant/routing/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Tool Routing Principles

The SPECTAR Voice Assistant does not use hardcoded responses or disconnected mock data. Every response is synthesized by executing verified backend service methods:

1. **Deterministic Dispatching:** Intents map directly to strongly-typed Python functions in `ToolRegistry`.
2. **Read-Only vs State-Changing Partition:**
   - **Read-Only Queries:** Telemetry fetch, health assessment, diagnostic inspection, mission feasibility, and navigation dispatch execute immediately.
   - **State-Changing Commands:** Starting/stopping replay triggers a two-phase confirmation protocol.
3. **Data Freshness & Provenance:** Returned payloads preserve original backend timestamps, data modes (`RECORDED_REPLAY` / `SIMULATED`), and sensor validity states.

---

### 2. Connected Backend Services Inventory

- `telemetry.twin_integration.twin_update_service.TwinUpdateService`: Real-time state vector and telemetry stream.
- `diagnostics.services.diagnostic_service.DiagnosticService`: Multi-source fault hypotheses, confidence levels, and alerts.
- `diagnostics.services.health_service.HealthService`: Composite EHI scoring and automated narrative explanation.
- `mission_reliability.services.mission_service.MissionService`: Power margins, fuel burn rate integration, and RTB triggers.
- `telemetry.storage.event_repository.EventRepository`: Operational event logs and severity tags.
