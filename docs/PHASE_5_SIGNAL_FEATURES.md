# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Signal-Domain Dynamics, Waveform Factors & Conditional Spectral Analysis
**Document ID:** `SPEC-DOC-058`  
**Classification:** Signal Processing & Vibration Engineering Specification  
**Subsystem:** Machine Learning / Feature Engineering (`ml/features/signal_features.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 16, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Signal Processing Engineering Principles

Mechanical rotating assemblies, crankshaft journal bearings, valve trains, and turbocharger compressor wheels generate characteristic vibration and flutter signatures. 

In aerospace monitoring, signal analysis must address two operational challenges:
1. **Dimensionless Waveform Invariance:** Features must capture changes in signal shape and impulsiveness independently of overall load or amplitude scaling.
2. **Sampling-Bounded Spectral Execution:** Fast Fourier Transform (FFT) analysis is thermodynamically and mathematically meaningless on low-rate ($1.0\,\text{Hz}$) general aviation telemetry (Nyquist limit $0.5\,\text{Hz}$), but highly informative on high-rate ($100\,\text{Hz}$) vibration testbeds.

The **SPECTAR Signal-Domain Subsystem** implements dimensionless time-domain waveform moments and conditional frequency-domain spectral analysis bounded by the Nyquist criterion.

---

### 2. Time-Domain Statistical Waveform Moments

Given a causal sliding window of sensor observations $\{x_0, x_1, \dots, x_{W-1}\}$:

#### 2.1 Root Mean Square (RMS)
Measures the overall energy content of the oscillating component:
$$\text{RMS}[k] = \sqrt{\frac{1}{W} \sum_{i=0}^{W-1} x^2[k-i]}$$

#### 2.2 Peak Amplitude
Captures maximum instantaneous excursion:
$$\text{Peak}[k] = \max_{0 \le i < W} |x[k-i]|$$

#### 2.3 Mean Absolute Value
Linear average amplitude:
$$\bar{x}_{\text{abs}}[k] = \frac{1}{W} \sum_{i=0}^{W-1} |x[k-i]|$$

#### 2.4 Crest Factor
Ratio of peak to effective energy. Highly sensitive to isolated mechanical impacts, bearing race spalls, or localized piston ring scuffing:
$$C_{\text{factor}}[k] = \frac{\text{Peak}[k]}{\max(\text{RMS}[k], 10^{-6})}$$
For a pure Gaussian noise signal, $C_{\text{factor}} \approx 3.0$. Discrete impacts cause $C_{\text{factor}} > 6.0$.

#### 2.5 Shape Factor
Ratio of RMS to mean absolute value. Quantifies distortion of the waveform probability distribution:
$$S_{\text{factor}}[k] = \frac{\text{RMS}[k]}{\max(\bar{x}_{\text{abs}}[k], 10^{-6})}$$
For a pure sinusoid, $S_{\text{factor}} = \frac{\pi}{2\sqrt{2}} \approx 1.11$.

#### 2.6 Impulse Factor
Ratio of peak amplitude to mean absolute value:
$$I_{\text{factor}}[k] = \frac{\text{Peak}[k]}{\max(\bar{x}_{\text{abs}}[k], 10^{-6})}$$

#### 2.7 Kurtosis (Fourth Standardized Moment)
Measures the heavy-tailed impulsiveness of the distribution:
$$\text{Kurtosis}[k] = \frac{\frac{1}{W} \sum_{i=0}^{W-1} \big(x[k-i] - \bar{x}\big)^4}{\left(\frac{1}{W} \sum_{i=0}^{W-1} \big(x[k-i] - \bar{x}\big)^2\right)^2} - 3.0$$
A normal continuous operating state has excess kurtosis $\approx 0$. Developing bearing defects or combustion misfire produce sharp transient spikes driving kurtosis to $> 4.0$.

---

### 3. Conditional Frequency-Domain Spectral Analysis

#### 3.1 Sampling Rate Gating (Nyquist Protection)
Spectral analysis is conditionally executed based on the verified sampling frequency $f_s$:
$$\text{Execution Status} = \begin{cases} \text{COMPUTED} & \text{if } f_s \ge 10.0\,\text{Hz} \text{ and } N \ge 16 \\ \text{SKIPPED\_LOW\_SAMPLING\_RATE} & \text{if } f_s < 10.0\,\text{Hz} \end{cases}$$
Executing FFT on $1.0\,\text{Hz}$ telemetry introduces severe spectral leakage and aliasing that corrupts AI models. For $1.0\,\text{Hz}$ sources, spectral columns are safely populated with $0.0$ and flagged with `is_spectral_valid = 0.0`.

#### 3.2 Spectral Centroid & Dominant Frequency
When $f_s \ge 10.0\,\text{Hz}$, a Hanning-windowed discrete Fourier transform is computed:
$$X[m] = \sum_{n=0}^{N-1} x[n] \cdot w[n] \cdot e^{-j 2\pi m n / N}$$
where $w[n] = 0.5\big(1 - \cos(2\pi n / (N-1))\big)$.

The **Spectral Centroid** (frequency center of gravity) is calculated as:
$$f_{\text{centroid}} = \frac{\sum_{m=1}^{M} f_m \cdot |X[m]|}{\sum_{m=1}^{M} |X[m]|}$$
An upward shift in spectral centroid indicates high-frequency mechanical rattle, bearing wear, or cavitation flutter.

---

### 4. Verification & Testing

Both time-domain moments and conditional FFT gating were verified in `test_signal_domain_features`:
- Synthetic sinusoidal waveforms correctly produced non-zero RMS, Shape, and Crest factors.
- Inputs with $f_s = 1.0\,\text{Hz}$ cleanly returned `is_spectral_valid = 0.0` without throwing runtime exceptions.
- Inputs with $f_s = 100.0\,\text{Hz}$ computed valid spectral centroids $> 0.0\,\text{Hz}$ and dominant frequency peaks.
