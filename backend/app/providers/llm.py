"""LLM provider interface.

The pipeline talks only to :class:`LLMProvider`. Concrete providers are
selected by config (``llm_provider``).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class LLMProvider(ABC):
    @abstractmethod
    def build(self, system_prompt: str, **kwargs: Any) -> Any:
        raise NotImplementedError


class LocalOllamaLLM(LLMProvider):
    def build(self, system_prompt: str, **kwargs: Any) -> Any:
        from pipecat.services.ollama.llm import OLLamaLLMService

        from backend.app.config import settings

        return OLLamaLLMService(
            base_url=settings.ollama_base_url,
            settings=OLLamaLLMService.Settings(
                model=settings.ollama_model,
                system_instruction=system_prompt,
                temperature=settings.ollama_temperature,
                extra={"think": False},
            ),
            **kwargs,
        )


class RemoteLLM(LLMProvider):
    def build(self, system_prompt: str, **kwargs: Any) -> Any:
        raise NotImplementedError("Remote LLM provider is not configured.")


def get_llm_provider(name: str | None = None) -> LLMProvider:
    from backend.app.config import settings

    name = name or settings.llm_provider
    if name == "local":
        return LocalOllamaLLM()
    if name == "remote":
        return RemoteLLM()
    raise ValueError(f"Unknown LLM provider: {name}")