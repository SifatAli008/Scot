"""Builds the LLM context from recent turns plus a short running summary."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Turn:
    user: str
    assistant: str


@dataclass
class SessionContext:
    turns: list[Turn] = field(default_factory=list)
    summary: str = ""
    max_turns: int = 6

    def add(self, user: str, assistant: str) -> None:
        self.turns.append(Turn(user=user, assistant=assistant))
        if len(self.turns) > self.max_turns:
            # Fold oldest turns into the summary.
            overflow = self.turns[:-self.max_turns]
            self.turns = self.turns[-self.max_turns:]
            bits = []
            for t in overflow:
                bits.append(f"U: {t.user} | A: {t.assistant}")
            folded = " ".join(bits)
            if self.summary:
                self.summary = (self.summary + " " + folded).strip()
            else:
                self.summary = folded
            # Keep summary short.
            if len(self.summary) > 600:
                self.summary = self.summary[-600:]

    def reset(self) -> None:
        self.turns.clear()
        self.summary = ""

    def to_messages(self, system_prompt: str) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
        if self.summary:
            messages.append(
                {"role": "system", "content": f"Earlier conversation summary: {self.summary}"}
            )
        for t in self.turns:
            messages.append({"role": "user", "content": t.user})
            messages.append({"role": "assistant", "content": t.assistant})
        return messages