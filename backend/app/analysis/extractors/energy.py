"""Energy extraction: RMS, loudness, dynamic range, spectral features."""

import numpy as np
import librosa

from app.analysis.extractors.base import BaseExtractor, ExtractionResult


class EnergyExtractor(BaseExtractor):
    """Extracts energy-related features: RMS, loudness, spectral centroid, etc."""

    @property
    def name(self) -> str:
        return "energy"

    async def extract(
        self,
        audio: np.ndarray,
        sr: int,
        segments: list[tuple[float, float]] | None = None,
    ) -> ExtractionResult:
        # Global features
        rms = librosa.feature.rms(y=audio)[0]
        spectral_centroid = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
        spectral_rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
        zcr = librosa.feature.zero_crossing_rate(y=audio)[0]

        # MFCCs (13 coefficients)
        mfccs = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13)  # 13 x N

        # Energy as a 0-1 normalized value (based on RMS)
        rms_mean = float(rms.mean())
        # Normalize: typical RMS for music is 0.01-0.3
        energy_normalized = min(1.0, rms_mean / 0.15)

        # Dynamic range estimate (dB between 95th and 5th percentile RMS)
        rms_db = librosa.amplitude_to_db(rms + 1e-8)
        dynamic_range = float(np.percentile(rms_db, 95) - np.percentile(rms_db, 5))

        # Spectral flux
        spectral_flux = np.diff(
            librosa.feature.melspectrogram(y=audio, sr=sr), axis=1
        )
        spectral_flux_mean = float(np.abs(spectral_flux).mean())

        # Band energy ratios
        S = np.abs(librosa.stft(audio))
        freqs = librosa.fft_frequencies(sr=sr)
        bass_mask = freqs < 200
        mid_mask = (freqs >= 200) & (freqs < 2000)
        high_mask = freqs >= 2000
        sub_bass_mask = freqs < 60

        total_energy = float(S.sum()) + 1e-8
        bass_energy = float(S[bass_mask].sum()) / total_energy
        mid_energy = float(S[mid_mask].sum()) / total_energy
        high_energy = float(S[high_mask].sum()) / total_energy
        sub_bass_energy = float(S[sub_bass_mask].sum()) / total_energy

        song_fields = {
            "energy": round(energy_normalized, 3),
            "overall_loudness_lufs": round(rms_mean * 100, 2),  # Approximate; pyloudnorm in Phase 2
            "dynamic_range_db": round(dynamic_range, 2),
        }

        # Time-series for visualization
        hop_length = 512
        timeseries = {
            "rms_curve": {
                "data": rms.tolist(),
                "sample_rate_hz": sr / hop_length,
                "metadata": {"hop_length": hop_length},
            },
            "spectral_centroid_curve": {
                "data": spectral_centroid.tolist(),
                "sample_rate_hz": sr / hop_length,
                "metadata": {"hop_length": hop_length},
            },
        }

        # Per-segment features
        segment_fields = []
        if segments:
            for start, end in segments:
                seg_audio = self._get_segment_audio(audio, sr, start, end)
                if len(seg_audio) < sr // 2:
                    segment_fields.append(self._empty_segment_fields())
                    continue

                seg_rms = librosa.feature.rms(y=seg_audio)[0]
                seg_centroid = librosa.feature.spectral_centroid(y=seg_audio, sr=sr)[0]
                seg_rolloff = librosa.feature.spectral_rolloff(y=seg_audio, sr=sr)[0]
                seg_zcr = librosa.feature.zero_crossing_rate(y=seg_audio)[0]
                seg_mfccs = librosa.feature.mfcc(y=seg_audio, sr=sr, n_mfcc=13)

                seg_S = np.abs(librosa.stft(seg_audio))
                seg_total = float(seg_S.sum()) + 1e-8

                seg_rms_mean = float(seg_rms.mean())

                # Spectral flux for segment
                seg_mel = librosa.feature.melspectrogram(y=seg_audio, sr=sr)
                seg_flux = float(np.abs(np.diff(seg_mel, axis=1)).mean()) if seg_mel.shape[1] > 1 else 0.0

                segment_fields.append({
                    "energy": round(min(1.0, seg_rms_mean / 0.15), 3),
                    "loudness_lufs": round(seg_rms_mean * 100, 2),
                    "rms_mean": round(seg_rms_mean, 6),
                    "rms_std": round(float(seg_rms.std()), 6),
                    "spectral_centroid_mean": round(float(seg_centroid.mean()), 2),
                    "spectral_centroid_std": round(float(seg_centroid.std()), 2),
                    "spectral_rolloff_mean": round(float(seg_rolloff.mean()), 2),
                    "spectral_flux_mean": round(seg_flux, 6),
                    "zero_crossing_rate": round(float(seg_zcr.mean()), 6),
                    "mfcc_means": [round(float(m), 4) for m in seg_mfccs.mean(axis=1)],
                    "bass_energy": round(float(seg_S[bass_mask].sum()) / seg_total, 4),
                    "mid_energy": round(float(seg_S[mid_mask].sum()) / seg_total, 4),
                    "high_energy": round(float(seg_S[high_mask].sum()) / seg_total, 4),
                    "sub_bass_energy": round(float(seg_S[sub_bass_mask].sum()) / seg_total, 4),
                    "brightness": round(float(seg_S[high_mask].sum()) / seg_total, 4),
                    "warmth": round(float(seg_S[(freqs >= 200) & (freqs < 500)].sum()) / seg_total, 4),
                })

        return ExtractionResult(
            song_fields=song_fields,
            segment_fields=segment_fields,
            timeseries=timeseries,
        )

    @staticmethod
    def _empty_segment_fields() -> dict:
        return {
            "energy": 0.0,
            "loudness_lufs": 0.0,
            "rms_mean": 0.0,
            "rms_std": 0.0,
            "spectral_centroid_mean": 0.0,
            "spectral_centroid_std": 0.0,
            "spectral_rolloff_mean": 0.0,
            "spectral_flux_mean": 0.0,
            "zero_crossing_rate": 0.0,
            "mfcc_means": [0.0] * 13,
            "bass_energy": 0.0,
            "mid_energy": 0.0,
            "high_energy": 0.0,
            "sub_bass_energy": 0.0,
            "brightness": 0.0,
            "warmth": 0.0,
        }
