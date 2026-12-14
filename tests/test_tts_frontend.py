from backend.app.ai.response import clean_for_speech, split_sentences
from backend.app.bot.services.tiny_swara_tts import TinySwaraTTSService


def test_clean_for_speech():
    assert clean_for_speech("Hello **world**!") == "Hello world!"


def test_split_sentences():
    out = split_sentences("First sentence. Second sentence!")
    assert out == ["First sentence.", "Second sentence!"]


def test_tts_split_sentences():
    out = TinySwaraTTSService._split_sentences("আমি ভালো। তুমি কেমন?")
    assert len(out) == 2