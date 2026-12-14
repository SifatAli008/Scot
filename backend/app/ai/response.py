"""Helpers to prepare LLM output for speech synthesis."""

from __future__ import annotations

import re


def clean_for_speech(text: str) -> str:
    """Strip markdown and collapse whitespace."""
    text = re.sub(r"[*_`#]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def split_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    parts = re.split(r"(?<=[.!?।…])\s+", text)
    result = [p.strip() for p in parts if p.strip()]
    return result or [text]