from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # SurrealDB Cloud
    surreal_url: str = "ws://localhost:8000/rpc"
    surreal_ns: str = "apple_djing"
    surreal_db: str = "main"
    surreal_user: str = "root"
    surreal_pass: str = "root"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8080
    cors_origins: list[str] = ["*"]

    # Analysis
    audio_sample_rate: int = 22050
    default_segment_beats: int = 8

    model_config = {"env_file": ".env", "env_prefix": ""}


@lru_cache
def get_settings() -> Settings:
    return Settings()
