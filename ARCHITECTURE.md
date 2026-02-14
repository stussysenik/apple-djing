# Apple DJing — Architecture

## Overview

A psychoacoustics-driven audio analysis platform for DJ curation. Analyzes songs from Apple Music (via YouTube audio extraction), stores rich multi-dimensional analysis data in SurrealDB, and enables NLP-based scientific queries.

## System Architecture

```
┌─────────────────────┐       ┌──────────────────────┐       ┌─────────────────┐
│   iOS App (Swift)   │◄─────►│  FastAPI Backend (Py) │◄─────►│  SurrealDB Cloud│
│                     │ REST  │                      │       │                 │
│  • MusicKit         │  +    │  • Analysis Pipeline  │       │  • Songs        │
│  • SwiftUI          │  WS   │  • Feature Extractors │       │  • Segments     │
│  • Visualizations   │       │  • yt-dlp Streaming   │       │  • Time-series  │
│  • NLP Search       │       │  • NLP Query Parser   │       │  • Similarity   │
└─────────────────────┘       └──────────────────────┘       └─────────────────┘
                                        │
                                        ▼
                              ┌──────────────────┐
                              │  YouTube (yt-dlp) │
                              │  Audio streaming  │
                              │  (never stored)   │
                              └──────────────────┘
```

## Data Flow

1. User selects song from Apple Music library (MusicKit)
2. iOS app sends `{ title, artist }` to FastAPI backend
3. Backend searches YouTube for the song via yt-dlp
4. Audio streamed as PCM float32 via pipe (yt-dlp → ffmpeg → numpy) — **no file touches disk**
5. Analysis pipeline runs extractors (rhythm, tonal, energy, spectral, psychoacoustic)
6. Beat-aligned segments created, each analyzed independently
7. Results stored in SurrealDB (text + numbers only, ~2-4KB per song)
8. iOS app fetches and displays results with visualizations

## Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| iOS frontend | Swift/SwiftUI | MusicKit is Swift-only; native Apple ecosystem |
| Backend language | Python | Richest MIR ecosystem (librosa, essentia, madmom, demucs) |
| API framework | FastAPI | Async, WebSocket support, same language as analysis code |
| Database | SurrealDB Cloud | Vector search (HNSW), graph relations, multi-model, free tier |
| Audio source | YouTube via yt-dlp | Bypasses Apple Music DRM; no audio stored |
| Task queue | FastAPI BackgroundTasks | Simple MVP; upgrade to Celery+Redis if needed |
| Hosting | Railway + SurrealDB Cloud | Zero Docker, zero ops, freemium |

## Analysis Features (per song + per segment)

### Rhythm
- BPM, beat grid, beat positions, onset density

### Tonal
- Key (Krumhansl-Kessler profile matching), chroma features, chromagram

### Energy & Spectral
- RMS, LUFS loudness, dynamic range
- Spectral centroid, rolloff, flux, bandwidth
- MFCCs (13 coefficients), band energy ratios
- Bass/mid/high/sub-bass energy, brightness, warmth

### Psychoacoustic (Phase 2)
- Sharpness (Zwicker), roughness, fluctuation strength
- Perceptual band energies on Bark scale

### Structure (Phase 2)
- Segment labels: intro, verse, chorus, drop, breakdown, outro
- Structural segmentation via MFCC self-similarity

### Lyrics (Phase 2)
- Timestamped transcription via faster-whisper on isolated vocal stem

## Database Schema (SurrealDB)

- **song** — 30+ fields: identity, analysis results, feature embedding (128-dim)
- **segment** — 25+ fields: per-segment analysis, linked to parent song
- **song_timeseries** — Dense float arrays for visualizations (spectrogram, chromagram, energy curves)
- **similar_to** — Graph relation: song→song with similarity score + dimensions
- **similar_segment** — Graph relation: segment→segment

## Project Structure

```
apple-djing/
├── backend/                    # Python FastAPI backend
│   ├── app/
│   │   ├── analysis/          # Audio analysis engine
│   │   │   ├── extractors/    # Feature extractors (rhythm, tonal, energy)
│   │   │   ├── pipeline.py    # Orchestrator
│   │   │   └── audio_source.py # yt-dlp streaming
│   │   ├── api/               # REST + WebSocket endpoints
│   │   ├── db/                # SurrealDB client + schema
│   │   ├── models/            # Pydantic request/response models
│   │   └── search/            # NLP query parser (Phase 3)
│   └── tests/
│
├── ios/                        # Swift iOS app
│   └── AppleDJing/
│       ├── Core/Network/      # APIClient, WebSocketClient
│       ├── Models/            # Codable data models
│       ├── Services/          # MusicKit, Analysis services
│       ├── ViewModels/        # (Phase 4)
│       └── Views/             # SwiftUI screens
│
└── Makefile                   # Dev commands
```

## Roadmap

| Phase | Status | Description |
|-------|--------|-------------|
| 1. Foundation | ✅ Built | Project structure, basic extractors, API, iOS skeleton |
| 2. Deep Analysis | 🔲 Next | demucs purity, full extractor suite, lyrics, segmentation |
| 3. Search & Similarity | 🔲 Planned | NLP parser, vector similarity, SurrealQL queries |
| 4. Visualization & DJ UX | 🔲 Planned | Spectrograms, chromagrams, set builder, Camelot wheel |
