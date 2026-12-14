"""TTS provider interface.

The pipeline talks only to :class:`TTSProvider`. Concrete providers are
selected by config (``tts_provider``).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class TTSProvider(ABC):
    @abstractmethod
    def build(self, **kwargs: Any) -> Any:
        raise NotImplementedError


class LocalTinySwaraTTS(TTSProvider):
    def build(self, **kwargs: Any) -> Any:
        from backend.app.bot.services.tiny_swara_tts import TinySwaraTTSService

        from backend.app.config import settings

        return TinySwaraTTSService(
            voice=settings.tts_voice,
            speed=settings.tts_speed,
            pitch_shift=settings.tts_pitch_shift,
            pitch_range=settings.tts_pitch_range,
            model_path=settings.tiny_swara_model_path,
            sample_rate=settings.tiny_swara_sample_rate,
            **kwargs,
        )


class RemoteTTS(TTSProvider):
    def build(self, **kwargs: Any) -> Any:
        raise NotImplementedError("Remote TTS provider is not configured.")


def get_tts_provider(name: str | None = None) -> TTSProvider:
    from backend.app.config import settings

    name = name or settings.tts_provider
    if name == "local":
        return LocalTinySwaraTTS()
    if name == "remote":
        return RemoteTTS()
    raise ValueError(f"Unknown TTS provider: {name}")