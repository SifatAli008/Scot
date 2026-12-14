"""Benchmark STT (Faster-Whisper) on a small audio set.

Usage:
    python eval/benchmark_stt.py --audio-dir recordings/ --model small
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio-dir", default="recordings")
    parser.add_argument("--model", default="small")
    args = parser.parse_args()

    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        print("faster-whisper not installed:", e)
        return

    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    audio_dir = Path(args.audio_dir)
    files = sorted(audio_dir.glob("*.wav"))
    if not files:
        print("No wav files found in", audio_dir)
        return
    for f in files:
        t0 = time.perf_counter()
        segments, info = model.transcribe(str(f), beam_size=1)
        text = " ".join(s.text for s in segments).strip()
        dt = time.perf_counter() - t0
        print(f"{f.name}: lang={info.language} ({info.language_probability:.2f}) time={dt:.2f}s")
        print(f"  -> {text}")


if __name__ == "__main__":
    main()