"""Bentuk request dan response API. Field yang tidak dikenal ditolak (422) agar salah ketik ketahuan."""

from __future__ import annotations

from typing import Annotated, Literal

from interviewbantu_evaluator.report import Report
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints

from .plan import Competency, Phase, PlanReason
from .writer import StepKind

InterviewType = Literal["screening", "behavioral", "technical", "final"]
AVAILABLE_TYPES = {"screening": 15, "behavioral": 25}  # tipe hackathon (K-36) dan durasi menit
Status = Literal["created", "live", "evaluating", "completed", "failed"]

# Karakter NUL tidak bisa disimpan di Postgres dan tidak berarti apa-apa di teks. Ditulis PALING
# AKHIR di Annotated: bila di depan, panjang teks diperiksa sebelum spasinya dibuang.
NoNul = BeforeValidator(lambda v: v.replace("\0", "") if isinstance(v, str) else v)

Role = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100), NoNul]
AnswerText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000), NoNul
]
TurnId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{8,64}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SessionCreate(Strict):
    type: InterviewType
    role: Role
    jd: Annotated[str, StringConstraints(strip_whitespace=True, max_length=8000), NoNul] = ""
    level: Literal["junior", "mid", "senior"] = "junior"
    persona: Literal["friendly", "firm"] = "friendly"
    language: Literal["en"] = "en"  # hackathon: Bahasa Inggris saja (K-36)
    camera: bool = False


class AnswerIn(Strict):
    text: AnswerText
    input_mode: Literal["text", "voice"] = "text"
    duration_ms: Annotated[int, Field(ge=0, le=3_600_000)] | None = None
    turn_id: TurnId | None = None  # id yang sama = kiriman ulang, dijawab dengan hasil pertama


class EndIn(Strict):
    reason: Literal["user_ended", "completed"] = "user_ended"


class Interviewer(BaseModel):
    name: str
    voice_id: str
    model: str


class VoiceOut(BaseModel):
    """Layanan suara yang tersedia. False berarti web memakai suara browser atau mode ketik."""

    listen: bool
    speak: bool


class ListenOut(BaseModel):
    url: str
    token: str
    sample_rate: int


class SpeechOut(BaseModel):
    audio: str  # mp3, base64
    words: list[tuple[float, float]]  # detik mulai dan selesai. Kosong bila vendor tidak memberi waktu


class PlanItem(BaseModel):
    index: int
    phase: Phase
    text: str
    competency_id: str | None
    dimensions: list[str]


class Plan(BaseModel):
    questions: int
    minutes: int
    source: Literal["job_description", "standard"]
    reason: PlanReason | None
    competencies: list[Competency]
    items: list[PlanItem]


class SessionOut(BaseModel):
    id: str
    status: Status
    type: str
    role: str
    jd: str
    level: str
    persona: str
    language: str
    camera: bool
    interviewer: Interviewer
    voice: VoiceOut
    plan: Plan
    turn_count: int
    ended_early: bool
    error: str | None
    created_at: int
    started_at: int | None
    ended_at: int | None


class TurnOut(BaseModel):
    seq: int
    speaker: Literal["ai", "user"]
    kind: StepKind | Literal["answer", "repeat_request"]
    text: str
    phase: Phase
    question_index: int | None
    probe: bool
    writer: str | None
    turn_id: str | None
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


class ReportOut(Report):
    session_id: str
    status: Literal["completed"] = "completed"


class ReportPending(BaseModel):
    """Laporan belum ada: sedang dinilai (202), atau gagal dan bisa diulang (200)."""

    session_id: str
    status: Literal["evaluating", "failed"]
    error: str | None
    retryable: bool
