"""Build and run the Pipecat pipeline for one session."""

from __future__ import annotations

import logging
import time
from typing import Any, Callable, Awaitable

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.frames.frames import (
    Frame,
    LLMFullResponseEndFrame,
    MetricsFrame,
)
from pipecat.processors.frame_processor import FrameDirection
from pipecat.metrics.metrics import (
    TTFAMetricsData,
    TTFATMetricsData,
    TTFBMetricsData,
)
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
)
from pipecat.processors.frame_processor import FrameProcessor
from pipecat.transports.base_transport import BaseTransport

from backend.app.ai.prompts import build_system_prompt
from backend.app.bot.turn import TurnConfig
from backend.app.config import settings
from backend.app.conversation.context import SessionContext
from backend.app.providers.llm import get_llm_provider
from backend.app.providers.stt import get_stt_provider
from backend.app.providers.tts import get_tts_provider

logger = logging.getLogger(__name__)


class TurnRecorder(FrameProcessor):
    """Records each completed turn and persists it via a callback."""

    def __init__(
        self,
        context: Any,
        on_turn: Callable[[str, str, str | None, dict[str, float | None]], Awaitable[None]],
        timings: dict[str, float | None],
    ) -> None:
        super().__init__()
        self._context = context
        self._on_turn = on_turn
        self._timings = timings
        self._turn_start: float = time.perf_counter()

    async def process_frame(self, frame: Frame, direction: FrameDirection) -> None:
        await super().process_frame(frame, direction)

        if isinstance(frame, LLMFullResponseEndFrame):
            user_text = ""
            assistant_text = ""
            try:
                msgs = getattr(self._context, "messages", None) or []
                for m in reversed(msgs):
                    role = m.get("role") if isinstance(m, dict) else None
                    content = m.get("content") if isinstance(m, dict) else None
                    if role == "assistant" and not assistant_text:
                        assistant_text = content or ""
                    if role == "user" and not user_text:
                        user_text = content or ""
                    if user_text and assistant_text:
                        break
            except Exception:  # noqa: BLE001
                pass

            language = None
            timings = dict(self._timings)
            timings["total_s"] = time.perf_counter() - self._turn_start
            try:
                await self._on_turn(user_text, assistant_text, language, timings)
            except Exception as e:  # noqa: BLE001
                logger.exception("Failed to persist turn: %s", e)
            finally:
                # Reset per-turn state so values do not leak into the next turn.
                self._timings.clear()
                self._turn_start = time.perf_counter()

        await self.push_frame(frame, direction)


class MetricsCapture(FrameProcessor):
    """Capture Pipecat metrics frames into a shared timings dict."""

    def __init__(self, timings: dict[str, float | None]) -> None:
        super().__init__()
        self._timings = timings

    async def process_frame(self, frame: Frame, direction: FrameDirection) -> None:
        await super().process_frame(frame, direction)
        if isinstance(frame, MetricsFrame):
            for m in frame.data:
                name = (m.processor or "").lower()
                if isinstance(m, TTFBMetricsData):
                    if "whisper" in name or "stt" in name:
                        self._timings["stt_s"] = m.value
                    elif "tts" in name or "swara" in name:
                        self._timings["tts_ttfb_s"] = m.value
                    elif "llm" in name or "ollama" in name:
                        self._timings["llm_ttft_s"] = m.value
                elif isinstance(m, TTFAMetricsData):
                    if "llm" in name or "ollama" in name:
                        self._timings["llm_ttft_s"] = m.ttfb
                    elif "tts" in name or "swara" in name:
                        self._timings["tts_ttfb_s"] = m.ttfb
                elif isinstance(m, TTFATMetricsData):
                    if "llm" in name or "ollama" in name:
                        self._timings["llm_ttft_s"] = m.ttfat
        await self.push_frame(frame, direction)


async def run_session(
    transport: BaseTransport,
    session_id: str,
    db_session: Any,
    timings_sink: dict[str, float | None] | None = None,
) -> None:
    """Build and run the pipeline for one session."""
    from backend.app.conversation.manager import ConversationManager

    timings: dict[str, float | None] = timings_sink if timings_sink is not None else {}
    manager = ConversationManager(db_session)
    ctx_window = await manager.load_context(session_id, max_turns=6)
    system_prompt = build_system_prompt()

    # Build LLM context messages from stored history.
    from pipecat.processors.aggregators.llm_context import LLMContext

    messages = ctx_window.to_messages(system_prompt)
    context = LLMContext(messages)

    turn_cfg = TurnConfig.from_settings()
    vad = SileroVADAnalyzer(
        params=VADParams(
            confidence=turn_cfg.vad_confidence,
            start_secs=turn_cfg.vad_start_secs,
            stop_secs=turn_cfg.vad_stop_secs,
            min_volume=turn_cfg.vad_min_volume,
        )
    )

    stt = get_stt_provider().build()
    llm = get_llm_provider().build(system_prompt=system_prompt)
    tts = get_tts_provider().build()

    user_agg, assistant_agg = LLMContextAggregatorPair(
        context,
        user_params=LLMUserAggregatorParams(vad_analyzer=vad),
    )

    async def on_turn(user_text, assistant_text, language, t):
        from backend.app.ai.response import clean_for_speech

        idx = await manager.next_turn_index(session_id)
        # update in-memory context window
        ctx_window.add(user_text, assistant_text)
        await manager.save_turn(
            session_id=session_id,
            turn_index=idx,
            user_text=user_text,
            assistant_text=assistant_text,
            language=language,
            timings=t,
        )
        await manager.update_summary(session_id, ctx_window.summary)

    recorder = TurnRecorder(context, on_turn, timings)
    metrics = MetricsCapture(timings)

    pipeline = Pipeline(
        [
            transport.input(),
            stt,
            user_agg,
            llm,
            tts,
            transport.output(),
            metrics,
            recorder,
            assistant_agg,
        ]
    )

    # Order: recorder should observe LLM frames; place before output? Keep simple.
    task = PipelineTask(
        pipeline,
        params=PipelineParams(
            audio_in_sample_rate=16000,
            audio_out_sample_rate=settings.tiny_swara_sample_rate,
            allow_interruptions=True,
            enable_metrics=True,
        ),
        idle_timeout_secs=600.0,
        cancel_on_idle_timeout=False,
    )

    runner = PipelineRunner()
    await runner.run(task)