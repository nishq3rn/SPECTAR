# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Wake-Word Activation, Microphone Management & Privacy Controls
**Document ID:** `SPEC-DOC-183`  
**Classification:** Speech Interfaces & Wake-Word Architecture  
**Subsystem:** Voice Assistant (`voice_assistant/` & `frontend/src/services/voice/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Wake Phrase Specification

The canonical wake phrase is strictly:
**`"SPECTAR"`**

The activation engine matches `"SPECTAR"` case-insensitively, followed by an optional pause or immediate command (e.g. *"SPECTAR, what is the oil pressure?"*).

---

### 2. Dual-Mode Activation Architecture

To guarantee reliability across desktop, mission control workstations, and browser environments, SPECTAR implements dual-tier activation:

1. **Acoustic Wake-Word Activation:**
   - Client-side Web Speech continuous acoustic recognition.
   - When the user utters `"SPECTAR"`, the trigger callback immediately opens the voice assistant console and switches the status to `LISTENING`.
   - Audio is buffered only in volatile client memory during active speech; no continuous background audio is persisted to disk.

2. **Manual Physical Activation:**
   - Dedicated floating microphone button in the lower right viewport of the Ground Control Station.
   - Allows instant push-to-talk activation in noisy command center environments where acoustic wake words could false-trigger.
   - Full keyboard shortcut support (`Cmd+Shift+V` / `Ctrl+Shift+V`).

---

### 3. Privacy & Audio Buffer Security

1. **Explicit Visual Feedback:** When the microphone is active, a glowing pulsing red ring is displayed in the widget. No silent listening or hidden recording is permitted.
2. **Immediate Discard:** Captured audio streams are converted to text transcripts client-side and discarded immediately. Raw audio datagrams are never retained on the server.
3. **Mute Control:** A dedicated master mute toggle (`🔊` / `🔇`) instantly terminates active speech synthesis and detaches audio capture streams.
