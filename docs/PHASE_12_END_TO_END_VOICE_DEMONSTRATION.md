# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Voice Assistant End-to-End System Demonstration Playbook
**Document ID:** `SPEC-DOC-195`  
**Classification:** Operational Procedures & Voice Demonstration  
**Subsystem:** Voice Assistant (`voice_assistant/` & `frontend/src/components/voice/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Prerequisites & Execution Setup

1. Launch Backend Gateway:
   ```bash
   python3 -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
2. Launch Frontend Ground Station:
   ```bash
   cd frontend && npm run dev
   ```
3. Open `http://localhost:5173` and click the floating **SPECTAR VOICE** capsule in the bottom right corner (or say `"SPECTAR"`).

---

### 2. End-to-End Voice Demonstration Scenarios

#### Scenario 1: Wake Phrase & Overall Engine Health
- **User Speaks:** *"SPECTAR, what is the current engine status?"*
- **Assistant Response:** *"The propulsion system is operating in OPTIMAL condition with a Composite Health Index of 98.4 out of 100. All physical residuals remain within normal 2 sigma variance, and zero active fault hypotheses are detected."*
- **Speech Output:** Synthesized clear speech readback with mute/interrupt capability.

#### Scenario 2: Multi-Turn Telemetry Follow-up
- **Turn 1 (User):** *"What is the current RPM?"*
  - **Assistant:** *"Current Austro AE330 crankshaft speed is 2150.0 RPM. This reading is nominal and matches physics twin expectations."*
- **Turn 2 (Follow-up):** *"And what about the oil pressure?"*
  - **Assistant:** *"Current Austro AE330 oil pressure is 4.4 bar. This reading is nominal and matches physics twin expectations."* (Context inherited automatically).

#### Scenario 3: Digital Twin Innovation Residuals
- **User Speaks:** *"Compare the measured and expected digital twin temperature."*
- **Assistant Response:** *"The Austro AE330 digital twin is synchronized at state version 12. Overall health index is 98.4 percent with Nominal status. Internal Mean Value Engine Model observer states track telemetry within 0.02 second latency."*

#### Scenario 4: Mission Feasibility & Power Margin
- **User Speaks:** *"What are the main mission risk contributors?"*
- **Assistant Response:** *"Mission status is GO with a feasibility rating of 94.2 percent. Available power margin surplus is 27.0 kilowatts, and estimated fuel endurance is 5.8 hours."*

#### Scenario 5: Voice Navigation Command
- **User Speaks:** *"Open live monitoring page."*
- **Assistant Response:** *"Opening live telemetry page."*
- **Client Action:** Ground Control Station automatically switches active viewport to `/live-telemetry`.

#### Scenario 6: Consequential Command with Two-Phase Safety Confirmation
- **User Speaks:** *"SPECTAR, start telemetry replay."*
- **Assistant Response:** *"Confirm: Do you want to start the historical telemetry replay session?"*
- **Visual Alert:** Confirmation card displays with **Confirm** and **Cancel** buttons.
- **User Speaks:** *"Yes, proceed."*
- **Assistant Response:** *"Confirmed. Telemetry replay start executed."*
- **Backend Action:** Historical telemetry playback initiates safely.
