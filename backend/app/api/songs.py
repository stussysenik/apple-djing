"""Song CRUD endpoints."""

import uuid
from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.models.song import (
    CreateSongRequest,
    CreateSongResponse,
    SongResponse,
    SongListResponse,
    SegmentResponse,
)
from app.analysis.pipeline import AnalysisPipeline
from app.db.client import db_manager

router = APIRouter(tags=["songs"])


@router.post("/songs", response_model=CreateSongResponse)
async def create_song(req: CreateSongRequest, background_tasks: BackgroundTasks):
    """Submit a song for analysis."""
    if not req.youtube_url and not req.title:
        raise HTTPException(400, "Provide either youtube_url or title")

    job_id = str(uuid.uuid4())
    pipeline = AnalysisPipeline()

    background_tasks.add_task(
        pipeline.analyze,
        youtube_url=req.youtube_url,
        title=req.title,
        artist=req.artist,
        apple_music_id=req.apple_music_id,
        job_id=job_id,
    )

    return CreateSongResponse(job_id=job_id, status="processing")


@router.get("/songs", response_model=SongListResponse)
async def list_songs():
    """List all analyzed songs."""
    result = await db_manager.query("SELECT * FROM song ORDER BY analyzed_at DESC")
    songs = result[0] if result else []
    return SongListResponse(
        songs=[_to_song_response(s) for s in songs],
        total=len(songs),
    )


@router.get("/songs/{song_id}")
async def get_song(song_id: str):
    """Get a song with full analysis."""
    result = await db_manager.select(song_id)
    if not result:
        raise HTTPException(404, "Song not found")
    data = result if isinstance(result, dict) else result[0]
    return _to_song_response(data)


@router.get("/songs/{song_id}/segments", response_model=list[SegmentResponse])
async def get_segments(song_id: str):
    """Get all segments for a song."""
    result = await db_manager.query(
        "SELECT * FROM segment WHERE song = $song_id ORDER BY index",
        {"song_id": song_id},
    )
    segments = result[0] if result else []
    return segments


@router.get("/songs/{song_id}/timeseries/{feature_name}")
async def get_timeseries(song_id: str, feature_name: str):
    """Get time-series data for a specific feature."""
    result = await db_manager.query(
        "SELECT * FROM song_timeseries WHERE song = $song_id AND feature_name = $feature",
        {"song_id": song_id, "feature": feature_name},
    )
    data = result[0] if result else []
    if not data:
        raise HTTPException(404, f"No time-series data for {feature_name}")
    return data[0] if isinstance(data, list) else data


@router.delete("/songs/{song_id}")
async def delete_song(song_id: str):
    """Delete a song and all related data."""
    # Delete segments
    await db_manager.query(
        "DELETE FROM segment WHERE song = $song_id",
        {"song_id": song_id},
    )
    # Delete time-series
    await db_manager.query(
        "DELETE FROM song_timeseries WHERE song = $song_id",
        {"song_id": song_id},
    )
    # Delete similarity relations
    await db_manager.query(
        "DELETE FROM similar_to WHERE in = $song_id OR out = $song_id",
        {"song_id": song_id},
    )
    # Delete song
    await db_manager.delete(song_id)
    return {"status": "deleted"}


def _to_song_response(data: dict) -> SongResponse:
    """Convert DB record to response model."""
    return SongResponse(
        id=str(data.get("id", "")),
        youtube_url=data.get("youtube_url"),
        youtube_id=data.get("youtube_id"),
        apple_music_id=data.get("apple_music_id"),
        title=data.get("title", "Unknown"),
        artist=data.get("artist"),
        album=data.get("album"),
        duration_seconds=data.get("duration_seconds"),
        analysis_status=data.get("analysis_status", "pending"),
        analyzed_at=str(data["analyzed_at"]) if data.get("analyzed_at") else None,
        bpm=data.get("bpm"),
        bpm_confidence=data.get("bpm_confidence"),
        key=data.get("key"),
        key_confidence=data.get("key_confidence"),
        energy=data.get("energy"),
        danceability=data.get("danceability"),
        valence=data.get("valence"),
        overall_loudness_lufs=data.get("overall_loudness_lufs"),
        dynamic_range_db=data.get("dynamic_range_db"),
        genre_tags=data.get("genre_tags"),
        mood_tags=data.get("mood_tags"),
    )
