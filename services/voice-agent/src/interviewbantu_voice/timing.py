from dataclasses import dataclass


def percentile(values: list[float], p: float) -> float:
    """Persentil dengan interpolasi linear. p dalam 0-100."""
    if not values:
        raise ValueError("values kosong")
    s = sorted(values)
    k = (len(s) - 1) * p / 100
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


@dataclass
class TurnTiming:
    """Semua dalam milidetik.

    Yang DIUKUR di spike v0: llm_first_token_ms dan llm_first_sentence_ms (jika provider asli).
    Yang masih ASUMSI (nilai konfigurasi, bukan ukuran): endpointing_ms, stt_ms, tts_first_audio_ms.
    """

    endpointing_ms: float
    stt_ms: float
    llm_first_token_ms: float
    llm_first_sentence_ms: float
    tts_first_audio_ms: float

    @property
    def total_ms(self) -> float:
        return self.endpointing_ms + self.stt_ms + self.llm_first_sentence_ms + self.tts_first_audio_ms
