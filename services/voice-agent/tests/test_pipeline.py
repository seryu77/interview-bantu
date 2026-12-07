from interviewbantu_voice.pipeline import run_turn
from interviewbantu_voice.providers import FakeLLM, FakeTTS


def test_run_turn_collects_reply_and_timing():
    llm = FakeLLM("Terima kasih sudah bergabung. Ceritakan tentang diri Anda?")
    reply, t = run_turn(llm, FakeTTS(150), "sys", [], endpointing_ms=800, stt_ms=200)
    assert reply == "Terima kasih sudah bergabung. Ceritakan tentang diri Anda?"
    assert t.tts_first_audio_ms == 150
    assert t.llm_first_token_ms <= t.llm_first_sentence_ms
    assert t.total_ms >= 800 + 200 + 150


def test_short_reply_without_full_sentence_still_works():
    reply, t = run_turn(FakeLLM("Oke"), FakeTTS(), "sys", [], 800, 200)
    assert reply == "Oke"
    assert t.llm_first_sentence_ms >= t.llm_first_token_ms
