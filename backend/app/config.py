"""Application configuration loaded from environment variables.

All settings are read from a ``.env`` file (or the process environment).
No secrets or paths are hard-coded here.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App ---
    app_name: str = "ai-voice-agent"
    environment: str = "development"
    log_level: str = "INFO"
    data_dir: Path = Field(default=Path("./data"))
    recordings_dir: Path = Field(default=Path("./recordings"))

    # --- Concurrency ---
    max_concurrent_sessions: int = 1

    # --- STT provider ---
    stt_provider: str = "local"  # local | remote
    stt_model: str = "small"  # small | base | tiny | medium
    stt_device: str = "cpu"
    stt_compute_type: str = "int8"
    stt_language: str | None = None  # None = auto-detect

    # --- LLM provider ---
    llm_provider: str = "local"  # local | remote
    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "qwen3:1.7b"
    ollama_temperature: float = 0.3
    llm_context_tokens: int = 2048
    llm_max_reply_sentences: int = 3

    # --- TTS provider ---
    tts_provider: str = "local"  # local | remote
    tts_voice: str = "BF"  # BF | BM
    tts_speed: float = 1.0
    tts_pitch_shift: float = 0.0
    tts_pitch_range: float = 1.0
    tiny_swara_model_path: str | None = None
    tiny_swara_sample_rate: int = 24000

    # --- VAD ---
    vad_confidence: float = 0.7
    vad_start_secs: float = 0.2
    vad_stop_secs: float = 0.5
    vad_min_volume: float = 0.6

    # --- Database ---
    database_url: str = "sqlite+aiosqlite:///./data/agent.db"

    # --- Remote provider placeholders (optional) ---
    remote_stt_url: str | None = None
    remote_llm_url: str | None = None
    remote_tts_url: str | None = None

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.recordings_dir.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()