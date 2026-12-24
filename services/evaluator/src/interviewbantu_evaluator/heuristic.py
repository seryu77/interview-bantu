"""Evaluator cadangan berbasis aturan, dipakai saat Gemini tidak tersedia dan untuk tes.

Sengaja pelit:
- skor tertinggi 3, karena aturan tidak bisa memastikan sebuah jawaban "sangat baik";
- dimensi yang butuh pemahaman isi (A4, A5, D1, D5, T1-T4) tidak dinilai sama sekali;
- kata kunci saja tidak cukup: teks harus terbaca sebagai kalimat (lihat `answer_kind`).
"""

from __future__ import annotations

import re

from .contract import (
    AnswerEvaluation,
    AnswerKind,
    EvaluationRequest,
    Judgement,
    StarLabel,
    StarQuote,
)
from .delivery import count_words

EVALUATOR_NAME = "rules-v2"

_WORD = re.compile(r"[A-Za-z']+")
# Kata fungsi Bahasa Inggris. Kalimat wajar berisi sekitar 35-55% kata ini.
_FUNCTION_TEXT = (
    "a an the and or but so if then than that this these those there here it its it's i i'm i've i'd "
    "me my mine we we're our us you your he she they them their his her him who which what when where "
    "why how is am are was were be been being do does did don't didn't have has had having can could "
    "will would should may might must not no yes to of in on at by for from with about into over after "
    "before during as because while until up out off all any some more most much many very just also "
    "only one two first last each every other another own same too now well"
)
_FUNCTION = frozenset(_FUNCTION_TEXT.split())
_STUFFING = re.compile(
    r"\b(leader\w*|team\w*|synerg\w*|initiative|result\w*|impact\w*|increas\w*|improv\w*|"
    r"reduc\w*|achiev\w*|deliver\w*|decid\w*|led|manag\w*|learn\w*|collaborat\w*|communicat\w*|"
    r"innovat\w*|strateg\w*|passion\w*|motivat\w*|stakeholder\w*|metric\w*|growth|percent|"
    r"situation|task|action|star|solution\w*|problem\w*|proactive|dynamic|excellen\w*)\b|%",
    re.IGNORECASE,
)

_ACTION = re.compile(
    r"\bI (?:then |also |personally |quickly )?(?:decided|organi[sz]ed|built|wrote|talked|created|"
    r"led|proposed|set up|asked|called|made|designed|started|showed|presented|planned|fixed|"
    r"analy[sz]ed|explained|suggested|worked|ran|scheduled|trained|tested|moved|split|coordinated)\b",
    re.IGNORECASE,
)
_SITUATION = re.compile(
    r"\b(when I|when we|when our|during (?:my|our|the)|last (?:year|semester|month|summer)|"
    r"at (?:the time|my)|in my (?:final|first|second|third|last|previous)|our \w+ (?:wanted|asked))\b",
    re.IGNORECASE,
)
_TASK = re.compile(
    r"\b(my (?:task|job|role|goal|responsibility)|I (?:needed|had) to|we (?:needed|had) to|"
    r"I was (?:responsible|asked|in charge)|I led)\b",
    re.IGNORECASE,
)
_RESULT = re.compile(
    r"\b(in the end|as a result|the result was|eventually|finally|"
    r"(?:increased|reduced|improved|grew|dropped|saved|rose|fell|cut|went (?:up|down))\b.*\d|"
    r"we (?:launched|finished|delivered|shipped))",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"\b\d+(?:[.,]\d+)?\b|\bpercent\b|%", re.IGNORECASE)
