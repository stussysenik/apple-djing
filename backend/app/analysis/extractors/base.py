"""Base extractor interface for audio feature extraction."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass
class ExtractionResult:
    """Standardized result from any extractor.

    song_fields: dict of fields to set on the song record (e.g. bpm, key)
    segment_fields: list of dicts, one per segment, with per-segment features
    timeseries: dict mapping feature_name -> {data, sample_rate_hz, metadata}
    """
    song_fields: dict[str, Any] = field(default_factory=dict)
    segment_fields: list[dict[str, Any]] = field(default_factory=list)
    timeseries: dict[str, dict[str, Any]] = field(default_factory=dict)


class BaseExtractor(ABC):
    """All feature extractors implement this interface."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable name of this extractor."""
        ...

    @abstractmethod
    async def extract(
        self,
        audio: np.ndarray,
        sr: int,
        segments: list[tuple[float, float]] | None = None,
    ) -> ExtractionResult:
        """Run extraction on audio.

        Args:
            audio: Mono float32 audio array
            sr: Sample rate
            segments: List of (start_seconds, end_seconds) tuples.
                      If None, treat the whole audio as one segment.
        """
        ...

    def _get_segment_audio(
        self, audio: np.ndarray, sr: int, start_sec: float, end_sec: float
    ) -> np.ndarray:
        """Extract audio slice for a segment."""
        start_sample = int(start_sec * sr)
        end_sample = int(end_sec * sr)
        return audio[start_sample:end_sample]
