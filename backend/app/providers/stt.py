"""Speech-to-text provider interface.

The pipeline talks only to :class:`STTProvider`. Concrete providers are
selected by config (``stt_provider``). Adding a remote GPU/hosted provider
must not change pipeline code.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class STTProvider(ABC):
    @abstractmethod
    def build(self, **kwargs: Any) -> Any:
        """Return a Pipecat STT service instance."""
        raise NotImplementedError


class LocalWhisperSTT(STTProvider):
    def build(self, **kwargs: Any) -> Any:
        from pipecat.services.whisper.stt import WhisperSTTService

        from backend.app.config import settings

        model = settings.stt_model
        language = settings.stt_language
        return WhisperSTTService(
            model=model,
            device=settings.stt_device,
            compute_type=settings.stt_compute_type,
            language=language,
            **kwargs,
        )


class RemoteSTT(STTProvider):
    def build(self, **kwargs: Any) -> Any:
        # Placeholder: wire a hosted STT client here without touching pipeline.
        raise NotImplementedError("Remote STT provider is not configured.")


def get_stt_provider(name: str | None = None) -> STTProvider:
    from backend.app.config import settings

    name = name or settings.stt_provider
    if name == "local":
        return LocalWhisperSTT()
    if name == "remote":
        return RemoteSTT()
    raise ValueError(f"Unknown STT provider: {name}")