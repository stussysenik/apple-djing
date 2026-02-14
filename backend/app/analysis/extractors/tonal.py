"""Tonal extraction: key detection, chroma features."""

import numpy as np
import librosa

from app.analysis.extractors.base import BaseExtractor, ExtractionResult

# Key profile templates (Krumhansl-Kessler)
MAJOR_PROFILE = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR_PROFILE = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])

KEY_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def _detect_key(chroma: np.ndarray) -> tuple[str, float]:
    """Detect key from chroma features using Krumhansl-Kessler profiles.

    Returns (key_name, confidence) e.g. ("C# minor", 0.85)
    """
    chroma_mean = chroma.mean(axis=1)
    chroma_mean = chroma_mean / (chroma_mean.sum() + 1e-8)

    best_corr = -1.0
    best_key = "C major"

    for shift in range(12):
        shifted = np.roll(chroma_mean, -shift)

        # Major correlation
        major_corr = float(np.corrcoef(shifted, MAJOR_PROFILE)[0, 1])
        if major_corr > best_corr:
            best_corr = major_corr
            best_key = f"{KEY_NAMES[shift]} major"

        # Minor correlation
        minor_corr = float(np.corrcoef(shifted, MINOR_PROFILE)[0, 1])
        if minor_corr > best_corr:
            best_corr = minor_corr
            best_key = f"{KEY_NAMES[shift]} minor"

    confidence = max(0.0, min(1.0, (best_corr + 1.0) / 2.0))
    return best_key, round(confidence, 3)


class TonalExtractor(BaseExtractor):
    """Extracts key, chroma features, and chromagram."""

    @property
    def name(self) -> str:
        return "tonal"

    async def extract(
        self,
        audio: np.ndarray,
        sr: int,
        segments: list[tuple[float, float]] | None = None,
    ) -> ExtractionResult:
        # Full-song chromagram
        chroma = librosa.feature.chroma_cqt(y=audio, sr=sr)  # 12 x N
        key, key_conf = _detect_key(chroma)

        song_fields = {
            "key": key,
            "key_confidence": key_conf,
        }

        # Chromagram for visualization (downsample for storage)
        hop_length = 512
        timeseries = {
            "chromagram": {
                "data_2d": chroma.tolist(),
                "sample_rate_hz": sr / hop_length,
                "metadata": {
                    "hop_length": hop_length,
                    "pitch_classes": KEY_NAMES,
                },
            },
        }

        # Per-segment tonal analysis
        segment_fields = []
        if segments:
            for start, end in segments:
                seg_audio = self._get_segment_audio(audio, sr, start, end)
                if len(seg_audio) < sr:
                    segment_fields.append({
                        "key_local": key,
                        "key_confidence": 0.0,
                        "chroma_means": [0.0] * 12,
                    })
                    continue

                seg_chroma = librosa.feature.chroma_cqt(y=seg_audio, sr=sr)
                seg_key, seg_conf = _detect_key(seg_chroma)

                segment_fields.append({
                    "key_local": seg_key,
                    "key_confidence": seg_conf,
                    "chroma_means": seg_chroma.mean(axis=1).tolist(),
                })

        return ExtractionResult(
            song_fields=song_fields,
            segment_fields=segment_fields,
            timeseries=timeseries,
        )
