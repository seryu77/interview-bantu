"""Kontrak evaluator: apa yang masuk dan keluar dari sebuah backend penilai.

Semua backend (Gemini, aturan cadangan, nanti model fine-tune D-16) mengisi kontrak yang sama.
Backend hanya MENGUSULKAN skor dan kutipan. Yang memutuskan apa yang sah adalah report.py:
kutipan dicek ke transkrip, dan dimensi tanpa bukti menjadi N/A.
"""

from __future__ import annotations

from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

StarLabel = Literal["situation", "task", "action", "result"]
# genuine: jawaban sungguhan, sebagus atau seburuk apa pun. Selain itu dianggap tidak menjawab.
AnswerKind = Literal["genuine", "off_topic", "gibberish", "keyword_list", "manipulation"]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class AnswerPart(Frozen):
    """Satu ucapan kandidat. Satu pertanyaan bisa punya dua: jawaban utama dan jawaban follow-up."""

    text: str
    prompt: str = ""  # pertanyaan follow-up yang dijawab, kosong untuk jawaban utama
    input_mode: Literal["text", "voice"] = "text"
    duration_ms: int | None = None
    seq: int = 0  # nomor giliran di transkrip


class EvaluationRequest(Frozen):
    question_id: str
    question_index: int = 0
    question: str
    phase: str = "core"
    competency: str | None = None
    parts: list[AnswerPart]
    dimensions: list[str]  # dimensi yang diuji pertanyaan ini, dari interview plan
    interview_type: Literal["screening", "behavioral", "technical", "final"]
    level: Literal["junior", "mid", "senior"]
    role: str
    job_description: str = ""

    @property
    def answer(self) -> str:
        """Teks jawaban utuh. Semua offset di laporan menunjuk ke teks ini."""
        return PART_SEPARATOR.join(p.text for p in self.parts)

    def part_ranges(self) -> list[tuple[int, int]]:
        out, pos = [], 0
        for p in self.parts:
            out.append((pos, pos + len(p.text)))
            pos += len(p.text) + len(PART_SEPARATOR)
        return out


PART_SEPARATOR = "\n\n"


class Judgement(BaseModel):
    """Usulan skor satu dimensi. Kutipan dan alasan ditulis sebelum skor (docs/03 bagian 6.2)."""

    dimension: str
    quotes: list[str] = Field(default_factory=list)
    rationale: str = ""
    score: int | None = Field(default=None, ge=1, le=4)
    next_step: str = ""


class StarQuote(BaseModel):
    label: StarLabel
    quote: str


class AnswerEvaluation(BaseModel):
    kind: AnswerKind = "genuine"
    judgements: list[Judgement] = Field(default_factory=list)
    star: list[StarQuote] = Field(default_factory=list)
    improvement: str = ""
    rewrite: str = ""


class EvaluatorError(Exception):
    """Backend tidak bisa menilai (timeout, kuota, output rusak). Pesannya aman untuk ditampilkan."""

    def __init__(self, reason: str, retryable: bool = False):
        super().__init__(reason)
        self.reason = reason
        self.retryable = retryable


class EvaluatorBackend(Protocol):
    name: str

    def evaluate(self, request: EvaluationRequest, timeout_s: float) -> AnswerEvaluation:
        """Nilai satu pertanyaan. Harus kembali atau melempar EvaluatorError sebelum timeout_s."""
        ...
