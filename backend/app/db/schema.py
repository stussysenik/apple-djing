"""SurrealDB schema definitions for Apple DJing.

Each string in SCHEMA is executed sequentially on startup to ensure
all tables, fields, and indexes exist.
"""

SCHEMA = [
    # ── Song table ──────────────────────────────────────────────
    "DEFINE TABLE IF NOT EXISTS song SCHEMAFULL",

    # Identity
    "DEFINE FIELD IF NOT EXISTS youtube_url ON song TYPE option<string>",
    "DEFINE FIELD IF NOT EXISTS youtube_id ON song TYPE option<string>",
    "DEFINE FIELD IF NOT EXISTS apple_music_id ON song TYPE option<string>",
    "DEFINE FIELD IF NOT EXISTS title ON song TYPE string",
    "DEFINE FIELD IF NOT EXISTS artist ON song TYPE option<string>",
    "DEFINE FIELD IF NOT EXISTS album ON song TYPE option<string>",
    "DEFINE FIELD IF NOT EXISTS duration_seconds ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS analyzed_at ON song TYPE option<datetime>",
    "DEFINE FIELD IF NOT EXISTS analysis_status ON song TYPE string DEFAULT 'pending'",

    # Global analysis (song-level)
    "DEFINE FIELD IF NOT EXISTS bpm ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS bpm_confidence ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS key ON song TYPE option<string>",
    "DEFINE FIELD IF NOT EXISTS key_confidence ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS time_signature ON song TYPE option<int>",
    "DEFINE FIELD IF NOT EXISTS overall_loudness_lufs ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS dynamic_range_db ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS energy ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS danceability ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS valence ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS acousticness ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS instrumentalness ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS speechiness ON song TYPE option<float>",

    # Lyrics
    "DEFINE FIELD IF NOT EXISTS has_lyrics ON song TYPE option<bool>",
    "DEFINE FIELD IF NOT EXISTS lyrics_text ON song TYPE option<string>",

    # Tags
    "DEFINE FIELD IF NOT EXISTS genre_tags ON song TYPE option<array>",
    "DEFINE FIELD IF NOT EXISTS mood_tags ON song TYPE option<array>",

    # Purity
    "DEFINE FIELD IF NOT EXISTS music_start_seconds ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS music_end_seconds ON song TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS non_music_regions ON song TYPE option<array>",

    # Feature embedding (128-dim for similarity)
    "DEFINE FIELD IF NOT EXISTS feature_embedding ON song TYPE option<array>",

    # Indexes
    "DEFINE INDEX IF NOT EXISTS idx_song_youtube_id ON song FIELDS youtube_id UNIQUE",
    "DEFINE INDEX IF NOT EXISTS idx_song_apple_music_id ON song FIELDS apple_music_id",
    "DEFINE INDEX IF NOT EXISTS idx_song_bpm ON song FIELDS bpm",
    "DEFINE INDEX IF NOT EXISTS idx_song_key ON song FIELDS key",
    "DEFINE INDEX IF NOT EXISTS idx_song_energy ON song FIELDS energy",
    "DEFINE INDEX IF NOT EXISTS idx_song_danceability ON song FIELDS danceability",
    "DEFINE INDEX IF NOT EXISTS idx_song_status ON song FIELDS analysis_status",

    # ── Segment table ───────────────────────────────────────────
    "DEFINE TABLE IF NOT EXISTS segment SCHEMAFULL",

    "DEFINE FIELD IF NOT EXISTS song ON segment TYPE record<song>",
    "DEFINE FIELD IF NOT EXISTS index ON segment TYPE int",
    "DEFINE FIELD IF NOT EXISTS start_seconds ON segment TYPE float",
    "DEFINE FIELD IF NOT EXISTS end_seconds ON segment TYPE float",
    "DEFINE FIELD IF NOT EXISTS duration_seconds ON segment TYPE float",

    # Per-segment analysis
    "DEFINE FIELD IF NOT EXISTS bpm_local ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS key_local ON segment TYPE option<string>",
    "DEFINE FIELD IF NOT EXISTS key_confidence ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS energy ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS loudness_lufs ON segment TYPE option<float>",

    # Spectral features
    "DEFINE FIELD IF NOT EXISTS spectral_centroid_mean ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS spectral_centroid_std ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS spectral_rolloff_mean ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS spectral_flux_mean ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS mfcc_means ON segment TYPE option<array>",
    "DEFINE FIELD IF NOT EXISTS chroma_means ON segment TYPE option<array>",

    # Rhythm / onset
    "DEFINE FIELD IF NOT EXISTS onset_density ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS zero_crossing_rate ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS rms_mean ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS rms_std ON segment TYPE option<float>",

    # Psychoacoustic features
    "DEFINE FIELD IF NOT EXISTS sharpness ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS roughness ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS fluctuation_strength ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS brightness ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS warmth ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS bass_energy ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS mid_energy ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS high_energy ON segment TYPE option<float>",
    "DEFINE FIELD IF NOT EXISTS sub_bass_energy ON segment TYPE option<float>",

    # Structural label
    "DEFINE FIELD IF NOT EXISTS structural_label ON segment TYPE option<string>",

    # Feature embedding
    "DEFINE FIELD IF NOT EXISTS feature_embedding ON segment TYPE option<array>",

    # Segment indexes
    "DEFINE INDEX IF NOT EXISTS idx_segment_song ON segment FIELDS song",
    "DEFINE INDEX IF NOT EXISTS idx_segment_energy ON segment FIELDS energy",
    "DEFINE INDEX IF NOT EXISTS idx_segment_key ON segment FIELDS key_local",
    "DEFINE INDEX IF NOT EXISTS idx_segment_bass ON segment FIELDS bass_energy",
    "DEFINE INDEX IF NOT EXISTS idx_segment_label ON segment FIELDS structural_label",

    # ── Time-series data (for visualizations) ───────────────────
    "DEFINE TABLE IF NOT EXISTS song_timeseries SCHEMAFULL",

    "DEFINE FIELD IF NOT EXISTS song ON song_timeseries TYPE record<song>",
    "DEFINE FIELD IF NOT EXISTS feature_name ON song_timeseries TYPE string",
    "DEFINE FIELD IF NOT EXISTS sample_rate_hz ON song_timeseries TYPE float",
    "DEFINE FIELD IF NOT EXISTS data ON song_timeseries TYPE option<array>",
    "DEFINE FIELD IF NOT EXISTS data_2d ON song_timeseries TYPE option<array>",
    "DEFINE FIELD IF NOT EXISTS metadata ON song_timeseries FLEXIBLE TYPE option<object>",

    "DEFINE INDEX IF NOT EXISTS idx_ts_song ON song_timeseries FIELDS song",
    "DEFINE INDEX IF NOT EXISTS idx_ts_song_feature ON song_timeseries FIELDS song, feature_name UNIQUE",

    # ── Similarity relations ────────────────────────────────────
    "DEFINE TABLE IF NOT EXISTS similar_to SCHEMAFULL TYPE RELATION FROM song TO song",
    "DEFINE FIELD IF NOT EXISTS score ON similar_to TYPE float",
    "DEFINE FIELD IF NOT EXISTS dimensions ON similar_to TYPE array",

    "DEFINE TABLE IF NOT EXISTS similar_segment SCHEMAFULL TYPE RELATION FROM segment TO segment",
    "DEFINE FIELD IF NOT EXISTS score ON similar_segment TYPE float",
    "DEFINE FIELD IF NOT EXISTS dimensions ON similar_segment TYPE array",
]
