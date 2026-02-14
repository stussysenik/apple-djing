"""YouTube audio extraction via yt-dlp.

Streams audio from YouTube without ever saving to disk.
The only thing stored is the analyzed data in SurrealDB.
"""

import asyncio
import json
import subprocess
import numpy as np
from dataclasses import dataclass


@dataclass
class AudioMetadata:
    title: str
    artist: str | None
    duration_seconds: float
    youtube_id: str
    youtube_url: str


class AudioSource:
    """Streams audio from YouTube via yt-dlp + ffmpeg pipeline."""

    @staticmethod
    async def search_youtube(title: str, artist: str | None = None) -> str | None:
        """Search YouTube for a song, return best match URL."""
        query = f"{artist} - {title}" if artist else title
        query += " official audio"

        proc = await asyncio.create_subprocess_exec(
            "yt-dlp",
            f"ytsearch1:{query}",
            "--dump-json",
            "--no-download",
            "--no-playlist",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()

        if proc.returncode != 0 or not stdout:
            return None

        data = json.loads(stdout)
        return data.get("webpage_url")

    @staticmethod
    async def extract_metadata(youtube_url: str) -> AudioMetadata:
        """Get song metadata without downloading audio."""
        proc = await asyncio.create_subprocess_exec(
            "yt-dlp",
            youtube_url,
            "--dump-json",
            "--no-download",
            "--no-playlist",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            raise RuntimeError(f"yt-dlp metadata extraction failed: {stderr.decode()}")

        data = json.loads(stdout)
        return AudioMetadata(
            title=data.get("track") or data.get("title", "Unknown"),
            artist=data.get("artist") or data.get("uploader"),
            duration_seconds=float(data.get("duration", 0)),
            youtube_id=data["id"],
            youtube_url=youtube_url,
        )

    @staticmethod
    async def stream_audio_pcm(
        youtube_url: str, sample_rate: int = 22050
    ) -> np.ndarray:
        """Stream audio from YouTube and return as numpy float32 array.

        Pipeline: yt-dlp → ffmpeg → raw PCM float32
        No file ever touches disk.
        """
        # yt-dlp outputs best audio to stdout
        ytdlp_cmd = [
            "yt-dlp",
            "-f", "bestaudio",
            "-o", "-",
            "--no-playlist",
            youtube_url,
        ]

        # ffmpeg converts to mono float32 PCM at target sample rate
        ffmpeg_cmd = [
            "ffmpeg",
            "-i", "pipe:",
            "-f", "f32le",
            "-acodec", "pcm_f32le",
            "-ar", str(sample_rate),
            "-ac", "1",
            "pipe:",
        ]

        # Pipe yt-dlp stdout → ffmpeg stdin
        ytdlp_proc = await asyncio.create_subprocess_exec(
            *ytdlp_cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        ffmpeg_proc = await asyncio.create_subprocess_exec(
            *ffmpeg_cmd,
            stdin=ytdlp_proc.stdout,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        # Allow yt-dlp to receive SIGPIPE if ffmpeg closes early
        ytdlp_proc.stdout.close()  # type: ignore

        raw_bytes, ffmpeg_stderr = await ffmpeg_proc.communicate()
        await ytdlp_proc.wait()

        if not raw_bytes:
            raise RuntimeError(
                f"Audio extraction failed. ffmpeg: {ffmpeg_stderr.decode()[:500]}"
            )

        audio = np.frombuffer(raw_bytes, dtype=np.float32)
        return audio
