# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Frontend Security, Error Boundaries & Failure Handling
**Document ID:** `SPEC-DOC-176`  
**Classification:** Software Security & Fault Tolerance  
**Subsystem:** Error Handling (`frontend/src/components/ErrorBoundary.tsx`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Security Architecture

1. **Zero Client-Side Secret Storage:** The frontend contains no embedded credentials, API keys, or database passwords. All authentication (where configured) relies on secure session cookies or authorization headers.
2. **Safe Content Sanitization:** Technical reports and markdown exports are rendered via structured component trees without invoking raw `dangerouslySetInnerHTML`.
3. **CORS & Origin Isolation:** Backend FastAPI strictly binds to configured `SPECTAR_CORS_ORIGINS`.

### 2. Graceful Failure Recovery & Error Boundaries

1. **Root `ErrorBoundary`:** Catches uncaught React render exceptions, providing an aerospace-style system recovery dialog with diagnostic stack trace copy and retry actions.
2. **Backend Gateway Disconnection:** When the backend is offline, the interface displays a persistent warning banner (`GATEWAY_OFFLINE`), keeps the last valid telemetry snapshot visible in a muted "frozen" state, and executes background ping retries.
3. **Sensor Starvation Fallback:** When individual transducers drop out, affected gauges display `DISCONNECTED` without crashing parent dashboards.
