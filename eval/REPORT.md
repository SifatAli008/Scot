# Model Evaluation Report

## Environment
- WSL2 Ubuntu, 8 GB host RAM, ~5 GB cap to WSL2.
- Python 3.11, CPU only, no GPU.
- Measured with eval/measure_ram.py and benchmark scripts.

## Components
| Component | Model | RAM (MB) | Latency |
|---|---|---|---|
| STT | faster-whisper small INT8 | ~500 MB (est., not isolated) | cold 8.64 s, warm 6.76 s for 1.23 s audio; base model 5.46 s |
| LLM | qwen3:1.7b Q4 (Ollama) | 1820 MB (llama-server) | TTFT 6.9-15.2 s warm (think disabled); full reply 12.9-19.7 s |
| TTS | tiny-swara INT8 ONNX | included in app | gen 0.03-0.05 s for 1.2-2.2 s audio (24-53x RT) |
| VAD | Silero VAD | included in app | <1 ms/chunk |
| App | FastAPI + Pipecat | 76 MB (uvicorn) | - |

## Gate
- Total stack resident RAM <= 3.5 GB: UNVERIFIED — 2.08 GB measured with Ollama model loaded + agent; STT not loaded in that run. Estimated ~2.6 GB with STT (estimate, not measured).
- End-of-speech to first audio <= 6 s: FAIL — end-to-end measurement attempted with synthetic (espeak-ng and TTS-generated) audio; Silero VAD did not trigger on synthetic speech, pipeline cancelled by 60 s idle timeout. Component-sum estimate (warm): VAD stop 0.5 s + STT 6.8 s + LLM TTFT 6.9-15.2 s + TTS 0.03 s = 14.2-22.5 s. Dominated by STT and LLM.
- Bangla WER baseline: STT on TTS-generated Bangla audio yielded 'অমী বালো অচী' vs 'আমি ভালো আছি।' (3 substitutions) — rough WER ~0.75 on synthetic; needs real recordings.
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