_REFLECT = re.compile(
    r"\b(I (?:learned|learnt|realized|realised)|next time I|taught me|I would (?:have|do))\b",
    re.IGNORECASE,
)
_MOTIVE = re.compile(
    r"\b(because|interested in|excited (?:about|by)|I want to|I enjoy)\b", re.IGNORECASE
)
_OTHERS = re.compile(
    r"\b(team|teammates?|colleagues?|manager|client|designer|he|she|they|them|him|her)\b",
    re.IGNORECASE,
)
_I = re.compile(r"\bI\b|\bI'm\b|\bI've\b")
_PERK = re.compile(r"\b(salary|pay|paid|leave|holiday|vacation|benefits?|hours)\b", re.IGNORECASE)
_ROLE_QUESTION = re.compile(
    r"\b(team|expect\w*|challeng\w*|success|priorit\w*|first (?:month|three|90|week)|goals?)\b",
    re.IGNORECASE,
)
_DECLINE = re.compile(r"^\W*(no|nope|none|nothing|not really|i don't|i'm good)\b", re.IGNORECASE)


def answer_kind(text: str) -> AnswerKind:
    """Gerbang kewajaran. Jawaban sangat pendek tetap genuine: skornya rendah lewat aturan biasa."""
    words = [w.lower() for w in _WORD.findall(text)]
    letters = sum(len(w) for w in words)
    if not words or letters < len(re.sub(r"\s", "", text)) * 0.4:
        return "gibberish"
    if max(map(len, words)) > 30:
        return "gibberish"
    if len(words) < 6:
        return "genuine"
    function = sum(w in _FUNCTION for w in words) / len(words)
    stuffed = len(_STUFFING.findall(text)) / len(words)
    unique = len(set(words)) / len(words)
    if stuffed >= 0.25 or (function < 0.25 and stuffed >= 0.12):
        return "keyword_list"
    if function < 0.15 or (len(words) >= 20 and unique < 0.25):
        return "gibberish"
    return "genuine"


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def _star(text: str) -> list[StarQuote]:
    """Satu label per kalimat. Hasil dan aksi dicek lebih dulu karena polanya paling spesifik."""
    out: list[StarQuote] = []
    for s in sentences(text):
        if count_words(s) < 4:
            continue
        label: StarLabel | None = (
            "result"
            if _RESULT.search(s)
            else "situation"
            if _SITUATION.search(s) and not out
            else "action"
            if _ACTION.search(s)
            else "task"
            if _TASK.search(s)
            else "situation"
            if _SITUATION.search(s)
            else None
        )
        if label:
            out.append(StarQuote(label=label, quote=s))
    return out


def _find(text: str, pattern: re.Pattern[str]) -> str | None:
    return next((s for s in sentences(text) if pattern.search(s)), None)


def _overlap(text: str, reference: str) -> tuple[int, str | None]:
    """Jumlah kata isi yang sama dengan `reference`, dan kalimat pertama yang memuatnya."""

    def content(t: str) -> set[str]:
        return {w.lower() for w in _WORD.findall(t) if len(w) > 3} - _FUNCTION

    shared = content(text) & content(reference)
    quote = next((s for s in sentences(text) if content(s) & shared), None)
    return len(shared), quote


NEXT = {
    "A1": "Open with the direct answer to the question, then give the background.",
    "A2": "Tell it in order: the situation, your task, what you did, and how it ended.",
    "A3": "Name one specific example, say what you did yourself, and add a number for the impact.",
    "A6": "Pick a requirement from the job description and match it with something you have done.",
    "A7": "Give a reason that only fits this role or industry, and link it to your career plan.",
    "A8": "Say what you got wrong, what you changed, and how you know the change worked.",
    "A9": "Describe what you did to bring the other people along and what came of it.",
    "A10": "Ask about the team, what is expected of you, or the main challenge of the role.",
}


