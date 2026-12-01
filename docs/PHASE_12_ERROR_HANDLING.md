# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Voice Assistant Error Handling, Fallback Modes & Fault Tolerance
**Document ID:** `SPEC-DOC-192`  
**Classification:** Fault Tolerance & Exception Handling  
**Subsystem:** Voice Error Management (`voice_assistant/routing/` & `speechService.ts`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Failure Modes & Graceful Fallbacks

| Failure Mode | Root Cause | System Response | Operator Guidance |
|---|---|---|---|
| **Microphone Permission Denied** | Browser security prompt declined | Switches immediately to text query input mode. | *"Microphone access declined. You can type queries directly in the console."* |
| **Speech API Unsupported** | Non-standard browser engine | Disables audio capture without crashing. | Shows fallback text input console. |
| **Backend Timeout** | Gateway latency > 4.5s | Aborts request and logs diagnostic code. | *"The SPECTAR backend service timed out. Please check network connectivity."* |
| **Ambiguous Intent** | Noise or unrecognized phrasing | Returns clarifying prompt. | *"I did not recognize that query. You can ask for engine status, telemetry, or navigation."* |
| **Expired Confirmation** | User did not confirm within 30s | Automatically purges pending action. | *"Confirmation timed out. Action cancelled for safety."* |
