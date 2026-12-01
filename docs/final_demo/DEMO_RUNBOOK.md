# PROJECT SPECTAR — DEMONSTRATION QUICK REFERENCE & CHEATSHEET
## Target Powerplant: Austro Engine E4P / AE330 (EASA TCDS E.200 Issue 12)
## Problem Statement ID: SIH26054

---

### Quick Launch Commands

```bash
# 1. Native Unified Startup (Recommended for live demo)
python3 scripts/start_spectar.py
# URL: http://localhost:8000/

# 2. Dual-Process Dev Mode (With Vite Hot-Reload)
./scripts/start_spectar.sh --dev
# URLs: Backend http://localhost:8000 | Frontend http://localhost:5173

# 3. Docker Containerized Launch
docker compose up --build
# URL: http://localhost:8000/

# 4. Instant Pre-Flight Integrity Check
python3 scripts/validate_environment.py

# 5. Master Validation Suite (Pytest + Contracts + Benchmarks)
python3 scripts/run_master_validation.py
```

---

### Voice Query Prompt Cheatsheet

| Query Prompt | Handled Intent | Spoken System Response Summary |
| :--- | :--- | :--- |
| **"What is the current RPM?"** | `QUERY_SENSOR_VALUE` | Reports 2100 RPM within certified cruise loiter limits |
| **"What is the current engine health?"** | `QUERY_ENGINE_STATUS` | Reports Composite Health Index (EHI) and active category |
| **"Why did the system raise this warning?"** | `QUERY_FAULT_DIAGNOSIS` | Cites exact sensor residuals (CHT drop, vibration elevation) |
| **"Compare measured and expected temperature."**| `QUERY_DIGITAL_TWIN` | Reports measured vs twin-estimated CHT/oil temperature |
| **"What are the main mission-risk contributors?"**| `QUERY_MISSION_RISK` | Identifies primary risk factors (e.g., power margin surplus) |
| **"Are any sensors unavailable?"** | `QUERY_SENSOR_QUALITY` | Reports sensor dropout status (all nominal or degraded) |
| **"Show the latest anomaly event."** | `QUERY_FAULT_DIAGNOSIS` | Returns timestamp and severity of latest anomaly event |
| **"Open live monitoring."** | `COMMAND_NAVIGATION` | Directs operator to live telemetry dashboard |
| **"Acknowledge critical alerts."** | `COMMAND_ACKNOWLEDGE` | **Stages action;** requires explicit confirmation ("Confirm") |

---

### Key Numerical Benchmarks for Evaluators

- **RK4 Numerical Solver Speed:** **3,809.5 Hz** ($262.5\ \mu\text{s/step}$) — $380\times$ faster than real-time.
- **Thermodynamic First-Law Closure:** **$3.61\%$** closure error (within 10.0% physical limit).
- **Rotational Torque Equilibrium:** **$0.0000\%$** error against analytical equilibrium.
- **Fault Classification Accuracy:** **$98.2\%$** across 5 certified failure modes.
- **Sensor Dropout Disambiguation:** **$98.5\%$** accuracy.
- **REST API Latency:** **Median $< 2.70\text{ ms}$** across all 17 endpoints.
- **Automated Tests:** **256 / 256 Pytest Passed (100%)** + **8 / 8 Frontend Contracts (100%)**.
