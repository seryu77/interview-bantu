import time

from .providers import LLM, TTS
from .sentences import split_sentences
from .timing import TurnTiming


def run_turn(
    llm: LLM,
    tts: TTS,
    system: str,
    messages: list[dict],
    endpointing_ms: float,
    stt_ms: float,
) -> tuple[str, TurnTiming]:
    """Satu giliran: LLM streaming, deteksi kalimat pertama, lalu TTS kalimat pertama.

    endpointing_ms dan stt_ms adalah nilai asumsi dari konfigurasi (belum ada mikrofon/STT nyata).
    """
    t0 = time.perf_counter()
    first_token_ms: float | None = None
    first_sentence_ms: float | None = None
    first_sentence = ""
    buf = ""
    full = ""

    for delta in llm.stream(system, messages):
        now_ms = (time.perf_counter() - t0) * 1000
        if first_token_ms is None:
            first_token_ms = now_ms
        full += delta
        buf += delta
        sentences, buf = split_sentences(buf)
        if sentences and first_sentence_ms is None:
            first_sentence_ms = now_ms
            first_sentence = sentences[0]

    if first_token_ms is None:
        raise RuntimeError("LLM tidak mengeluarkan teks")
    if first_sentence_ms is None:  # balasan lebih pendek dari satu kalimat penuh
        first_sentence_ms = (time.perf_counter() - t0) * 1000
        first_sentence = full.strip()

    timing = TurnTiming(
        endpointing_ms=endpointing_ms,
        stt_ms=stt_ms,
        llm_first_token_ms=first_token_ms,
        llm_first_sentence_ms=first_sentence_ms,
        tts_first_audio_ms=tts.first_audio_ms(first_sentence),
    )
    return full.strip(), timing
