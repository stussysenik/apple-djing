"""WebSocket endpoint for real-time analysis progress."""

import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.analysis.pipeline import get_progress

router = APIRouter()


@router.websocket("/ws/analysis/{job_id}")
async def analysis_progress_ws(websocket: WebSocket, job_id: str):
    """Stream analysis progress updates to the client."""
    await websocket.accept()

    progress = get_progress(job_id)
    if not progress:
        await websocket.send_json({"stage": "not_found", "job_id": job_id})
        await websocket.close()
        return

    queue = progress.add_listener()

    try:
        while True:
            msg = await asyncio.wait_for(queue.get(), timeout=120)
            await websocket.send_json(msg)

            if msg.get("stage") in ("completed", "error"):
                break
    except asyncio.TimeoutError:
        await websocket.send_json({"stage": "timeout", "job_id": job_id})
    except WebSocketDisconnect:
        pass
    finally:
        await websocket.close()
