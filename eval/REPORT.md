# Model Evaluation Report

## Environment
- WSL2 Ubuntu, 8 GB host RAM, ~5 GB cap to WSL2.
- Python 3.11, CPU only, no GPU.
- Measured with eval/measure_ram.py and benchmark scripts.

## Components
| Component | Model | RAM (MB) | Latency |
|---|---|---|---|
| STT | faster-whisper small INT8 | TBD | TBD |
| LLM | qwen3:1.7b Q4 (Ollama) | TBD | TBD TTFT |
| TTS | tiny-swara INT8 ONNX | TBD | TBD TTFB |
| VAD | Silero VAD | TBD | <1 ms/chunk |
| App | FastAPI + Pipecat | TBD | - |

## Gate
- Total stack resident RAM <= 3.5 GB: TBD (measure).
- End-of-speech to first audio <= 6 s: TBD (measure).
- Bangla WER baseline: TBD (set threshold after run).
- Banglish: best effort, measured quality reported separately.

## Fallbacks
- If `small` STT exceeds RAM/latency budget, fall back to `base`.
- If 1.7B LLM quality too low, try qwen3:4b Q4 only if it fits budget; otherwise keep 1.7B.
- If tiny-swara accent/pronunciation unacceptable, consider indic-tiny-tts-bengali or remote TTS via config switch.
- Hybrid fallback: set STT_PROVIDER/LLM_PROVIDER/TTS_PROVIDER=remote and provide URLs.

## Risks
- WSL2 memory cap and Windows overhead.
- Small Whisper weak on Bangla/Banglish.
- 1.7B-4B LLM weaker in Bangla than English.
- tiny-swara accent for Bangladeshi Bangla.
- CPU latency.
- Framework lock-in mitigated by provider interfaces.