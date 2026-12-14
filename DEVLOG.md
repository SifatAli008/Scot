# DEVLOG

## Decisions
- Pipecat 1.x for streaming/turn-taking/interruptions.
- STT: faster-whisper small INT8, greedy (beam_size=1), auto language.
- LLM: Ollama qwen3:1.7b Q4, thinking mode off, short context 2048.
- TTS: tiny-swara INT8 ONNX via onnxruntime, Bengali-patched frontend.
- DB: SQLite via SQLAlchemy (async), PostgreSQL later.
- State: agent stateless; session state in DB + in-memory cache.

## Open issues
- Phase 2 benchmarks (RAM/latency/WER) not yet measured on target hardware.
- tiny-swara accent for Bangladeshi Bangla to be evaluated.
- Remote provider implementations are placeholders.
- Turn recorder persistence depends on LLM context message availability.