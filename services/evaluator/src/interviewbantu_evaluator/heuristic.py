"""Evaluator berbasis aturan sederhana (versi demo).

Port dari apps/web/src/lib/evaluate.ts supaya web dan API memberi skor yang sama.
Ini bukan evaluator sungguhan: evaluator Gemini lalu model fine-tune (D-16) akan menggantikannya.
Rumus skor sesi mengikuti docs/04 bagian 5, bobot diambil dari packages/rubric/rubric.v1.yaml.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .rubric import load_rubric

EVALUATOR_NAME = "demo-rules-v1"

# Dimensi yang bisa diperkirakan dari teks saja. Bobot delivery dibagi ke D1, D2, D4.
TEXT_DIMS = ("A1", "A2", "A3", "A6", "A7", "A8", "A9")
DELIVERY_SPLIT = {
    "screening": {"D1": 7, "D2": 7, "D4": 6},
    "behavioral": {"D1": 5, "D2": 4, "D4": 4},
}

FILLERS = re.compile(r"\b(um+|uh+|erm|like|you know|basically|actually)\b", re.IGNORECASE)


def count_words(text: str) -> int:
    return len(text.split())


def count_fillers(text: str) -> int:
    return len(FILLERS.findall(text))


@dataclass
class Answer:
    text: str
    input_mode: str = "text"
    duration_ms: int | None = None


@dataclass
class DimResult:
    id: str
    score: float
    weight: float
    evidence: str | None = None


@dataclass
class Report:
    score: int
    readiness: str
    signal: str
    dims: list[DimResult]
    answers: int
    total_words: int
    fillers: int
    avg_words: int
    wpm: int | None
    strengths: list[str] = field(default_factory=list)
    improve: list[str] = field(default_factory=list)
    rubric_version: str = ""
    evaluator: str = EVALUATOR_NAME


def weights_for(interview_type: str, rubric: dict | None = None) -> dict[str, float]:
    rubric = rubric or load_rubric()
    kind = "behavioral" if interview_type == "behavioral" else "screening"
    table = rubric["weights"][kind]
    w = {d: float(table[d]) for d in TEXT_DIMS if d in table}
    w.update({d: float(v) for d, v in DELIVERY_SPLIT[kind].items()})
    return w


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in parts if count_words(s) >= 5]


def _picker(answers: list[str]):
    used: set[str] = set()

    def pick(pattern: re.Pattern[str]) -> str | None:
        for a in answers:
            for s in _sentences(a):
                if s not in used and pattern.search(s):
                    used.add(s)
                    return s
        return None

    return pick


def _half(n: float) -> float:
    return round(max(1.0, min(4.0, n)) * 2) / 2


def evaluate(interview_type: str, role: str, answers: list[Answer]) -> Report:
    rubric = load_rubric()
    weights = weights_for(interview_type, rubric)
    texts = [a.text for a in answers]
    all_text = " ".join(texts)
    total_words = count_words(all_text)
    fillers = count_fillers(all_text)
    avg = total_words / len(texts) if texts else 0.0

    voiced = [a for a in answers if a.input_mode == "voice" and (a.duration_ms or 0) > 3000]
    voiced_ms = sum(a.duration_ms or 0 for a in voiced)
    wpm = (
        round(sum(count_words(a.text) for a in voiced) / (voiced_ms / 60000)) if voiced_ms else None
    )

    numbers = len(re.findall(r"\b\d+(\.\d+)?\b|percent|%", all_text, re.IGNORECASE))
    i_count = len(re.findall(r"\bI\b|\bI'm\b|\bI've\b|\bmy\b", all_text))
    we_count = len(re.findall(r"\bwe\b|\bour\b|\bteam\b", all_text, re.IGNORECASE))
    star_patterns = [
        r"\b(when|during|at the time|last (year|semester|month))\b",
        r"\b(my (task|job|role|goal)|I needed to|I was responsible)\b",
        r"\b(I (decided|organized|built|wrote|talked|created|led|proposed|set up|asked))\b",
        r"\b(result|so we|in the end|increased|reduced|improved|saved|grew)\b",
    ]
    star_hits = sum(1 for p in star_patterns if re.search(p, all_text, re.IGNORECASE))
    reflect = bool(
        re.search(
            r"\b(learned|next time|I would|differently|lesson|realized)\b", all_text, re.IGNORECASE
        )
    )
    motive = bool(
        re.search(
            r"\b(because|interested|excited|passion|enjoy|want to|motivat)\w*",
            all_text,
            re.IGNORECASE,
        )
    )
    filler_rate = fillers / total_words * 100 if total_words else 0.0
    first_role_word = (role.split() or ["x"])[0]

    raw = {
        "A1": 3.5 if avg >= 40 else 2.5 if avg >= 20 else 1.5,
        "A2": 1 + star_hits * 0.75,
        "A3": 4 if numbers >= 3 else 3 if numbers >= 1 else 2 if avg > 40 else 1.5,
        "A6": 3 if re.search(re.escape(first_role_word), all_text, re.IGNORECASE) else 2.5,
        "A7": 3 if motive else 2,
        "A8": 3.5 if reflect else 2,
        "A9": 3 if we_count and i_count else 2.5 if we_count else 2,
        "D1": 3 if 30 <= avg <= 180 else 2,
        "D2": 4 if filler_rate < 2 else 3 if filler_rate < 4 else 2 if filler_rate < 8 else 1,
        "D4": 3.5 if 40 <= avg <= 250 else 2.5 if avg >= 20 else 1.5,
    }

    pick = _picker(texts)
    evidence = {
        "A2": pick(
            re.compile(
                r"\b(I (decided|organized|built|wrote|talked|created|led|proposed|set up|asked))\b",
                re.IGNORECASE,
            )
        ),
        "A3": pick(re.compile(r"\d|percent|%", re.IGNORECASE)),
        "A7": pick(re.compile(r"\b(because|interested|excited|enjoy|want to)\b", re.IGNORECASE)),
        "A8": pick(
            re.compile(
                r"\b(learned|next time|I would|differently|lesson|realized)\b", re.IGNORECASE
            )
        ),
        "A9": pick(re.compile(r"\b(we|team|together)\b", re.IGNORECASE)),
        "A1": pick(re.compile(r"\w")),
    }

    dims = [
        DimResult(id=d, weight=w, score=_half(raw[d]) if texts else 1.0, evidence=evidence.get(d))
        for d, w in weights.items()
    ]
    sum_w = sum(d.weight for d in dims)
    score = round(sum(d.weight * (d.score - 1) / 3 for d in dims) / sum_w * 100) if texts else 0

    readiness = (
        "strong" if score >= 80 else "ready" if score >= 60 else "growing" if score >= 40 else "low"
    )
    main_low = any(d.weight >= 10 and d.score <= 1 for d in dims)
    if main_low:
        signal = "no" if score >= 40 else "strongNo"
    else:
        signal = (
            "strongYes"
            if score >= 80
            else "yes"
            if score >= 60
            else "no"
            if score >= 40
            else "strongNo"
        )

    ranked = sorted(dims, key=lambda d: (-d.score, -d.weight))
    return Report(
        score=score,
        readiness=readiness,
        signal=signal,
        dims=dims,
        answers=len(texts),
        total_words=total_words,
        fillers=fillers,
        avg_words=round(avg),
        wpm=wpm,
        strengths=[d.id for d in ranked if d.score >= 3][:2],
        improve=[d.id for d in reversed(ranked) if d.score < 3][:2],
        rubric_version=str(rubric["version"]),
    )
