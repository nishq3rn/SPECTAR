# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Anomaly Detection Models, Baseline Comparisons & Threshold Calibration
**Document ID:** `SPEC-DOC-069`  
**Classification:** Machine Learning & Unsupervised Anomaly Detection Specification  
**Subsystem:** Machine Learning / Anomaly Detection (`ml/anomaly_detection/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. The Anomaly Detection Imperative in Aviation

In civil aviation and military MALE UAV operations:
1. **Rarity of In-Flight Failure Data:** Catastrophic engine failures occur rarely (catastrophic in-flight shutdown rate $< 1 \times 10^{-5}$ per flight hour). A model requiring tens of thousands of real catastrophic failure samples cannot be deployed in practice.
2. **Unanticipated Failure Modes:** Supervised classifiers can only recognize known, pre-labeled failure patterns. An unmodeled mechanical or thermal defect (e.g., novel fuel cavitation or uncharacteristic electronic throttle stiction) will bypass a supervised classifier.
3. **The Unlabeled Observation Fallacy:** As codified in Project SPECTAR, an unlabeled flight observation is **not** automatically guaranteed to be pristine. Operational flight datasets contain minor sensor glitches, pilot training maneuvers, and environmental buffeting.

The **SPECTAR Anomaly Detection Subsystem** establishes semi-supervised and unsupervised algorithms trained strictly on validated nominal flight envelopes, detecting deviations from healthy engine physics.

---

### 2. Algorithmic Portfolio & Mathematical Formulations

```
+----------------------------------------------------------------------------------------------------+
|                               SPECTAR ANOMALY DETECTION MODEL HIERARCHY                            |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  [ BASELINE 1: Robust Statistical Z-Score / Mahalanobis Detector ]                                 |
|  - Computes channel-wise normalized deviation from nominal regime baseline:                        |
|    z_j[k] = (x_j[k] - mu_j) / (sigma_j + eps)                                                      |
|  - Aggregates multi-channel Euclidean distance: D^2[k] = sum(z_j^2)                                |
|  - Establishes deterministic, transparent, zero-hyperparameter benchmark                           |
|                                                                                                    |
|  [ ADVANCED 1: Tree-Based Isolation Forest (SpectarIsolationForest) ]                              |
|  - Sub-samples feature space and isolates anomalies using random binary partition trees           |
|  - Anomaly score s(x, n) = 2^(- E(h(x)) / c(n))                                                    |
|  - Normalizes score to S in [0, 100]; robust to non-linear correlations & outliers                 |
|                                                                                                    |
|  [ ADVANCED 2: Margin-Based One-Class Support Vector Machine (SpectarOneClassSVM) ]                |
|  - Fits non-linear RBF kernel boundary tightly enclosing nominal training samples                  |
|  - Effective for clean, unimodal steady-state cruise envelopes                                     |
|                                                                                                    |
|  [ ADVANCED 3: Deep Bottleneck Autoencoder (SpectarVectorizedAutoencoder) ]                        |
|  - Encodes D-dimensional telemetry into compressed latent bottleneck (D -> 32 -> 8)               |
|  - Decodes latent state back to reconstructed telemetry (8 -> 32 -> D)                             |
|  - Reconstructed error e[k] = ||x[k] - x_hat[k]||^2                                                |
|  - Instantaneous local explainability: Channel error e_j = (x_j - x_hat_j)^2 pinpoints fault       |
+----------------------------------------------------------------------------------------------------+
```

#### 2.1 Robust Statistical Deviation Baseline (`StatisticalZScoreAnomalyDetector`)
Given training fold nominal mean vector $\boldsymbol{\mu}$ and standard deviation vector $\boldsymbol{\sigma}$:
$$z_j[k] = \frac{x_j[k] - \mu_j}{\sigma_j + \epsilon}, \quad D^2[k] = \frac{1}{M}\sum_{j=1}^M z_j^2[k]$$
The threshold $\tau_{\text{stat}}$ is calibrated to the $95^{\text{th}}$ or $99^{\text{th}}$ percentile of nominal validation data.

#### 2.2 Isolation Forest (`SpectarIsolationForest`)
Constructs an ensemble of $N_{\text{trees}} = 100$ isolation trees:
$$s(\mathbf{x}, n) = 2^{-\frac{\mathbb{E}(h(\mathbf{x}))}{c(n)}}$$
where $h(\mathbf{x})$ is the path length to isolate sample $\mathbf{x}$, and $c(n)$ is the average path length of unsuccessful searches in a Binary Search Tree of $n$ samples:
$$c(n) = 2\left(\ln(n - 1) + 0.5772156649\right) - \frac{2(n - 1)}{n}$$
Samples with short path lengths ($s \rightarrow 1.0$) require few splits to isolate, signaling anomalous behavior.

#### 2.3 Deep Bottleneck Autoencoder (`SpectarVectorizedAutoencoder`)
A symmetric feed-forward autoencoder trained with mean squared error reconstruction loss on nominal operating data:
$$\mathcal{L}_{\text{AE}}(\mathbf{W}, \mathbf{b}) = \frac{1}{N}\sum_{k=1}^N \sum_{j=1}^D \left(x_j[k] - g_j\Big(f(\mathbf{x}[k])\Big)\right)^2$$
Because the autoencoder has only experienced nominal thermodynamic relationships, it cannot accurately reconstruct anomalous states (e.g., injector coking where fuel drops while throttle is high), causing a sharp spike in reconstruction error:
$$S_{\text{recon}}[k] = \sum_{j=1}^D \left(x_j[k] - \hat{x}_j[k]\right)^2$$

---

### 3. Threshold Calibration & Group-Aware Validation

The decision boundary threshold $\tau$ must **never** be selected by maximizing test set performance. SPECTAR enforces a strict two-stage threshold calibration protocol (`ml/anomaly_detection/threshold_calibration.py`):
1. **Nominal Validation Envelope:** The model is fitted strictly on the training partition ($80\%$ of nominal flights/scenarios).
2. **Validation Quantile Search:** The threshold $\tau$ is computed on the independent validation partition ($20\%$ of nominal flights) to achieve a targeted nominal false alarm rate $\le 1.0\%$:
   $$\tau = \text{Quantile}\left(\{S_{\text{val}}[k]\}_{k=1}^{N_{\text{val}}}, 1.0 - \text{FAR}_{\text{target}}\right)$$
3. **Untouched Evaluation:** The finalized threshold $\tau$ is locked and evaluated on completely untouched holdout test groups containing verified anomalies.

---

### 4. Anomaly Output Contract

Every anomaly model exposes the standardized method:
```python
output = model.predict_anomaly(telemetry_df)
```
returning:
- `is_anomaly`: Boolean decision flag ($S > \tau$).
- `anomaly_score`: Continuous normalized anomaly index $\in [0, 100]$.
- `threshold_used`: Locked numerical threshold $\tau$.
- `top_contributing_channels`: Top 3 sensor channels with largest reconstruction or deviation error.
- `explanation`: Engineering-language description of the anomalous behavior.
