# PROJECT SPECTAR: SECURITY, RELIABILITY & TRACEABILITY SPECIFICATION

**Document ID:** SPECTAR-DOC-009  
**Phase:** Phase 0 (Problem Understanding, Requirements & System Architecture)  
**Classification:** Software Assurance & Security Specification  
**Revision:** 1.0.0  
**Date:** November 2026  

---

## 1. Safety-Critical Philosophy & Core Mandates

In unmanned aerospace propulsion monitoring, software failure carries direct operational risk:
- A false negative (failing to alarm during progressive loss of oil pressure) results in catastrophic engine seizure, loss of propulsion, and vehicle loss.
- A false positive (spuriously declaring emergency Return-To-Base during high-value reconnaissance) triggers unnecessary mission abort, payload degradation, and risk during emergency recovery.
- A silent failure (an AI model crashing or outputting `NaN` while the UI displays a default green "Healthy" dial) is catastrophic.

Project SPECTAR implements **fail-safe, deterministic, fault-tolerant software engineering** aligned with the principles of aerospace software assurance (RTCA DO-178C concepts tailored for ground station applications).

```mermaid
stateDiagram-v2
    [*] --> NOMINAL_MONITORING: Telemetry Valid & Twin Synced
    NOMINAL_MONITORING --> STALE_TELEMETRY: Packet Lag > 2.0s
    NOMINAL_MONITORING --> INFERENCE_DEGRADED: Model NaN / Out-of-Bounds
    NOMINAL_MONITORING --> CONVENTIONAL_FALLBACK: Physics Residual Unconverged
    STALE_TELEMETRY --> NOMINAL_MONITORING: Stream Resumed (< 2.0s lag)
    STALE_TELEMETRY --> EMERGENCY_DISCONNECT: Packet Lag > 10.0s
    INFERENCE_DEGRADED --> NOMINAL_MONITORING: Valid Residuals Restored
    CONVENTIONAL_FALLBACK --> NOMINAL_MONITORING: Convergence Restored
```

---

## 2. Configuration & Secret Management

### 2.1 Environment Variable Isolation
All application parameters are decoupled from source code using `pydantic-settings` with strict type validation.
- **Rule:** Zero hardcoded API keys, database paths, secret keys, or environment URLs in repository code.
- **File Hierarchy:**
  - `.env.example`: Publicly committed template with non-sensitive defaults and documentation for every variable.
  - `.env.local`: Local untracked developer override file (enforced in `.gitignore`).
  - `.env.production`: Sealed configuration deployed via secure environmental injection.

```bash
# Core Environment Template (.env.example)
SPECTAR_ENV=development
SPECTAR_DEBUG=false
SPECTAR_API_HOST=127.0.0.1
SPECTAR_API_PORT=8000
SPECTAR_CORS_ORIGINS=["http://localhost:5173", "http://127.0.0.1:5173"]

# Storage & Engine Paths
SPECTAR_DATA_ROOT=./data
SPECTAR_MODELS_DIR=./models
SPECTAR_SQLITE_PATH=./data/spectar.db

# Telemetry & Physics Constraints
SPECTAR_TELEMETRY_STALE_TIMEOUT_SEC=2.0
SPECTAR_RING_BUFFER_CAPACITY=3600
SPECTAR_TARGET_ENGINE=AUSTRO_E4P_AE330
```

---

## 3. Input Validation & Boundary Enforcement

### 3.1 Strict Schema Ingestion
All API payloads and telemetry packets are validated against Pydantic v2 schemas with strict field-level constraints:
- **Numerical Clamping:** Physical sensors are validated against physical possibility limits:
  - `rpm`: Must satisfy $0 \le \text{RPM} \le 7,000$.
  - `map_kpa`: Must satisfy $20.0 \le \text{MAP} \le 300.0\text{ kPa}$.
  - `cht_c`: Must satisfy $-50.0 \le \text{CHT} \le 300.0^\circ\text{C}$.
  - `oil_pressure_bar`: Must satisfy $0.0 \le \text{OilP} \le 12.0\text{ bar}$.
- **Type Coercion Prohibition:** Automatic string-to-float loose coercion is disabled in strict mode to prevent silent data corruption.
- **Path Traversal Protection:** File ingestion endpoints validate that all file references are strictly contained within authorized data subdirectories.

---

## 4. Telemetry Integrity & Stream Reliability

### 4.1 Stale Telemetry Detection
Telemetry arrival timestamps are checked against high-resolution wall-clock time:
$$\Delta t_{\text{lag}} = t_{\text{current}} - t_{\text{packet}}$$
- If $\Delta t_{\text{lag}} > 2.0\text{ seconds}$:
  - The telemetry state transitions immediately to `TELEMETRY_STALE`.
  - The UI displays an amber `DATA_LINK_STALE` badge.
  - Residual calculations and AI inference are paused to prevent stale predictions.
