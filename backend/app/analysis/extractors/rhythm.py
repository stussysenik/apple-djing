"""Rhythm extraction: BPM, beat grid, onset density."""

import numpy as np
import librosa

from app.analysis.extractors.base import BaseExtractor, ExtractionResult


class RhythmExtractor(BaseExtractor):
    """Extracts BPM, beat positions, and onset density using librosa.

    Phase 2 upgrade: swap librosa beat tracker for madmom
    DBNBeatTrackingProcessor (state-of-the-art).
    """

    @property
    def name(self) -> str:
        return "rhythm"

    async def extract(
        self,
        audio: np.ndarray,
        sr: int,
        segments: list[tuple[float, float]] | None = None,
    ) -> ExtractionResult:
        # Global BPM and beat positions
        tempo, beat_frames = librosa.beat.beat_track(y=audio, sr=sr)
        bpm = float(np.atleast_1d(tempo)[0])
        beat_times = librosa.frames_to_time(beat_frames, sr=sr).tolist()

        # Onset envelope for visualization
        onset_env = librosa.onset.onset_strength(y=audio, sr=sr)
        onset_times = librosa.onset.onset_detect(
            y=audio, sr=sr, onset_envelope=onset_env, units="time"
        )

        song_fields = {
            "bpm": round(bpm, 2),
            "bpm_confidence": 0.8,  # Placeholder; madmom gives real confidence
        }

        timeseries = {
            "onset_envelope": {
                "data": onset_env.tolist(),
                "sample_rate_hz": sr / 512.0,  # Default hop length
                "metadata": {"hop_length": 512},
            },
            "beat_positions": {
                "data": beat_times,
                "sample_rate_hz": 0,  # Irregular time series
                "metadata": {"type": "event_times"},
            },
        }

        # Per-segment features
        segment_fields = []
        if segments:
            for start, end in segments:
                seg_audio = self._get_segment_audio(audio, sr, start, end)
                if len(seg_audio) < sr:  # Skip very short segments
                    segment_fields.append({"onset_density": 0.0})
                    continue

                seg_onsets = librosa.onset.onset_detect(y=seg_audio, sr=sr, units="time")
                duration = end - start
                onset_density = len(seg_onsets) / duration if duration > 0 else 0.0

                segment_fields.append({
                    "onset_density": round(onset_density, 3),
                })

        return ExtractionResult(
            song_fields=song_fields,
            segment_fields=segment_fields,
            timeseries=timeseries,
        )
