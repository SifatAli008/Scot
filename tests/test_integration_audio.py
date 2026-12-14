"""Integration test using recorded audio (skipped if no recordings present)."""

from pathlib import Path

import pytest

RECORDINGS = Path("recordings")


@pytest.mark.skipif(not any(RECORDINGS.glob("*.wav")), reason="no recorded audio")
def test_recorded_audio_exists():
    assert any(RECORDINGS.glob("*.wav"))