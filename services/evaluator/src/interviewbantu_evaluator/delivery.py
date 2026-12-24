"""Metrik cara bicara (docs/04 D2-D4), dihitung dari jawaban SUARA saja.

Jawaban yang diketik tidak punya kecepatan bicara atau kata pengisi, jadi dimensinya N/A.
Buktinya adalah hasil ukur, bukan kutipan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .contract import EvaluationRequest
from .rubric import load_rubric

# Di bawah ini terlalu singkat untuk mengukur tempo. Di atas MAX_WPM durasinya pasti salah catat.
MIN_SPEECH_MS = 5000
MAX_WPM = 400

_SOUNDS = re.compile(r"\b(?:um+|uh+|erm+|hmm+)\b", re.IGNORECASE)
# "like" dan "you know" hanya kata pengisi bila diapit jeda (koma atau tepi kalimat).
# "I like data", "tools like Excel", dan "you know the client" bukan kata pengisi.
_PAUSED = re.compile(r"(?:^|[,.!?;])\s*(like|you know)\s*(?=[,.!?;]|$)", re.IGNORECASE)
# docs/04: "basically" dan "actually" dihitung bila berulang, jadi kemunculan pertama dimaafkan.
_REPEATED = re.compile(r"\b(basically|actually)\b", re.IGNORECASE)


def count_words(text: str) -> int:
    return len(text.split())


def count_fillers(text: str) -> int:
    repeated: dict[str, int] = {}
    for w in _REPEATED.findall(text):
        repeated[w.lower()] = repeated.get(w.lower(), 0) + 1
    # Suara pengisi dibuang dulu supaya "um, like, um" tetap terbaca sebagai "like" yang diapit jeda.
    rest = _SOUNDS.sub(",", text)
    return (
        len(_SOUNDS.findall(text))
        + len(_PAUSED.findall(rest))
        + sum(n - 1 for n in repeated.values())
    )


@dataclass(frozen=True)
class Measurement:
    score: int
    metric: str
    value: float
    unit: str


@dataclass(frozen=True)
class Speech:
    words: int
    fillers: int
    ms: int

    @property
    def minutes(self) -> float:
        return self.ms / 60000


def speech_of(request: EvaluationRequest) -> Speech | None:
    voiced = [p for p in request.parts if p.input_mode == "voice" and p.duration_ms]
    if not voiced:
        return None
    return Speech(
        words=sum(count_words(p.text) for p in voiced),
        fillers=sum(count_fillers(p.text) for p in voiced),
        ms=sum(p.duration_ms or 0 for p in voiced),
    )


def _filler_score(rate: float) -> int:
    t = load_rubric()["delivery"]["fillers_per_min"]
    if rate < t["score4_below"]:
        return 4
    return 3 if rate <= t["score3_max"] else 2 if rate <= t["score2_max"] else 1


def _pace_score(wpm: float) -> int:
    t = load_rubric()["delivery"]["wpm"]
    lo, hi = t["comfortable"]
    off = max(lo - wpm, wpm - hi, 0)
    if off == 0:
        return 4
    return 3 if off <= t["score3_margin"] else 2 if off <= t["score2_margin"] else 1


def _length_score(seconds: float, interview_type: str) -> int | None:
    t = load_rubric()["delivery"]["answer_seconds"]
    target = t["target"].get(interview_type)
    if target is None:
        return None
    lo, hi = target
    if seconds < t["score1_below"] or seconds > t["score1_above"]:
        return 1
    if lo <= seconds <= hi:
        return 4
    slack = t["score3_tolerance"]
    return 3 if lo * (1 - slack) <= seconds <= hi * (1 + slack) else 2


def measure(request: EvaluationRequest) -> dict[str, Measurement]:
    """D2, D3, D4 untuk satu jawaban. Kosong bila jawaban diketik."""
    s = speech_of(request)
    if s is None:
        return {}
    out: dict[str, Measurement] = {}
    seconds = s.ms / 1000
    length = _length_score(seconds, request.interview_type)
    if length is not None:
        out["D4"] = Measurement(length, "answer_duration", round(seconds, 1), "seconds")
    if s.ms >= MIN_SPEECH_MS:
        wpm = s.words / s.minutes
        rate = s.fillers / s.minutes
        if wpm <= MAX_WPM:
            out["D2"] = Measurement(_filler_score(rate), "fillers", round(rate, 1), "per_minute")
            out["D3"] = Measurement(_pace_score(wpm), "speaking_pace", round(wpm), "wpm")
    return out
