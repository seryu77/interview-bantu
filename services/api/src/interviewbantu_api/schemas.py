"""Bentuk request dan response API. Field yang tidak dikenal ditolak (422) agar salah ketik ketahuan."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

InterviewType = Literal["screening", "behavioral", "technical", "final"]
AVAILABLE_TYPES = {"screening": 15, "behavioral": 25}  # tipe hackathon (K-36) dan durasi menit

Role = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
AnswerText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SessionCreate(Strict):
    type: InterviewType
    role: Role
    jd: Annotated[str, StringConstraints(strip_whitespace=True, max_length=8000)] = ""
    level: Literal["junior", "mid", "senior"] = "junior"
    persona: Literal["friendly", "firm"] = "friendly"
    language: Literal["en"] = "en"  # hackathon: Bahasa Inggris saja (K-36)
    camera: bool = False


class AnswerIn(Strict):
    text: AnswerText
    input_mode: Literal["text", "voice"] = "text"
    duration_ms: Annotated[int, Field(ge=0, le=3_600_000)] | None = None


class EndIn(Strict):
    reason: Literal["user_ended", "completed"] = "user_ended"


class Interviewer(BaseModel):
    name: str
    voice_id: str
    model: str


class Plan(BaseModel):
    questions: int
    minutes: int


class SessionOut(BaseModel):
    id: str
    status: Literal["created", "live", "completed"]
    type: str
    role: str
    jd: str
    level: str
    persona: str
    language: str
    camera: bool
    interviewer: Interviewer
    plan: Plan
    turn_count: int
    ended_early: bool
    created_at: int
    started_at: int | None
    ended_at: int | None


class TurnOut(BaseModel):
    seq: int
    speaker: Literal["ai", "user"]
    text: str
    phase: str
    question_index: int | None
    probe: bool
    input_mode: str | None
    duration_ms: int | None
    at: int


class Exchange(BaseModel):
    """Hasil start atau answer: giliran AI baru, dan apakah interview sudah selesai."""

    session: SessionOut
    ai: list[TurnOut]
    done: bool


class Transcript(BaseModel):
    session_id: str
    turns: list[TurnOut]


class DimensionOut(BaseModel):
    id: str
    score: float
    weight: float
    evidence: str | None


class ReportOut(BaseModel):
    session_id: str
    score: int
    readiness: Literal["low", "growing", "ready", "strong"]
    signal: Literal["strongNo", "no", "yes", "strongYes"]
    dimensions: list[DimensionOut]
    answers: int
    total_words: int
    fillers: int
    avg_words: int
    wpm: int | None
    strengths: list[str]
    improve: list[str]
    rubric_version: str
    evaluator: str
