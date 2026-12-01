# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Speech-to-Text Transcription & Natural Speech Ingestion
**Document ID:** `SPEC-DOC-184`  
**Classification:** Speech-to-Text Interfaces & Acoustic Modeling  
**Subsystem:** Voice Assistant (`frontend/src/services/voice/speechService.ts`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Ingestion Model & Technology Selection

SPECTAR utilizes the standardized **W3C Web Speech Recognition API** (`webkitSpeechRecognition` / `SpeechRecognition`) on the client side, coupled with a typed REST query ingestion endpoint (`POST /api/v1/voice/query`) on the FastAPI backend:

- **Low-Latency Streaming:** Interim speech results are streamed to the visual transcription panel in real time, allowing operators to visually verify what the system heard before execution.
- **Noise Rejection:** Background aircraft propeller noise and hangar echoes are mitigated via automatic gain control (AGC) and client-side acoustic noise suppression filters.
- **Fallback Natural Language Input:** In high-noise environments where microphone accuracy degrades below acceptable thresholds, an inline text field allows operators to type queries directly into the conversational pipeline without audio capture.

---

### 2. Error Recovery & Microphone Permission Handling

1. **Permission Denied (`not-allowed`):** Displays a clear user notice indicating that microphone access was declined in the browser, offering the text input fallback.
2. **Hardware Unavailable (`audio-capture`):** Gracefully identifies missing audio devices without throwing unhandled JavaScript runtime exceptions.
3. **Network Interruption (`network`):** When speech service network fails, the assistant switches to local text input mode.
