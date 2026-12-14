import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.app.database.models import Base
from backend.app.conversation.manager import ConversationManager


@pytest_asyncio.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with factory() as session:
        yield session
    await engine.dispose()


@pytest.mark.asyncio
async def test_save_and_load_turn(db):
    manager = ConversationManager(db)
    await manager.get_or_create_session("s1")
    idx = await manager.next_turn_index("s1")
    assert idx == 1
    await manager.save_turn(
        "s1", idx, "hello", "hi there", "en", {"total_s": 1.2}
    )
    ctx = await manager.load_context("s1", max_turns=6)
    assert len(ctx.turns) == 1
    assert ctx.turns[0].user == "hello"
    assert ctx.turns[0].assistant == "hi there"


@pytest.mark.asyncio
async def test_session_isolation(db):
    manager = ConversationManager(db)
    await manager.get_or_create_session("a")
    await manager.get_or_create_session("b")
    await manager.save_turn("a", 1, "u-a", "a-a", "en", {})
    await manager.save_turn("b", 1, "u-b", "a-b", "en", {})
    ctx_a = await manager.load_context("a")
    ctx_b = await manager.load_context("b")
    assert ctx_a.turns[0].user == "u-a"
    assert ctx_b.turns[0].user == "u-b"


@pytest.mark.asyncio
async def test_reset_clears(db):
    manager = ConversationManager(db)
    await manager.get_or_create_session("s")
    await manager.save_turn("s", 1, "u", "a", "en", {})
    await manager.reset("s")
    ctx = await manager.load_context("s")
    assert ctx.turns == []