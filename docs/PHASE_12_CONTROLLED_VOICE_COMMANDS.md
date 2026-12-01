# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Controlled Voice Commands, Safety Separation & Confirmation Protocols
**Document ID:** `SPEC-DOC-191`  
**Classification:** Operational Safety & Command Execution  
**Subsystem:** Command Registry & Safety Manager (`voice_assistant/commands/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Command Safety Classification

Voice commands in SPECTAR are divided into two distinct safety tiers:

1. **Low-Risk Read-Only & Navigation Commands:**
   - Examples: *"Open live monitoring"*, *"Go to digital twin"*, *"Show fault diagnosis"*, *"Open reports"*.
   - **Behavior:** Dispatched immediately to the client-side router (`onNavigate(pageId)`). Zero modification of engine states or telemetry ingestion.

2. **Consequential Operational Commands:**
   - Examples: *"Start replay"*, *"Stop replay"*, *"Reset session"*.
   - **Behavior:** Staged into a `PENDING_CONFIRMATION` holding state. The assistant responds with an explicit audible confirmation challenge: *"Confirm: Do you want to start the telemetry replay session?"*
   - Execution is blocked until the operator gives an explicit affirmative response (*"Yes"*, *"Confirm"*, or clicks the UI confirm button).

---

### 2. Authorization & Bypass Prevention

Voice commands can never bypass backend access control. All tool requests pass through existing FastAPI dependency injection checks. Speech recognition transcripts are treated as untrusted user inputs, strictly parsed against predefined intent patterns.
