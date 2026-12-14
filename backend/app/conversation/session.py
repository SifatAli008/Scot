"""In-memory session registry and concurrency guard.

The agent process is stateless across restarts; session state lives in the DB
and in this in-memory cache while a session is active.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

from backend.app.conversation.context import SessionContext
from backend.app.config import settings


@dataclass
class SessionState:
    session_id: str
    context: SessionContext = field(default_factory=SessionContext)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class SessionRegistry:
    def __init__(self, max_concurrent: int | None = None) -> None:
        self._sessions: dict[str, SessionState] = {}
        self._semaphore = asyncio.Semaphore(
            max_concurrent if max_concurrent is not None else settings.max_concurrent_sessions
        )

    def get_or_create(self, session_id: str) -> SessionState:
        if session_id not in self._sessions:
            self._sessions[session_id] = SessionState(session_id=session_id)
        return self._sessions[session_id]

    def remove(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    async def acquire_slot(self) -> bool:
        # Non-blocking acquire.
        if self._semaphore.locked():
            # check if any slot free
            pass
        try:
            await asyncio.wait_for(self._semaphore.acquire(), timeout=0.01)
            return True
        except (asyncio.TimeoutError, Exception):
            return False

    def release_slot(self) -> None:
        try:
            self._semaphore.release()
        except ValueError:
            pass

    @property
    def active_count(self) -> int:
        # best-effort
        return len(self._sessions)