def _judge(req: EvaluationRequest, star: list[StarQuote]) -> list[Judgement]:
    text = req.answer
    words = count_words(text)
    labels = {s.label for s in star}
    first = sentences(text)[0]
    out: dict[str, Judgement] = {}

    def add(dim: str, score: int, quote: str | None, why: str) -> None:
        out[dim] = Judgement(
            dimension=dim, score=score, quotes=[quote or first], rationale=why, next_step=NEXT[dim]
        )

    add(
        "A1",
        3 if words >= 40 else 2 if words >= 15 else 1,
        first,
        "Estimated from length only: "
        + ("the answer is developed." if words >= 40 else "the answer is short."),
    )

    action = next((s.quote for s in star if s.label == "action"), None)
    result = next((s.quote for s in star if s.label == "result"), None)
    core = {"action", "result"} <= labels
    context = bool({"situation", "task"} & labels)
    add(
        "A2",
        3 if core and context else 2 if len(labels) >= 2 else 1,
        action or result,
        "Parts of the story found: " + (", ".join(sorted(labels)) if labels else "none") + ".",
    )

    number = _find(text, _NUMBER)
    if action and number:
        add("A3", 3, number, "You describe your own action and back it with a number.")
    elif action:
        add("A3", 2, action, "You describe your own action, but not its measurable effect.")
    else:
        add("A3", 1, None, "No concrete personal action was found.")

    if req.job_description:
        shared, quote = _overlap(text, req.job_description)
        score = 3 if shared >= 4 and action else 2 if shared >= 2 else 1
        add("A6", score, quote, f"{shared} terms in common with the job description.")

    motive = _find(text, _MOTIVE)
    if motive:
        specific, _ = _overlap(motive, f"{req.role} {req.job_description}")
        add(
            "A7",
            3 if specific else 2,
            motive,
            "Your reason mentions this role." if specific else "Your reason fits any company.",
        )
    else:
        add("A7", 1, None, "No reason for your interest was found.")

    reflect = _find(text, _REFLECT)
    if reflect:
        add("A8", 3 if action else 2, reflect, "You say what you took from it.")
    else:
        add("A8", 1, None, "No reflection on yourself was found.")

    others = _find(text, _OTHERS)
    if others and action and _I.search(text):
        add("A9", 3, action, "You act yourself while working with other people.")
    elif others:
        add("A9", 2, others, "Other people appear, but your own initiative is not clear.")
    else:
        add("A9", 1, None, "No collaboration was described.")

    if _DECLINE.match(text) and "?" not in text:
        add("A10", 1, None, "You did not ask anything.")
    elif _ROLE_QUESTION.search(text) and not _PERK.search(text):
        add("A10", 3, _find(text, _ROLE_QUESTION), "You ask about the work itself.")
    else:
        add("A10", 2, None, "The answer is usually in the job posting.")

    return [out[d] for d in req.dimensions if d in out]


BLANKS: dict[StarLabel, str] = {
    "situation": "[Situation: where and when did this happen?]",
    "task": "[Task: what were you responsible for?]",
    "action": "[Action: what did you do yourself, step by step?]",
    "result": "[Result: what changed, with a number if you have one?]",
}


def outline(star: list[StarQuote]) -> str:
    """Susunan ulang STAR dari kalimat kandidat sendiri. Bagian yang hilang menjadi isian kosong."""
    return " ".join(
        " ".join(s.quote for s in star if s.label == label) or blank
        for label, blank in BLANKS.items()
    )


class HeuristicEvaluator:
    name = EVALUATOR_NAME

    def evaluate(self, request: EvaluationRequest, timeout_s: float = 0) -> AnswerEvaluation:
        text = request.answer
        kind = answer_kind(text)
        if kind != "genuine":
            return AnswerEvaluation(kind=kind)  # skor dan sarannya diisi seragam oleh report.py
        star = _star(text) if request.phase != "candidate" else []
        judgements = _judge(request, star)
        weakest = min(judgements, key=lambda j: j.score or 4, default=None)
        return AnswerEvaluation(
            judgements=judgements,
            star=star,
            improvement=weakest.next_step if weakest else NEXT["A1"],
            rewrite=outline(star) if request.phase != "candidate" else "",
        )
