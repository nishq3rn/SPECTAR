# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Text-to-Speech Synthesis, Pronunciation Modeling & Audio Feedback
**Document ID:** `SPEC-DOC-189`  
**Classification:** Speech Synthesis & Audio Interfaces  
**Subsystem:** Voice Assistant Speech Output (`frontend/src/services/voice/speechService.ts`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Speech Synthesis Architecture

SPECTAR integrates the standard **W3C Web Speech Synthesis API** (`window.speechSynthesis`) to vocalize generated technical responses:

- **Voice Selection:** Automatically selects clear natural English voices (e.g. `Samantha`, `Google US English`, or natural system synthesized voices).
- **Pitch & Cadence:** Tuned to a rate of 1.05x and pitch of 1.0 for efficient audio communication without sounding rushed.
- **Audio Pre-processing:** Strips markdown code fences, asterisks, and technical JSON formatting before vocalization.
- **Immediate Interruption:** If the operator clicks the microphone or triggers a new query while speech is active, previous audio is immediately cancelled (`window.speechSynthesis.cancel()`), preventing queue buildup.
- **Master Mute:** Complete mute toggle in the voice widget allows silent operation with visual text only.
