"""Benchmark LLM (Ollama qwen3:1.7b) latency with streaming TTFT.

Usage:
    python eval/benchmark_llm.py
"""
from __future__ import annotations

import json
import time
import urllib.request

from backend.app.config import settings


def run_one(prompt: str) -> None:
    url = settings.ollama_base_url.replace("/v1", "") + "/v1/chat/completions"
    # ensure /v1
    if not url.endswith("/chat/completions"):
        url = settings.ollama_base_url.rstrip("/") + "/chat/completions"
    body = {
        "model": settings.ollama_model,
        "messages": [
            {"role": "system", "content": "Reply short. No markdown."},
            {"role": "user", "content": prompt},
        ],
        "temperature": settings.ollama_temperature,
        "think": False,
        "stream": True,
    }
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    ttft = None
    chunks = 0
    full = ""
    with urllib.request.urlopen(req) as resp:
        for raw in resp:
            line = raw.decode().strip()
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                obj = json.loads(payload)
            except Exception:
                continue
            delta = obj["choices"][0]["delta"].get("content") or ""
            if delta:
                if ttft is None:
                    ttft = time.perf_counter() - t0
                chunks += 1
                full += delta
    total = time.perf_counter() - t0
    print(f"prompt={prompt!r}")
    print(f"  ttft={ttft:.3f}s total={total:.3f}s chunks={chunks}")
    print(f"  reply={full!r}")


def main() -> None:
    prompts = [
        "Hello, how are you?",
        "আমি ভালো আছি, তুমি কেমন আছো?",
        "What is the weather like today?",
    ]
    for p in prompts:
        run_one(p)


if __name__ == "__main__":
    main()
