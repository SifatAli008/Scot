"""Report per-component RSS RAM usage.

Run while the agent (and Ollama) are running:
    python eval/measure_ram.py
"""

from __future__ import annotations

import subprocess
import sys


def rss_mb(pid: int) -> float:
    try:
        out = subprocess.check_output(
            ["ps", "-o", "rss=", "-p", str(pid)], text=True
        ).strip()
        return int(out) / 1024.0
    except Exception:  # noqa: BLE001
        return 0.0


def find_pids(name: str) -> list[int]:
    try:
        out = subprocess.check_output(["pgrep", "-f", name], text=True).strip().split()
        return [int(x) for x in out]
    except Exception:  # noqa: BLE001
        return []


def main() -> None:
    components = {
        "ollama": "ollama",
        "agent": "uvicorn",
        "python": "python",
    }
    total = 0.0
    for label, pat in components.items():
        pids = find_pids(pat)
        for pid in pids:
            mb = rss_mb(pid)
            total += mb
            print(f"{label:10s} pid={pid:7d} rss={mb:8.1f} MB")
    print(f"{'TOTAL':10s} rss={total:8.1f} MB")


if __name__ == "__main__":
    main()