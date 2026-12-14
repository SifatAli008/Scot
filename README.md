# ai-voice-agent

Local real-time voice agent (Bangla, Banglish, English) built on Pipecat.

## Setup (WSL2 Ubuntu)

1. Install system deps: `sudo apt install -y ffmpeg espeak-ng python3.11 python3.11-venv`
2. Install Ollama: https://ollama.com/download/linux, then `ollama pull qwen3:1.7b`
3. Create venv: `python3.11 -m venv .venv && source .venv/bin/activate`
4. Install: `pip install -e .` (or `uv pip install -e .`)
5. Copy model: place tiny-swara repo under `models/tts/tiny-swara/` (see model card).
6. Copy `.env.example` to `.env` and adjust.
7. Copy `.wslconfig` to `%USERPROFILE%\.wslconfig` on Windows; `wsl --shutdown`.

## Run

```
python -m backend.app.main
# or
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 and connect a WebSocket client to /ws?session_id=demo.

## Tests

```
pytest
```

## RAM measurement

```
python eval/measure_ram.py
```

## Configuration
All settings via `.env` (pydantic-settings). Provider switches: `STT_PROVIDER`, `LLM_PROVIDER`, `TTS_PROVIDER` = local|remote.