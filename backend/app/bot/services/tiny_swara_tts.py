"""Pipecat TTS service wrapping the tiny-swara Bengali ONNX model.

tiny-swara ships a Bengali-patched text frontend (``tiny_voca/text.py``) that
must be imported *after* setting ``TINY_VOCA_INVENTORY`` and
``TINY_VOCA_LEXICON``. This module does that lazily, once, when the service is
constructed.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import numpy as np
from loguru import logger

from pipecat.frames.frames import ErrorFrame, Frame, TTSAudioRawFrame
from pipecat.services.settings import TTSSettings
from pipecat.services.tts_service import TTSService
from pipecat.utils.tracing.service_decorators import traced_tts

SAMPLE_RATE = 24000


def _resolve_root(model_path: str | None) -> Path:
    """Resolve the tiny-swara repository root directory."""
    if model_path:
        p = Path(model_path)
        # model file itself -> root is two levels up (onnx/ -> root)
        if p.is_file():
            if p.parent.name == "onnx":
                return p.parent.parent
            return p.parent
        # directory given
        if p.is_dir():
            # allow pointing at root or onnx dir
            if (p / "config.json").exists():
                return p
            if (p.parent / "config.json").exists():
                return p.parent
    # defaults
    for cand in (Path("models/tts/tiny-swara"), Path("./tiny-swara")):
        if (cand / "config.json").exists():
            return cand
    return Path("models/tts/tiny-swara")


def _ensure_frontend(root: Path) -> Any:
    """Import the Bengali-patched frontend once, with env vars set."""
    os.environ["TINY_VOCA_INVENTORY"] = str(root / "inventory.json")
    os.environ["TINY_VOCA_LEXICON"] = str(root / "lexicon.json")
    os.environ.setdefault("TINY_VOCA_FRONTEND", "espeak")

    # Make root importable so `tiny_voca` resolves.
    import sys

    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    from tiny_voca import text as frontend  # noqa: WPS433

    return frontend


from dataclasses import dataclass

@dataclass
class TinySwaraTTSSettings(TTSSettings):
    voice: str | None = None
    model: str | None = None
    language: str | None = None
    speed: float = 1.0
    pitch_shift: float = 0.0
    pitch_range: float = 1.0


class TinySwaraTTSService(TTSService):
    """Pipecat TTS service for tiny-swara (Bengali)."""

    Settings = TinySwaraTTSSettings
    _settings: TinySwaraTTSSettings

    def __init__(
        self,
        *,
        voice: str = "BF",
        speed: float = 1.0,
        pitch_shift: float = 0.0,
        pitch_range: float = 1.0,
        model_path: str | None = None,
        sample_rate: int = SAMPLE_RATE,
        **kwargs: Any,
    ) -> None:
        default_settings = self.Settings(
            voice=voice,
            speed=speed,
            pitch_shift=pitch_shift,
            pitch_range=pitch_range,
        )
        super().__init__(
            push_start_frame=True,
            push_stop_frames=True,
            sample_rate=sample_rate,
            settings=default_settings,
            **kwargs,
        )

        self._root = _resolve_root(model_path)
        self._frontend = _ensure_frontend(self._root)

        # Reuse tiny-swara's TinySwara class for inference.
        import sys

        if str(self._root) not in sys.path:
            sys.path.insert(0, str(self._root))
        # tiny-swara inference module lives at root/inference.py
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "tiny_swara_inference", self._root / "inference.py"
        )
        if spec is None or spec.loader is None:
            raise FileNotFoundError(f"Missing inference.py in {self._root}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        TinySwara = getattr(module, "TinySwara")
        self._TinySwara = TinySwara

        self._tts = TinySwara(
            model=model_path,
            voice=voice,
            speed=speed,
            pitch_shift=pitch_shift,
            pitch_range=pitch_range,
        )
        self._sample_rate = sample_rate

    def can_generate_metrics(self) -> bool:
        return True

    @traced_tts
    async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame, None]:
        try:
            await self.start_tts_usage_metrics(text)
            loop = asyncio.get_event_loop()
            # tiny-swara streams sentence by sentence.
            sentences = self._split_sentences(text)
            for sentence in sentences:
                if not sentence.strip():
                    continue
                audio = await loop.run_in_executor(
                    None, self._tts.synthesize_chunk, sentence
                )
                await self.stop_ttfb_metrics()
                if audio is None or len(audio) == 0:
                    continue
                pcm = np.clip(audio * 32767.0, -32768, 32767).astype("<i2")
                yield TTSAudioRawFrame(
                    audio=pcm.tobytes(),
                    sample_rate=self._sample_rate,
                    num_channels=1,
                    context_id=context_id,
                )
        except Exception as e:  # noqa: BLE001
            logger.exception("tiny-swara TTS failed")
            yield ErrorFrame(error=f"TTS error: {e}")
        finally:
            await self.stop_ttfb_metrics()

    @staticmethod
    def _split_sentences(text: str) -> list[str]:
        import re

        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            return []
        parts = re.split(r"(?<=[.!?।…])\s+", text)
        result: list[str] = []
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if not re.search(r"[.!?।…][\"'’”)\]]*$", part):
                part += "."
            result.append(part)
        return result