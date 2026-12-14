"""Turn-taking tuning helpers for VAD and end-of-turn detection."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TurnConfig:
    vad_confidence: float = 0.7
    vad_start_secs: float = 0.2
    vad_stop_secs: float = 0.5
    vad_min_volume: float = 0.6
    # pipecat smart-turn (optional) silence threshold
    smart_turn_threshold: float = 0.5

    @classmethod
    def from_settings(cls) -> "TurnConfig":
        from backend.app.config import settings

        return cls(
            vad_confidence=settings.vad_confidence,
            vad_start_secs=settings.vad_start_secs,
            vad_stop_secs=settings.vad_stop_secs,
            vad_min_volume=settings.vad_min_volume,
        )