- If $\Delta t_{\text{lag}} > 10.0\text{ seconds}$:
  - System transitions to `DATA_LINK_LOST`.
  - An audible alert is triggered and emergency telemetry loss protocol activates.

### 4.2 Timestamp Monotonicity & Out-of-Order Packets
- Every telemetry packet must carry a strictly increasing sequence counter and timestamp.
- Out-of-order packets arriving with $t_{\text{packet}} < t_{\text{last\_processed}}$ are routed to a temporary 500ms resequencing jitter buffer.
- Duplicate packets are dropped immediately with an increment to `dropped_duplicate_counter`.

### 4.3 Missing Packet Interpolation Limits
- Isolated dropped packets ($\Delta t < 3.0\text{ s}$) are linearly interpolated for display smoothness, with the channel flagged as `INTERPOLATED`.
- Any drop lasting $\ge 3.0\text{ s}$ transitions the specific channel to `DROPPED` status. The physics model substitutes its own internal state estimate for that channel while explicitly notifying the residual engine.

---

## 5. Fail-Safe Diagnostic Principles

### 5.1 The Anti-Collapse Rule
> **MANDATE:** A failure in the AI model, an unhandled numerical exception (`NaN`, `Inf`), or an out-of-distribution input must NEVER collapse into a default "Healthy" status.

When an AI inference exception or numerical error occurs:
1. The anomaly score is set to `UNKNOWN`.
2. The health index is clamped to `DEGRADED_ASSURANCE`.
3. The system raises an immediate `DIAGNOSTIC_SERVICE_DEGRADED` advisory.
4. The system falls back seamlessly to **Deterministic Conventional Threshold Monitoring** (evaluating raw sensor values against EASA certified TCDS redlines).

### 5.2 Distinguishing Physical Violations from Statistical Suspicions
The UI and alarm manager maintain an absolute visual and operational distinction between:
- **Physical Redline Exceedance (`ALARM_REDLINE_BREACH`):** The measured sensor has exceeded a legally binding, certified EASA TCDS limit (e.g., $CHT > 140^\circ\text{C}$ on E4P). Immediate flight hazard.
- **Statistical Residual Anomaly (`ANOMALY_RESIDUAL_DRIFT`):** Sensors are inside certified redlines, but the physics residual deviates significantly from expected nominal behavior (e.g., $z_{\text{cht3}} = +4.2$). Developing degradation.

```mermaid
flowchart TD
    A[Telemetry Packet] --> B{Exceeds EASA Redline?}
    B -- Yes --> C[CRITICAL REDLINE ALARM<br>Certified Operating Limit Violated]
    B -- No --> D{Physics Residual z > 3.0?}
    D -- Yes --> E[CAUTION RESIDUAL DRIFT<br>Model-Predicted Developing Fault]
    D -- No --> F[NOMINAL OPERATION<br>Healthy & In Physics Bounds]
```

---

## 6. Audit Logging & Reproducibility

### 6.1 Structured JSON Audit Logs
All system events, state transitions, fault injections, and operator commands are written to asynchronous, structured JSON log files:
```json
{
  "timestamp": "2026-11-16T14:50:22.842Z",
  "level": "WARNING",
  "subsystem": "FAULT_DIAGNOSTICS",
  "event_type": "ANOMALY_DETECTED",
  "session_id": "sess_low_oil_902a",
  "details": {
    "anomaly_score": 0.884,
    "top_hypothesis": "INJECTOR_3_COKING",
    "top_contributor": "cht_3",
    "z_score": 4.12
  },
  "model_version": "lightgbm_v1.2.0_hash8f92b"
}
```

### 6.2 Model Provenance & Reproducible Random Seeds
Every trained model checkpoint (`.joblib`) must be accompanied by a companion `.json` manifest recording:
- Training dataset provenance and file hashes.
- Hyperparameter dictionary.
- Random seeds (fixed at `42` for all pipelines).
- Training git commit hash.
- Test set performance metrics (F1-score, ROC-AUC, RMSE).

---

## 7. Graceful Service Degradation & Resilience

```
+----------------------------------------------------------------------------------------------------+
|                                    DEGRADATION MATRIX                                              |
+---------------------+-----------------------------+------------------------------------------------+
| Failing Subsystem   | Impact on System            | Automated Recovery Action                      |
+---------------------+-----------------------------+------------------------------------------------+
| WebSocket Disconnect| UI stops receiving stream   | Frontend auto-reconnects with exponential delay|
| AI Inference Crash  | ML diagnostic scores lost   | Fallback to deterministic physical redlines    |
| 3D WebGL Crash      | 3D canvas context lost      | Automatic fallback to 2D vector schematic      |
| Parquet Read Error  | Historical search fails     | Surface error banner; active stream unaffected |
| Audio Synth Failure | Voice assistant silent      | Fallback to text chat transcript display       |
+---------------------+-----------------------------+------------------------------------------------+
```
