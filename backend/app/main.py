"""FastAPI entry point for the voice agent."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse

from backend.app.config import settings
from backend.app.database.database import init_db, SessionLocal
from backend.app.conversation.session import SessionRegistry

settings.ensure_dirs()
logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))

registry = SessionRegistry()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

from backend.app.api.routes import router as api_router

app.include_router(api_router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "active_sessions": registry.active_count}


from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app.mount("/static", StaticFiles(directory="frontend/src"), name="static")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse("frontend/src/index.html")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, session_id: str = "default") -> None:
    # Concurrency guard.
    if not await registry.acquire_slot():
        await websocket.accept()
        await websocket.send_json({"type": "busy", "message": "Agent is busy. Try again later."})
        await websocket.close()
        return

    await websocket.accept()
    db = SessionLocal()
    try:
        from pipecat.transports.websocket.fastapi import (
            FastAPIWebsocketParams,
            FastAPIWebsocketTransport,
        )

        params = FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            audio_in_sample_rate=16000,
            audio_out_sample_rate=settings.tiny_swara_sample_rate,
            add_wav_header=False,
        )
        transport = FastAPIWebsocketTransport(websocket, params)

        from backend.app.bot.pipeline import run_session

        await run_session(transport, session_id, db)
    except WebSocketDisconnect:
        pass
    except Exception as e:  # noqa: BLE001
        logging.exception("Session error: %s", e)
    finally:
        await db.close()
        registry.release_slot()
        registry.remove(session_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=False)