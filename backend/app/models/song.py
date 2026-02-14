"""Pydantic models for song-related API requests and responses."""

from pydantic import BaseModel
from datetime import datetime


class CreateSongRequest(BaseModel):
    """Request to submit a song for analysis."""
    youtube_url: str | None = None
    title: str | None = None
    artist: str | None = None
    apple_music_id: str | None = None


class SongResponse(BaseModel):
    """Full song data including analysis results."""
    id: str
    youtube_url: str | None = None
    youtube_id: str | None = None
    apple_music_id: str | None = None
    title: str
    artist: str | None = None
    album: str | None = None
    duration_seconds: float | None = None
    analysis_status: str = "pending"
    analyzed_at: str | None = None

    # Analysis results
    bpm: float | None = None
    bpm_confidence: float | None = None
    key: str | None = None
    key_confidence: float | None = None
    energy: float | None = None
    danceability: float | None = None
    valence: float | None = None
    overall_loudness_lufs: float | None = None
    dynamic_range_db: float | None = None

    # Tags
    genre_tags: list[str] | None = None
    mood_tags: list[str] | None = None

    class Config:
        from_attributes = True


class SongListResponse(BaseModel):
    songs: list[SongResponse]
    total: int


class CreateSongResponse(BaseModel):
    song_id: str | None = None
    job_id: str
    status: str = "processing"


class AnalysisStatusResponse(BaseModel):
    job_id: str
    stage: str
    progress: float
    song_id: str | None = None
    error: str | None = None


class SegmentResponse(BaseModel):
    id: str
    song: str
    index: int
    start_seconds: float
    end_seconds: float
    duration_seconds: float

    # Analysis
    bpm_local: float | None = None
    key_local: str | None = None
    energy: float | None = None
    bass_energy: float | None = None
    mid_energy: float | None = None
    high_energy: float | None = None
    brightness: float | None = None
    warmth: float | None = None
    onset_density: float | None = None
    structural_label: str | None = None

    class Config:
        from_attributes = True
