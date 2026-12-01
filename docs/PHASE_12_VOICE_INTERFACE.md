# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Voice Assistant User Interface, Component States & Interaction Quality
**Document ID:** `SPEC-DOC-190`  
**Classification:** Human-Machine Interface & UI Component Architecture  
**Subsystem:** Voice Assistant Widget (`frontend/src/components/voice/VoiceAssistantWidget.tsx`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. UI Component Architecture

The SPECTAR Voice Assistant is integrated directly into the Ground Control Station frame as a non-intrusive floating element:

```text
[Collapsed State]
Floating Capsule (Bottom Right): [S] SPECTAR VOICE (with cyan aura)

[Expanded Console State]
┌────────────────────────────────────────────────────────┐
│  ● SPECTAR VOICE INTELLIGENCE             [🔊]  [✕]   │
├────────────────────────────────────────────────────────┤
│                     ┌───────────┐                      │
│                     │  (MIC)    │                      │
│                     └───────────┘                      │
│           "Listening... (Say 'SPECTAR, ...')"          │
├────────────────────────────────────────────────────────┤
│ HEARD: "What is current RPM?"                          │
│ SPECTAR: "Current Austro AE330 crankshaft speed is     │
│ 2150 RPM. This reading is nominal."                    │
├────────────────────────────────────────────────────────┤
│ [What is RPM?] [Show oil pressure] [Any anomaly?] ...  │
├────────────────────────────────────────────────────────┤
│ [ Or type an aerospace query... ]            [ Ask ]   │
└────────────────────────────────────────────────────────┘
```

---

### 2. Interaction Lifecycle States

- **`IDLE`:** Floating pill waiting for wake phrase or click.
- **`LISTENING`:** Glowing red ring with real-time speech transcription.
- **`PROCESSING`:** Cyan spinner while the FastAPI backend resolves intents and queries tools.
- **`SPEAKING`:** Web speech synthesis audio playback with instant cancel/mute capability.
- **`CONFIRMING`:** Amber confirmation card for consequential commands.
