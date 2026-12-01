"""
PROJECT SPECTAR - Signal-Domain Feature Extraction Subsystem
Calculates time-domain vibration waveform moments and conditional frequency-domain metrics.
"""

from typing import Optional, Dict
import numpy as np
import pandas as pd


class SignalDomainFeatureExtractor:
    """Computes time-domain statistical moments and conditional spectral features."""

    @staticmethod
    def compute_time_domain_moments(series: pd.Series, window: int = 20) -> pd.DataFrame:
        """
        Calculates higher-order time-domain signal processing moments:
        - RMS
        - Peak Amplitude
        - Crest Factor: peak / rms
        - Shape Factor: rms / mean(|x|)
        - Impulse Factor: peak / mean(|x|)
        - Kurtosis: 4th moment (impulsive knock / bearing impact indicator)
        """
        out = pd.DataFrame(index=series.index)
        s = series.fillna(0.0)

        # 1. Rolling RMS
        sq = s ** 2
        rms = np.sqrt(sq.rolling(window=window, min_periods=2).mean()).clip(lower=1e-6)
        out["rms"] = rms

        # 2. Rolling Peak
        peak = s.abs().rolling(window=window, min_periods=2).max()
        out["peak"] = peak

        # 3. Rolling Mean Absolute Value
        abs_mean = s.abs().rolling(window=window, min_periods=2).mean().clip(lower=1e-6)

        # 4. Dimensionless Waveform Factors
        out["crest_factor"] = (peak / rms).fillna(1.0)
        out["shape_factor"] = (rms / abs_mean).fillna(1.0)
        out["impulse_factor"] = (peak / abs_mean).fillna(1.0)

        # 5. Kurtosis
        out["kurtosis"] = s.rolling(window=window, min_periods=4).kurt().fillna(0.0)

        return out

    @staticmethod
    def compute_spectral_features(
        values: np.ndarray,
        sampling_rate_hz: float = 100.0,
    ) -> Dict[str, float]:
        """
        Computes frequency-domain spectral centroid and dominant frequency.
        ONLY valid when sampling_rate_hz >= 10.0 Hz.
        """
        if sampling_rate_hz < 10.0 or len(values) < 16:
            return {
                "spectral_centroid_hz": 0.0,
                "dominant_frequency_hz": 0.0,
                "spectral_energy": 0.0,
                "is_spectral_valid": 0.0,
            }

        # Apply Hanning window
        n = len(values)
        window = np.hanning(n)
        windowed = (values - np.mean(values)) * window

        # Compute one-sided FFT
        fft_vals = np.abs(np.fft.rfft(windowed))
        freqs = np.fft.rfftfreq(n, d=1.0 / sampling_rate_hz)

        # Spectral energy
        energy = float(np.sum(fft_vals ** 2))

        # Dominant frequency
        dom_idx = int(np.argmax(fft_vals[1:])) + 1 if len(fft_vals) > 1 else 0
        dom_freq = float(freqs[dom_idx]) if dom_idx < len(freqs) else 0.0

        # Spectral centroid: sum(f * A) / sum(A)
        sum_amp = np.sum(fft_vals)
        centroid = float(np.sum(freqs * fft_vals) / sum_amp) if sum_amp > 1e-6 else 0.0

        return {
            "spectral_centroid_hz": centroid,
            "dominant_frequency_hz": dom_freq,
            "spectral_energy": energy,
            "is_spectral_valid": 1.0,
        }

    @classmethod
    def extract_signal_suite(
        cls,
        df: pd.DataFrame,
        target_column: Optional[str] = None,
        sampling_rate_hz: float = 1.0,
    ) -> pd.DataFrame:
        """Extracts complete signal-domain suite for vibration or high-frequency channels."""
        out = pd.DataFrame(index=df.index)

        col = target_column
        if col is None:
            for candidate in ["vibration_g", "NormAc", "field.linear_acceleration.z"]:
                if candidate in df.columns:
                    col = candidate
                    break

        if col and col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
            moments = cls.compute_time_domain_moments(s, window=10)
            for m_col in moments.columns:
                out[f"{col}_{m_col}"] = moments[m_col]

        return out
