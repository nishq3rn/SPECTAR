# PROJECT SPECTAR — DEVELOPER & SYSTEMS INTEGRATION GUIDE
## Document Identifier: `DEVELOPER_GUIDE.md`
## Title: Architecture, Code Organization, Testing & Extension Guide
## System: AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction and Mission Reliability of Aero-Piston Engines in MALE UAVs
## Target Powerplant: Austro Engine E4P / AE330 (EASA TCDS E.200 Issue 12)
## Version: 1.0.0
## Date: 2026-11-18

---

### 1. Developer Environment Provisioning

#### Prerequisites
- **Python:** 3.10 to 3.14 (tested and verified on Python 3.14.7 arm64)
- **Node.js:** >= 20.0.0 LTS (tested on Node v24.21.0)
- **npm:** >= 10.0.0 (tested on npm 11.19.0)
- **Git:** Standard version control

#### Initial Setup
```bash
# 1. Clone or navigate to the repository
cd "aero piston fault prediction"

# 2. Configure environment variables
cp .env.example .env

# 3. Install Python backend dependencies
pip install -r backend/requirements.txt

# 4. Install Frontend dependencies
cd frontend && npm install && cd ..

# 5. Run the automated pre-flight integrity audit
python3 scripts/validate_environment.py
```

---

### 2. Dual-Process Development Workflow

During active development, run both the backend API server and the frontend Vite development server concurrently with hot-reloading:

```bash
./scripts/start_spectar.sh --dev
```
- **Backend API:** `http://127.0.0.1:8000` (auto-reloads on Python file edits)
- **Interactive Swagger Docs:** `http://127.0.0.1:8000/docs`
- **Frontend Vite Client:** `http://127.0.0.1:5173` (Hot Module Replacement active)
- Vite automatically proxies `/api`, `/health`, and `/ws` requests to `http://127.0.0.1:8000`.

---

### 3. Automated Testing & Quality Assurance

SPECTAR mandates a 3-tier testing gate before any code changes can be landed:

#### 3.1 Python Master Regression Suite (256 Tests)
```bash
python3 -m pytest tests/ -q
```
Covers API routes, Runge-Kutta 4 numerical ODE conservation, First-Law thermodynamics, circular buffer boundaries, Dempster-Shafer belief fusion, sensor dropout disambiguation, and voice intent classification.

#### 3.2 Frontend Contract & Schema Validation (8 Contracts)
```bash
node frontend/tests/test_frontend_contracts.mjs
```
Validates strict schema synchronization between backend Pydantic models and frontend TypeScript interfaces, verifying fields, data types, and status enumerations.

#### 3.3 End-to-End Benchmarks & Master Validation Pipeline
```bash
python3 scripts/run_master_validation.py
```
Executes the complete test suite, contract validation, and empirical benchmark scenarios in a single automated pass (typically under 4.0 seconds total).

---

### 4. How to Integrate a New Machine Learning Model

To add or update an AI diagnostic model:
1. **Train Model:** Train using scikit-learn or PyTorch, ensuring feature inputs conform to the 18-element normalized engine state vector (`ml/feature_extraction.py`).
2. **Serialize Artifact:** Save as a versioned `.joblib` file into `artifacts/models/validated/`:
   ```python
   import joblib
   joblib.dump(model, "artifacts/models/validated/SPECTAR_NEW_MODEL_V1.0.joblib")
   ```
3. **Register in Model Registry:** Add model metadata, input shape assertion, and wrapper class in `ml/model_registry.py`.
4. **Update Pre-Flight Validator:** Add the filename to `required_models` in `scripts/validate_environment.py`.
5. **Run Verification:** Execute `python3 scripts/validate_environment.py` and `python3 -m pytest tests/ml/`.

---

### 5. How to Add a New Telemetry Channel

1. **Update YAML Schema:** Add the sensor definition, physical units, sampling rate, and certified min/max bounds in `configs/telemetry_schema.yaml`.
2. **Update Pydantic Model:** Add the attribute to `EngineStateVector` in `backend/app/schemas/telemetry.py`.
3. **Update TypeScript Interface:** Add the matching property in `frontend/src/types/api.ts`.
4. **Run Contract Tests:** Execute `node frontend/tests/test_frontend_contracts.mjs` to ensure contract synchronization.
5. **Add UI Display:** Display the new measurement in `frontend/src/components/digital_twin/EngineSchematic.tsx` or `LiveMonitoringPage.tsx`.

---

### 6. Code Style & Architectural Constraints

1. **No External Network Dependencies:** All core computation (physics ODEs, ML inference, diagnostic fusion) must run locally on the host CPU. Never introduce dependencies requiring remote cloud connectivity.
2. **Deterministic Fallbacks:** The voice interface must rely on deterministic regex/keyword parsing (`voice_assistant/intent_classifier.py`), never unpredictable external LLMs.
3. **Strict Unit Annotations:** All variables representing physical values must include unit suffixes in code and docstrings (e.g., `pressure_bar`, `temp_c`, `speed_rpm`, `power_kw`).
4. **No Certification Overreach:** Never write code claiming airborne flight certification (DO-178C Level A/B certification) or autopilot flight-control actuation. SPECTAR is an engineering decision-support prototype.
