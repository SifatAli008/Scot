"""Benchmark tiny-swara TTS latency.

Usage:
    python eval/benchmark_tts.py
"""

from __future__ import annotations

import time

from backend.app.bot.services.tiny_swara_tts import TinySwaraTTSService


def main() -> None:
    tts = TinySwaraTTSService(voice="BF")
    sentences = [
        "আমি ভালো আছি।",
        "Hello, how are you?",
        "গতকাল আমি খুব ব্যস্ত ছিলাম।",
    ]
    for s in sentences:
        t0 = time.perf_counter()
        # synthesize via underlying model
        audio = tts._tts.synthesize(s)
        dt = time.perf_counter() - t0
        print(f"{s!r}: audio={len(audio)/24000:.2f}s gen_time={dt:.3f}s rt_factor={len(audio)/24000/dt:.1f}x")


if __name__ == "__main__":
    main()