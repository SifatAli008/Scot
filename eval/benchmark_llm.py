"""Benchmark Ollama LLM latency and RAM.

Usage:
    python eval/benchmark_llm.py
"""

from __future__ import annotations

import time

import httpx

from backend.app.config import settings


def main() -> None:
    prompts = [
        "Hello, how are you?",
        "আমি ভালো আছি, তুমি কেমন আছো?",
        "What is the weather like today?",
    ]
    for p in prompts:
        t0 = time.perf_counter()
        r = httpx.post(
            settings.ollama_base_url.replace("/v1", "") + "/api/generate",
            json={"model": settings.ollama_model, "prompt": p, "stream": False},
            timeout=120,
        )
        dt = time.perf_counter() - t0
        data = r.json()
        print(f"prompt={p!r}")
        print(f"  reply={data.get('response','')!r}")
        print(f"  time={dt:.2f}s")


if __name__ == "__main__":
    main()