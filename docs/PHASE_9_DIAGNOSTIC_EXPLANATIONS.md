# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Explainable AI & Human-Interpretable Diagnostic Narratives
**Document ID:** `SPEC-DOC-135`  
**Classification:** Explainable Artificial Intelligence (XAI) & Operator Interface  
**Subsystem:** Diagnostic Layer / Explanations (`diagnostics/explanations/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Human-in-the-Loop Transparency

In UAV flight control stations and maintenance hangars, black-box classification outputs (e.g. `FAULT_RAD_FOULING: 0.89`) are unacceptable. Flight operators and propulsion technicians must know:
1. **What physical parameters caused this diagnosis?**
2. **What physics observer residual was observed?**
3. **What evidence contradicted the hypothesis?**
4. **What immediate contingency procedure is recommended in the Pilot Operating Handbook (POH)?**

---

### 2. Explanation Architecture & Structure

```
[ EngineHealthAssessment / FaultHypothesis ]
                     │
                     ▼
       [ DiagnosticExplainer Engine ]
                     │
         ┌───────────┴───────────┐
         ▼                       ▼
[ Operational Narrative ]  [ Evidence Attribution Breakdown ]
- High-level synopsis      - Supporting evidence items with weights
- Subsystem health state   - Conflicting evidence items
- Rate of degradation      - Feature values & z-scores
- POH action recommendation - Model IDs & equation references
```

---

### 3. Sample Generated Diagnostic Explanation

```json
{
  "hypothesis_id": "HYP_FAULT_OIL_PRESS_LOSS_49F1",
  "fault_code": "FAULT_OIL_PRESS_LOSS",
  "fault_name": "Oil Delivery Pressure Loss",
  "state": "CONFIRMED_BY_EVIDENCE",
  "confidence": 0.9412,
  "explanation_narrative": "Fault Hypothesis 'Oil Delivery Pressure Loss' is currently CONFIRMED_BY_EVIDENCE with calibrated confidence 94.1%. Subsystem 'LUBRICATION' evaluated with severity EMERGENCY. First detected at t=140.0s and persisted across 4 continuous frames. Key supporting indicator: Critical oil delivery index collapse: 1.42 bar/kRPM (limit: >= 2.0 bar/kRPM at 2400 RPM). Recommended action: Reduce engine power immediately to minimum flight power; execute emergency landing checklist.",
  "evidence_breakdown": {
    "total_evidence_count": 3,
    "supporting_count": 2,
    "conflicting_count": 1,
    "supporting_evidence": [
      {
        "source": "PHYSICS_RESIDUAL",
        "confidence": 0.96,
        "weight_fraction": 0.52,
        "description": "Critical oil delivery index collapse: 1.42 bar/kRPM (limit: >= 2.0 bar/kRPM at 2400 RPM)."
      },
      {
        "source": "AI_FAULT_CLASSIFIER",
        "confidence": 0.88,
        "weight_fraction": 0.31,
        "description": "AI Fault Classifier (RandomForest_v1) predicted OIL_PRESSURE_LOSS with confidence 88.0%."
      }
    ],
    "conflicting_evidence": [
      {
        "source": "PHYSICS_RESIDUAL",
        "confidence": 0.65,
        "weight_fraction": 0.17,
        "description": "Oil temperature normal (85.2 C), contradicts acute bearing friction breakdown."
      }
    ]
  },
  "recommended_action": "Reduce engine power immediately to minimum flight power; execute emergency landing checklist."
}
```

---

### 4. Implementation Reference

Implemented in [diagnostics/explanations/diagnostic_explainer.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/explanations/diagnostic_explainer.py) and [diagnostics/explanations/evidence_summary.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/explanations/evidence_summary.py).
