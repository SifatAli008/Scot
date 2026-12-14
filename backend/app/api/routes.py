"""REST API routes for sessions and transcripts."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.database.database import get_session
from backend.app.database.models import Session as SessionModel
from backend.app.database.models import Turn as TurnModel

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/sessions")
async def list_sessions(db: AsyncSession = Depends(get_session)) -> list[dict]:
    result = await db.execute(select(SessionModel))
    sessions = result.scalars().all()
    return [{"session_id": s.session_id, "created_at": str(s.created_at)} for s in sessions]


@router.get("/sessions/{session_id}/turns")
async def list_turns(session_id: str, db: AsyncSession = Depends(get_session)) -> list[dict]:
    result = await db.execute(
        select(SessionModel).where(SessionModel.session_id == session_id)
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="session not found")
    result = await db.execute(
        select(TurnModel).where(TurnModel.session_id == session.id).order_by(TurnModel.turn_index)
    )
    turns = result.scalars().all()
    return [
        {
            "turn_index": t.turn_index,
            "user_text": t.user_text,
            "assistant_text": t.assistant_text,
            "language": t.language,
            "latency": {
                "vad_end_turn_s": t.vad_end_turn_s,
                "stt_s": t.stt_s,
                "llm_ttft_s": t.llm_ttft_s,
                "tts_ttfb_s": t.tts_ttfb_s,
                "total_s": t.total_s,
            },
        }
        for t in turns
    ]


@router.post("/sessions/{session_id}/reset")
async def reset_session(session_id: str, db: AsyncSession = Depends(get_session)) -> dict:
    from backend.app.conversation.manager import ConversationManager

    manager = ConversationManager(db)
    await manager.reset(session_id)
    return {"status": "reset", "session_id": session_id}