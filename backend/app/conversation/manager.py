"""Conversation manager: ties session state, context window and DB storage."""

from __future__ import annotations

import logging
import time
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.conversation.context import SessionContext
from backend.app.database.models import Session as SessionModel
from backend.app.database.models import Turn as TurnModel

logger = logging.getLogger(__name__)


class ConversationManager:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_or_create_session(self, session_id: str) -> SessionModel:
        result = await self.db.execute(
            select(SessionModel).where(SessionModel.session_id == session_id)
        )
        session = result.scalar_one_or_none()
        if session is None:
            session = SessionModel(session_id=session_id)
            self.db.add(session)
            await self.db.commit()
            await self.db.refresh(session)
        return session

    async def load_context(self, session_id: str, max_turns: int = 6) -> SessionContext:
        session = await self.get_or_create_session(session_id)
        ctx = SessionContext(max_turns=max_turns)
        ctx.summary = session.summary or ""
        # load recent turns
        result = await self.db.execute(
            select(TurnModel)
            .where(TurnModel.session_id == session.id)
            .order_by(TurnModel.turn_index.desc())
            .limit(max_turns)
        )
        rows = list(result.scalars().all())
        rows.reverse()
        for r in rows:
            ctx.turns.append(
                __import__("backend.app.conversation.context", fromlist=["Turn"]).Turn(
                    user=r.user_text, assistant=r.assistant_text
                )
            )
        return ctx

    async def save_turn(
        self,
        session_id: str,
        turn_index: int,
        user_text: str,
        assistant_text: str,
        language: str | None,
        timings: dict[str, float | None],
    ) -> None:
        session = await self.get_or_create_session(session_id)
        turn = TurnModel(
            session_id=session.id,
            turn_index=turn_index,
            user_text=user_text,
            assistant_text=assistant_text,
            language=language,
            vad_end_turn_s=timings.get("vad_end_turn_s"),
            stt_s=timings.get("stt_s"),
            llm_ttft_s=timings.get("llm_ttft_s"),
            tts_ttfb_s=timings.get("tts_ttfb_s"),
            total_s=timings.get("total_s"),
        )
        self.db.add(turn)
        await self.db.commit()

    async def update_summary(self, session_id: str, summary: str) -> None:
        session = await self.get_or_create_session(session_id)
        session.summary = summary
        await self.db.commit()

    async def reset(self, session_id: str) -> None:
        session = await self.get_or_create_session(session_id)
        # delete turns
        from sqlalchemy import delete

        await self.db.execute(delete(TurnModel).where(TurnModel.session_id == session.id))
        session.summary = None
        await self.db.commit()

    async def close(self, session_id: str) -> None:
        await self.reset(session_id)

    async def next_turn_index(self, session_id: str) -> int:
        session = await self.get_or_create_session(session_id)
        result = await self.db.execute(
            select(TurnModel.turn_index)
            .where(TurnModel.session_id == session.id)
            .order_by(TurnModel.turn_index.desc())
            .limit(1)
        )
        last = result.scalar_one_or_none()
        return (last or 0) + 1

    @staticmethod
    def now() -> float:
        return time.perf_counter()