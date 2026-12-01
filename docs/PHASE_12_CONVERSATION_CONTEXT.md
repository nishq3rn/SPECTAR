# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Conversation Context Management & Short-Term Memory
**Document ID:** `SPEC-DOC-186`  
**Classification:** Conversational State Machines & Session Memory  
**Subsystem:** Voice Assistant Context Store (`voice_assistant/context/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. State Memory Architecture

The `ConversationContextManager` maintains short-term conversational context across user turns:

- **Entity Retention:** Remembers the last queried sensor channel (e.g. `engine_speed_rpm`) and subsystem (e.g. `lubrication`). Follow-up questions like *"And what about oil pressure?"* or *"Is that reading nominal?"* inherit previous parameters without requiring the operator to re-specify engine ID or units.
- **Session Lifespan & TTL:** Context expires after 300 seconds of inactivity to prevent stale parameters from corrupting subsequent mission queries.
- **Active Navigation Tracking:** Updates `current_page` when navigation commands execute, enabling page-aware context lookups.

---

### 2. Two-Phase Command Commit State Machine

To prevent accidental execution of consequential operations (such as replaying telemetry during flight monitoring), the context manager tracks pending confirmations:

```text
[IDLE STATE]
    │
    ▼ (Consequential Utterance: "Start telemetry replay")
[PENDING CONFIRMATION STATE] (TTL: 30 seconds)
    ├── User says "Yes" / "Confirm" ──> [EXECUTE ACTION] ──> [IDLE]
    ├── User says "No" / "Cancel"   ──> [ABORT ACTION]   ──> [IDLE]
    └── Timeout (> 30s elapsed)     ──> [AUTO-EXPIRE]    ──> [IDLE]
```
