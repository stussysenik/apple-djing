# Changelog

All notable changes to this project will be documented in this file.

## [0.1.0] - 2026-02-14

### Phase 1: Foundation

#### Added — Infrastructure
- Project structure: `backend/` (Python FastAPI) + `ios/` (Swift/SwiftUI)
- SurrealDB schema with 5 tables: song, segment, song_timeseries, similar_to, similar_segment
- Database client with async connection management
- FastAPI app with CORS, lifespan events, health check
- Environment configuration via pydantic-settings
- XcodeGen project.yml for reproducible Xcode project generation
- Makefile with dev commands

#### Added — Audio Analysis Engine
- `AudioSource` — YouTube audio streaming via yt-dlp + ffmpeg pipe (zero disk writes)
  - YouTube search by title/artist
  - Metadata extraction without download
  - PCM float32 streaming at configurable sample rate
- `BaseExtractor` — Abstract interface for all feature extractors
- `RhythmExtractor` — BPM detection, beat tracking, onset density (librosa)
- `TonalExtractor` — Key detection via Krumhansl-Kessler chroma profiles, chromagram
- `EnergyExtractor` — RMS, loudness, dynamic range, MFCCs, spectral features, band energy ratios
- `AnalysisPipeline` — Orchestrator coordinating extractors with progress reporting
- Beat-aligned segmentation (8 beats per segment)

#### Added — API
- `POST /api/songs` — Submit song for analysis (YouTube URL or Apple Music title/artist)
- `GET /api/songs` — List all analyzed songs
- `GET /api/songs/{id}` — Full song detail with analysis
- `GET /api/songs/{id}/segments` — Segment-level analysis data
- `GET /api/songs/{id}/timeseries/{feature}` — Time-series data for visualizations
- `DELETE /api/songs/{id}` — Delete song + all related data
- `WS /ws/analysis/{job_id}` — Real-time analysis progress streaming

#### Added — iOS App
- SwiftUI app with tab navigation (Library, Search, Set Builder)
- MusicKit integration — authorization, library browsing, search
- API client (URLSession) with snake_case/camelCase conversion
- WebSocket client for real-time analysis progress
- Library view — browse Apple Music songs, trigger analysis
- Song detail view — metrics grid, segment list, energy bars
- Analysis progress view — animated progress with stage labels
- Search view placeholder (Phase 3)
- Set Builder view placeholder (Phase 4)
