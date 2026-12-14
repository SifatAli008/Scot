import pytest

from backend.app.conversation.context import SessionContext


def test_context_retention():
    ctx = SessionContext(max_turns=2)
    ctx.add("hi", "hello")
    ctx.add("how are you", "fine")
    msgs = ctx.to_messages("sys")
    # system + 2 turns * 2
    assert any(m["content"] == "hi" for m in msgs)
    assert any(m["content"] == "fine" for m in msgs)


def test_context_summary_overflow():
    ctx = SessionContext(max_turns=1)
    ctx.add("first", "one")
    ctx.add("second", "two")
    assert len(ctx.turns) == 1
    assert "first" in ctx.summary


def test_reset():
    ctx = SessionContext()
    ctx.add("a", "b")
    ctx.reset()
    assert ctx.turns == []
    assert ctx.summary == ""