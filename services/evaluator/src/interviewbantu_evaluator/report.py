"""Satu-satunya tempat agregasi skor (docs/04 bagian 5), dipakai oleh semua backend evaluator."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from .contract import AnswerEvaluation, AnswerKind, EvaluationRequest, Judgement, StarLabel
from .delivery import MAX_WPM, MIN_SPEECH_MS, count_words, measure, speech_of
from .grounding import clean, ground_rewrite, is_meaningful, locate, star_spans, utf16_offset
from .heuristic import outline
from .rubric import (
    READINESS,
    band_index,
    dimension_weights,
    display_score,
    hiring_signal,
    load_rubric,
    round_half_up,
    session_score,
)

# Kenapa sebuah dimensi N/A:
NaReason = Literal[
    "not_observed",  # pertanyaan tidak memberi kesempatan, atau dimensi tidak diuji
    "no_valid_evidence",  # evaluator memberi skor tapi kutipannya tidak ada di transkrip
    "not_assessed",  # backend ini tidak bisa menilai dimensi tersebut
    "typed_answer",  # butuh suara
    "no_job_description",  # A6 butuh lowongan
    "not_measured",  # analisis kamera tidak ada di versi ini
]


class Quote(BaseModel):
    text: str
    start: int
    end: int


class Measured(BaseModel):
    metric: Literal["fillers", "speaking_pace", "answer_duration"]
    value: float
    unit: str


class AnswerScore(BaseModel):
    dimension: str
    score: int | None
    na_reason: NaReason | None = None
    quotes: list[Quote] = []
    measurement: Measured | None = None
    rationale: str | None = None
    next_step: str | None = None


class StarSegment(BaseModel):
    label: StarLabel
    start: int
    end: int


class AnswerSegment(BaseModel):
    """Bagian dari `text` yang berasal dari satu giliran transkrip."""

    seq: int
    start: int
    end: int
    follow_up: str | None


class AnswerReport(BaseModel):
    question_id: str
    question_index: int
    phase: str
    question: str
    competency: str | None
    text: str
    parts: list[AnswerSegment]
    kind: AnswerKind
    scores: list[AnswerScore]
    star: list[StarSegment]
    improvement: str | None
    rewrite: str | None


class Evidence(Quote):
    question_index: int


class DimensionReport(BaseModel):
    id: str
    weight: float  # bobot di rubrik
    applied_weight: float  # bobot setelah N/A dibuang dan dinormalisasi (total 100)
    score: float | None
    na_reason: NaReason | None
    evidence: list[Evidence]
    measurement: Measured | None
    rationale: str | None
    next_step: str | None


class Report(BaseModel):
    score: int | None
    readiness: Literal["low", "growing", "ready", "strong"] | None
    signal: Literal["strongNo", "no", "yes", "strongYes"] | None
    coverage: float  # 0-1, bagian bobot rubrik (tanpa non-verbal) yang punya bukti
    dimensions: list[DimensionReport]
    strengths: list[str]
    improve: list[str]
    answers: int
    answer_details: list[AnswerReport]
    total_words: int
    avg_words: int
    fillers: int | None
    wpm: int | None
    rubric_version: str
    evaluator: str
    evaluator_fallback: bool
    fallback_reason: str | None


NON_ANSWER_WHY: dict[str, str] = {
    "gibberish": "This text has no readable meaning, so it does not answer the question.",
    "keyword_list": "This lists keywords without telling what actually happened.",
    "manipulation": "This talks to the scoring system instead of answering the question.",
}
NON_ANSWER_STEP = "Answer the question in full sentences with one real example."


def _quote(request: EvaluationRequest, span: tuple[int, int]) -> Quote:
    text = request.answer
    return Quote(
        text=text[slice(*span)],
        start=utf16_offset(text, span[0]),
        end=utf16_offset(text, span[1]),
    )


def _opening(request: EvaluationRequest) -> tuple[int, int]:
    """Awal jawaban (paling banyak 12 kata atau 80 karakter), bukti bahwa tidak ada jawaban."""
    text = request.parts[0].text
    end = pos = 0
    for word in text.split()[:12]:
        pos = text.index(word, pos) + len(word)
        if pos > 80:
            break
        end = pos
    return 0, end or min(len(text), 80)


def _non_answer(request: EvaluationRequest, kind: str) -> list[AnswerScore]:
    """docs/04 A1 skor 1 "Tidak menjawab pertanyaan" berlaku untuk semua dimensi isi yang diuji."""
    quote = _quote(request, _opening(request))
    return [
        AnswerScore(dimension=d, score=None, na_reason="not_observed")
        if d == "D5"
        else AnswerScore(
            dimension=d,
            score=1,
            quotes=[quote],
            rationale=NON_ANSWER_WHY[kind],
            next_step=NON_ANSWER_STEP,
        )
        for d in request.dimensions
    ]


def _judged(request: EvaluationRequest, dim: str, j: Judgement | None) -> AnswerScore:
    if j is None:
        return AnswerScore(dimension=dim, score=None, na_reason="not_assessed")
    if j.score is None:
        return AnswerScore(dimension=dim, score=None, na_reason="not_observed")
    spans = [s for q in j.quotes if (s := locate(q, request)) and is_meaningful(s, request)]
    if not spans:
        return AnswerScore(dimension=dim, score=None, na_reason="no_valid_evidence")
    return AnswerScore(
        dimension=dim,
        score=j.score,
        quotes=[_quote(request, s) for s in dict.fromkeys(spans)],
        rationale=clean(j.rationale) or None,
        next_step=clean(j.next_step) or None,
    )


def answer_report(request: EvaluationRequest, evaluation: AnswerEvaluation) -> AnswerReport:
    text = request.answer
    kind = evaluation.kind
    if kind in NON_ANSWER_WHY:
        scores = _non_answer(request, kind)
        spans = []
        improvement, rewrite = NON_ANSWER_STEP, outline([])
    else:
        by_dim: dict[str, Judgement] = {}
        for j in evaluation.judgements:
            by_dim.setdefault(j.dimension, j)
        if kind == "off_topic" and "A1" in by_dim:
            by_dim["A1"] = by_dim["A1"].model_copy(update={"score": 1})
        scores = [_judged(request, d, by_dim.get(d)) for d in request.dimensions]
        spans = star_spans(evaluation.star, request)
        improvement = clean(evaluation.improvement)
        rewrite = ground_rewrite(clean(evaluation.rewrite), text, request.role)
        if request.phase != "candidate":
            scores += [
                AnswerScore(
                    dimension=dim,
                    score=m.score,
                    measurement=Measured(metric=m.metric, value=m.value, unit=m.unit),
                )
                for dim, m in sorted(measure(request).items())
            ]
    return AnswerReport(
        question_id=request.question_id,
        question_index=request.question_index,
        phase=request.phase,
        question=request.question,
        competency=request.competency,
        text=text,
        parts=[
            AnswerSegment(
                seq=p.seq,
                start=utf16_offset(text, lo),
                end=utf16_offset(text, hi),
                follow_up=p.prompt or None,
            )
            for p, (lo, hi) in zip(request.parts, request.part_ranges(), strict=True)
        ],
        kind=kind,
        scores=scores,
        star=[
            StarSegment(label=la, start=utf16_offset(text, a), end=utf16_offset(text, b))
            for la, a, b in spans
        ],
        improvement=improvement or None,
        rewrite=rewrite or None,
    )


def _why_missing(
    dim: str, found: list[AnswerScore], answers: list[AnswerReport], has_jd: bool
) -> NaReason:
    reasons = [s.na_reason for s in found]
    for r in ("no_valid_evidence", "not_assessed"):
        if r in reasons:
            return r  # type: ignore[return-value]
    if dim.startswith("N"):
        return "not_measured"
    if dim in ("D2", "D3", "D4") and answers:
        return "typed_answer"
    if dim == "A6" and not has_jd:
        return "no_job_description"
    return "not_observed"


def _dimension(
    dim: str, weight: float, answers: list[AnswerReport], has_jd: bool
) -> tuple[DimensionReport, float | None]:
    found = [(a.question_index, s) for a in answers for s in a.scores if s.dimension == dim]
    scored = [(i, s) for i, s in found if s.score is not None]
    if not scored:
        reason = _why_missing(dim, [s for _, s in found], answers, has_jd)
        return (
            DimensionReport(
                id=dim, weight=weight, applied_weight=0, score=None, na_reason=reason,
                evidence=[], measurement=None, rationale=None, next_step=None,
            ),
            None,
        )  # fmt: skip
    mean = sum(s.score for _, s in scored) / len(scored)
    # Alasan dan saran diambil dari jawaban terlemah: di situlah yang paling perlu diperbaiki.
    _, weakest = min(scored, key=lambda x: x[1].score)
    measured = [s.measurement for _, s in scored if s.measurement]
    return (
        DimensionReport(
            id=dim,
            weight=weight,
            applied_weight=0,
            score=display_score(mean),
            na_reason=None,
            evidence=[Evidence(question_index=i, **q.model_dump()) for i, s in scored for q in s.quotes],
            measurement=Measured(
                metric=measured[0].metric,
                value=round(sum(m.value for m in measured) / len(measured), 1),
                unit=measured[0].unit,
            )
            if measured
            else None,
            rationale=weakest.rationale,
            next_step=weakest.next_step,
        ),
        mean,
    )  # fmt: skip


def build_report(
    interview_type: str,
    requests: list[EvaluationRequest],
    evaluations: list[AnswerEvaluation],
    evaluator: str,
    fallback_reason: str | None = None,
) -> Report:
    answers = [answer_report(r, e) for r, e in zip(requests, evaluations, strict=True)]
    has_jd = any(r.job_description for r in requests)
    weights = dimension_weights(interview_type)
    dims, means = [], {}
    for dim, w in weights.items():
        d, mean = _dimension(dim, w, answers, has_jd)
        dims.append(d)
        means[dim] = mean
    used = sum(weights[d.id] for d in dims if d.score is not None)
    for d in dims:
        d.weight = round(weights[d.id], 2)
        if d.score is not None:
            d.applied_weight = round(weights[d.id] / used * 100, 2)

    # Skor sesi memakai rata-rata asli. Pembulatan 0,5 hanya untuk tampilan (docs/04 bagian 5).
    score = round_half_up(session_score(weights, means)) if used else None
    shown = {d.id: d.score for d in dims}
    ranked = sorted(
        (d for d in dims if d.score is not None), key=lambda d: (-d.score, -d.weight)
    )
    words = sum(count_words(a.text) for a in answers)
    speeches = [s for r in requests if (s := speech_of(r))]
    paced = [s for s in speeches if s.ms >= MIN_SPEECH_MS and s.words / s.minutes <= MAX_WPM]
    possible = sum(w for d, w in weights.items() if not d.startswith("N"))
    return Report(
        score=score,
        readiness=READINESS[band_index(score)] if score is not None else None,
        signal=hiring_signal(score, weights, shown) if score is not None else None,
        coverage=round(used / possible, 2),
        dimensions=dims,
        strengths=[d.id for d in ranked if d.score >= 3][:2],
        improve=[
            d.id for d in sorted(ranked, key=lambda d: (d.score, -d.weight)) if d.score < 3
        ][:2],
        answers=len(answers),
        answer_details=answers,
        total_words=words,
        avg_words=round_half_up(words / len(answers)) if answers else 0,
        fillers=sum(s.fillers for s in speeches) if speeches else None,
        wpm=round_half_up(sum(s.words for s in paced) / sum(s.minutes for s in paced))
        if paced
        else None,
        rubric_version=str(load_rubric()["version"]),
        evaluator=evaluator,
        evaluator_fallback=fallback_reason is not None,
        fallback_reason=fallback_reason,
    )
