"""Analysis status endpoints."""

from fastapi import APIRouter, HTTPException

from app.models.song import AnalysisStatusResponse
from app.analysis.pipeline import get_progress

router = APIRouter(tags=["analysis"])


@router.get("/songs/{song_id}/status", response_model=AnalysisStatusResponse)
async def get_analysis_status(song_id: str, job_id: str | None = None):
    """Get analysis job status."""
    if not job_id:
        raise HTTPException(400, "job_id query parameter required")

    progress = get_progress(job_id)
    if not progress:
        return AnalysisStatusResponse(
            job_id=job_id,
            stage="unknown",
            progress=0.0,
        )

    return AnalysisStatusResponse(
        job_id=progress.job_id,
        stage=progress.stage,
        progress=progress.progress,
    )
