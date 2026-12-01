# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Real-Time Streaming Architecture & Telemetry Synchronization
**Document ID:** `SPEC-DOC-173`  
**Classification:** Telemetry Transport & Real-Time Systems  
**Subsystem:** Streaming Client (`frontend/src/services/telemetryStream.ts`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Transport Mechanisms

SPECTAR implements a multi-tier telemetry synchronization architecture:
1. **Adaptive Polling / SSE Transport:**
   - Primary robust communication transport using lightweight asynchronous `GET /api/v1/telemetry/latest` polling (configurable 500 ms – 2000 ms).
   - Immune to browser WebSocket proxy restrictions and firewall dropping.
2. **Recorded Step Telemetry:**
   - Interactive replay mode where the operator manually steps the flight record (`POST /api/v1/replay/step`), driving synchronized updates across telemetry, digital twin, and diagnostics.
3. **Automatic Reconnection & Exponential Backoff:**
   - If communication drops, the client automatically attempts reconnection with exponential backoff ($1.0\text{ s} \rightarrow 2.0\text{ s} \rightarrow 4.0\text{ s} \rightarrow \dots \text{ up to } 16\text{ s}$).
   - TopBar displays a pulsing amber indicator during reconnection.

### 2. Multi-Rate Decoupling

To prevent browser UI lag and unnecessary rendering cycles:
- **High-Frequency Telemetry:** Updates at 1–2 Hz (gauges, RPM, MAP, temperatures).
- **Diagnostic Evidence & Hypotheses:** Evaluated on new events or significant residual drift (typically 0.1–0.2 Hz).
- **Mission Assessments:** Evaluated on demand or segment transition (event-driven).
