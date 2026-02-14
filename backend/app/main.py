from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db.client import db_manager
from app.api import songs, analysis, websocket


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    await db_manager.connect(settings)
    await db_manager.init_schema()
    yield
    await db_manager.disconnect()


app = FastAPI(
    title="Apple DJing",
    description="Audio analysis & DJ curation API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(songs.router, prefix="/api")
app.include_router(analysis.router, prefix="/api")
app.include_router(websocket.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
