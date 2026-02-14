"""Analysis pipeline orchestrator.

Coordinates: audio source → extractors → segmentation → SurrealDB storage.
"""

import asyncio
import logging
import time
from datetime import datetime, timezone

import librosa
import numpy as np

from app.analysis.audio_source import AudioSource
from app.analysis.extractors.base import BaseExtractor, ExtractionResult
from app.analysis.extractors.rhythm import RhythmExtractor
from app.analysis.extractors.tonal import TonalExtractor
from app.analysis.extractors.energy import EnergyExtractor
from app.config import get_settings
from app.db.client import db_manager

logger = logging.getLogger(__name__)


class ProgressCallback:
    """Tracks and reports analysis progress."""

    def __init__(self, job_id: str):
        self.job_id = job_id
        self.stage = "initializing"
        self.progress = 0.0
        self._listeners: list[asyncio.Queue] = []

    def add_listener(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._listeners.append(q)
        return q

    async def update(self, stage: str, progress: float):
        self.stage = stage
        self.progress = progress
        msg = {"stage": stage, "progress": progress, "job_id": self.job_id}
        for q in self._listeners:
            await q.put(msg)

    async def complete(self, song_id: str):
        msg = {"stage": "completed", "progress": 1.0, "job_id": self.job_id, "song_id": song_id}
        for q in self._listeners:
            await q.put(msg)

    async def error(self, message: str):
        msg = {"stage": "error", "progress": self.progress, "job_id": self.job_id, "error": message}
        for q in self._listeners:
            await q.put(msg)


# Global registry of active jobs for WebSocket progress tracking
_active_jobs: dict[str, ProgressCallback] = {}


def get_progress(job_id: str) -> ProgressCallback | None:
    return _active_jobs.get(job_id)


def create_progress(job_id: str) -> ProgressCallback:
    cb = ProgressCallback(job_id)
    _active_jobs[job_id] = cb
    return cb


def remove_progress(job_id: str):
    _active_jobs.pop(job_id, None)


def _create_segments(
    audio: np.ndarray, sr: int, beat_times: list[float], beats_per_segment: int = 8
) -> list[tuple[float, float]]:
    """Create beat-aligned segments from beat positions."""
    if not beat_times:
        # Fallback: 4-second fixed segments
        duration = len(audio) / sr
        segments = []
        t = 0.0
        while t < duration:
            end = min(t + 4.0, duration)
            segments.append((t, end))
            t = end
        return segments

    segments = []
    for i in range(0, len(beat_times), beats_per_segment):
        start = beat_times[i]
        end_idx = min(i + beats_per_segment, len(beat_times) - 1)
        end = beat_times[end_idx] if end_idx > i else len(audio) / sr
        if end > start:
            segments.append((start, end))

    return segments


class AnalysisPipeline:
    """Runs the full analysis pipeline for a song."""

    def __init__(self):
        self.extractors: list[BaseExtractor] = [
            RhythmExtractor(),
            TonalExtractor(),
            EnergyExtractor(),
        ]

    async def analyze(
        self,
        youtube_url: str | None = None,
        title: str | None = None,
        artist: str | None = None,
        apple_music_id: str | None = None,
        job_id: str = "",
    ) -> str:
        """Run full analysis pipeline and return song ID."""
        settings = get_settings()
        progress = create_progress(job_id) if job_id else ProgressCallback("")

        try:
            # Step 1: Resolve YouTube URL if not provided
            await progress.update("searching", 0.05)
            if not youtube_url and title:
                youtube_url = await AudioSource.search_youtube(title, artist)
                if not youtube_url:
                    raise RuntimeError(f"Could not find '{title}' on YouTube")

            if not youtube_url:
                raise RuntimeError("No YouTube URL or song title provided")

            # Step 2: Extract metadata
            await progress.update("extracting_metadata", 0.1)
            metadata = await AudioSource.extract_metadata(youtube_url)

            # Step 3: Stream audio
            await progress.update("downloading_audio", 0.15)
            audio = await AudioSource.stream_audio_pcm(youtube_url, settings.audio_sample_rate)
            sr = settings.audio_sample_rate

            logger.info(
                f"Audio loaded: {len(audio)} samples, {len(audio)/sr:.1f}s, sr={sr}"
            )

            # Step 4: Create song record in DB (status: processing)
            song_data = {
                "youtube_url": metadata.youtube_url,
                "youtube_id": metadata.youtube_id,
                "apple_music_id": apple_music_id,
                "title": title or metadata.title,
                "artist": artist or metadata.artist,
                "duration_seconds": metadata.duration_seconds or len(audio) / sr,
                "analysis_status": "processing",
            }

            result = await db_manager.create("song", song_data)
            song_id = result["id"] if isinstance(result, dict) else str(result)
            logger.info(f"Created song record: {song_id}")

            # Step 5: Run extractors
            all_song_fields = {}
            all_timeseries = {}
            all_segment_fields_by_extractor: list[list[dict]] = []

            # Run rhythm first to get beat positions for segmentation
            await progress.update("analyzing_rhythm", 0.3)
            rhythm_result = await self.extractors[0].extract(audio, sr)
            all_song_fields.update(rhythm_result.song_fields)
            all_timeseries.update(rhythm_result.timeseries)

            # Create segments from beat positions
            beat_times = rhythm_result.timeseries.get("beat_positions", {}).get("data", [])
            segments = _create_segments(
                audio, sr, beat_times, settings.default_segment_beats
            )
            logger.info(f"Created {len(segments)} segments")

            # Run remaining extractors with segments
            for i, extractor in enumerate(self.extractors[1:], 1):
                stage = f"analyzing_{extractor.name}"
                pct = 0.3 + (i / len(self.extractors)) * 0.5
                await progress.update(stage, pct)

                ext_result = await extractor.extract(audio, sr, segments)
                all_song_fields.update(ext_result.song_fields)
                all_timeseries.update(ext_result.timeseries)
                if ext_result.segment_fields:
                    all_segment_fields_by_extractor.append(ext_result.segment_fields)

            # Also get rhythm per-segment
            rhythm_seg_result = await self.extractors[0].extract(audio, sr, segments)
            if rhythm_seg_result.segment_fields:
                all_segment_fields_by_extractor.append(rhythm_seg_result.segment_fields)

            # Step 6: Store results
            await progress.update("storing_results", 0.85)

            # Update song record with analysis results
            all_song_fields["analysis_status"] = "completed"
            all_song_fields["analyzed_at"] = datetime.now(timezone.utc).isoformat()
            await db_manager.update(song_id, all_song_fields)

            # Store segments
            for seg_idx, (start, end) in enumerate(segments):
                seg_data = {
                    "song": song_id,
                    "index": seg_idx,
                    "start_seconds": start,
                    "end_seconds": end,
                    "duration_seconds": end - start,
                }

                # Merge fields from all extractors for this segment
                for ext_fields in all_segment_fields_by_extractor:
                    if seg_idx < len(ext_fields):
                        seg_data.update(ext_fields[seg_idx])

                await db_manager.create("segment", seg_data)

            # Store time-series data
            for feature_name, ts_data in all_timeseries.items():
                ts_record = {
                    "song": song_id,
                    "feature_name": feature_name,
                    "sample_rate_hz": ts_data.get("sample_rate_hz", 0),
                    "metadata": ts_data.get("metadata", {}),
                }
                if "data" in ts_data:
                    ts_record["data"] = ts_data["data"]
                if "data_2d" in ts_data:
                    ts_record["data_2d"] = ts_data["data_2d"]

                await db_manager.create("song_timeseries", ts_record)

            await progress.update("completed", 1.0)
            await progress.complete(song_id)
            logger.info(f"Analysis complete for {song_id}")

            return song_id

        except Exception as e:
            logger.exception(f"Analysis failed: {e}")
            await progress.error(str(e))
            raise
        finally:
            if job_id:
                # Keep progress around briefly for late WebSocket connections
                await asyncio.sleep(30)
                remove_progress(job_id)
