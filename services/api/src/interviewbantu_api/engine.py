"""Mesin interview: seluruh aturan sesi tanpa tipe FastAPI, supaya loop suara WebSocket bisa memakainya.

Pola setiap langkah: baca snapshot, hitung (termasuk memanggil Gemini), lalu simpan dalam SATU
transaksi. Kalau perhitungan gagal, tidak ada yang tersimpan dan klien aman mengirim ulang.

- `start` dan `answer` antre per sesi, supaya klik ganda maju satu per satu.
- `end` dan `delete` tidak ikut antre, jadi tidak pernah menunggu Gemini. Yang kalah balapan
  ketahuan dari versi sesi saat menyimpan.
"""

from __future__ import annotations

import logging
import threading
import uuid
from collections.abc import Callable, Iterator
from concurrent.futures import Executor, Future, ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

from interviewbantu_evaluator.contract import AnswerPart, EvaluationRequest, EvaluatorError
from interviewbantu_evaluator.report import Report

from .flow import (
    Decision,
    FlowState,
    decide,
    has_no_question,
    needs_review,
    opening,
    wants_repeat,
)
from .plan import Config, InterviewPlan, Planner, StandardPlanner, standard_plan
from .store import Snapshot, StaleSession, Store, now_ms
from .writer import Heard, Line, Step, Writer

log = logging.getLogger(__name__)

Evaluate = Callable[[str, list[EvaluationRequest]], Report]
# Penilaian dibatasi ib_evaluation_budget_s (90 detik). Lewat dari ini, server yang menilai sudah mati.
EVALUATION_LOST_MS = 5 * 60_000
FINISHED = ("evaluating", "completed", "failed")


class SessionNotFound(Exception):
    pass


class SessionConflict(Exception):
    """Langkah ini tidak berlaku untuk status sesi sekarang."""


@dataclass(frozen=True)
class ExchangeResult:
    snapshot: Snapshot
    ai: list[dict[str, Any]]
    done: bool


class TurnLocks:
    """Kunci per sesi yang hilang sendiri saat tidak dipakai, jadi id asing tidak menumpuk."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._locks: dict[str, tuple[threading.Lock, int]] = {}

    def __len__(self) -> int:
        return len(self._locks)

    @contextmanager
    def hold(self, key: str) -> Iterator[None]:
        with self._guard:
            lock, users = self._locks.get(key, (threading.Lock(), 0))
            self._locks[key] = (lock, users + 1)
        try:
            with lock:
                yield
        finally:
            with self._guard:
                lock, users = self._locks[key]
                if users == 1:
                    del self._locks[key]
                else:
                    self._locks[key] = (lock, users - 1)


def config_of(session: dict[str, Any]) -> Config:
    return Config(**{k: session["config"][k] for k in Config.model_fields})


def plan_of(session: dict[str, Any]) -> InterviewPlan:
    if session["plan"]:
        return InterviewPlan.model_validate(session["plan"])
    return standard_plan(config_of(session), "planner_off")  # sesi dari sebelum ada interview plan


def evaluation_requests(snap: Snapshot) -> list[EvaluationRequest]:
    """Satu permintaan per pertanyaan. Jawaban follow-up digabung, permintaan mengulang dilewati."""
    c, plan = config_of(snap.session), plan_of(snap.session)
    parts: dict[int, list[AnswerPart]] = {}
    for t in snap.turns:
        if t["speaker"] == "user" and t["kind"] == "answer":
            parts.setdefault(t["question_index"], []).append(
                AnswerPart(
                    text=t["text"],
                    prompt=t["asked"] or "",
                    input_mode=t["input_mode"] or "text",
                    duration_ms=t["duration_ms"],
                    seq=t["seq"],
                )
            )
    names = {k.id: k.name for k in plan.competencies}
    out = []
    for i, answer in sorted(parts.items()):
        q = plan.questions[i]
        out.append(
            EvaluationRequest(
                question_id=q.id,
                question_index=i,
                question=q.repeat_text or q.text,
                phase=q.phase,
                competency=names.get(q.competency or ""),
                parts=answer,
                dimensions=q.targets,
                interview_type=c.type,
                level=c.level,
                role=c.role,
                job_description=c.jd,
            )
        )
    return out


class InlineExecutor(Executor):
    """Menjalankan tugas saat itu juga, di thread pemanggil."""

    def submit(self, fn, /, *args, **kwargs) -> Future:
        done: Future = Future()
        done.set_result(fn(*args, **kwargs))
        return done


class InterviewEngine:
    def __init__(
        self,
        store: Store,
        writer: Writer,
        evaluate: Evaluate,
        planner: Planner | None = None,
        executor: Executor | None = None,
    ):
        self.store = store
        self.writer = writer
        self.planner = planner or StandardPlanner()
        self.turn_locks = TurnLocks()
        self._evaluate = evaluate
        self._executor = executor or ThreadPoolExecutor(4, thread_name_prefix="evaluation")
        # Jawaban yang sedang menunggu balasan AI: (versi sesi, giliran user).
        self._pending: dict[str, tuple[int, dict[str, Any]]] = {}

    # -- sesi ---------------------------------------------------------------

    def create(self, config: dict[str, Any]) -> Snapshot:
        plan = self.planner.plan(config_of({"config": config}))
        sid = str(uuid.uuid4())
        self.store.create(sid, config, plan.model_dump(), self.writer.name)
        return self.get(sid)

    def get(self, sid: str) -> Snapshot:
        snap = self.store.snapshot(sid)
        if snap is None:
            raise SessionNotFound(sid)
        s = snap.session
        if s["status"] == "evaluating" and now_ms() - (s["evaluating_since"] or 0) > EVALUATION_LOST_MS:
            self._finish(snap, status="failed", error="interrupted")
            return self.store.snapshot(sid) or snap
        return snap

    def delete(self, sid: str) -> None:
        if not self.store.delete(sid):
            raise SessionNotFound(sid)

    # -- percakapan ---------------------------------------------------------

    def start(self, sid: str) -> ExchangeResult:
        with self.turn_locks.hold(sid):
            snap = self.get(sid)
            if snap.session["status"] != "created":
                raise SessionConflict(f"Session is already {snap.session['status']}")
            d = opening(plan_of(snap.session))
            ai = self._speak(config_of(snap.session), d.steps, "", "")
            after = self._commit(
                snap, ai, status="live", started_at=now_ms(), flow=d.state.model_dump()
            )
            return ExchangeResult(after, after.turns, done=False)

    def answer(
        self,
        sid: str,
        text: str,
        input_mode: str = "text",
        duration_ms: int | None = None,
        turn_id: str | None = None,
    ) -> ExchangeResult:
        with self.turn_locks.hold(sid):
            snap = self.get(sid)
            if turn_id and (replay := _replay(snap, turn_id, text)):
                return replay
            s = snap.session
            if s["status"] != "live":
                raise SessionConflict(f"Session is {s['status']}, not live")
            c, plan = config_of(s), plan_of(s)
            st = FlowState(**(s["flow"] or {}))
            is_answer = not wants_repeat(text)
            user = {
                "speaker": "user",
                "text": text,
                "phase": plan.questions[st.q].phase,
                "kind": "answer" if is_answer else "repeat_request",
                "question_index": st.q,
                "input_mode": input_mode,
                "duration_ms": duration_ms,
                "turn_id": turn_id,
                "asked": st.asked if st.probed else None,
            }
            self._pending[sid] = (s["version"], user)
            try:
                d = self._listen(c, plan, st, snap, text)
                ai = self._speak(c, d.steps, st.asked, text)
                changes: dict[str, Any] = {"flow": d.state.model_dump()}
                if d.done:
                    changes |= self._evaluating(snap, early=False)
                try:
                    after = self._commit(snap, [user, *ai], **changes)
                except SessionConflict:
                    # Kiriman ulang yang sama mungkin baru saja disimpan oleh server lain.
                    if turn_id and (replay := _replay(self.get(sid), turn_id, text)):
                        return replay
                    raise
            finally:
                self._pending.pop(sid, None)
            if d.done:
                self._schedule(after)
            return ExchangeResult(after, after.turns[len(snap.turns) + 1 :], d.done)

    def _listen(
        self, c: Config, plan: InterviewPlan, st: FlowState, snap: Snapshot, text: str
    ) -> Decision:
        """Baca jawabannya (mungkin lewat Gemini), lalu tentukan langkah berikutnya."""
        q = plan.questions[st.q]
        if needs_review(plan, st, text):
            here = [t for t in snap.turns if t["question_index"] == st.q]
            answers = [t for t in here if t["speaker"] == "user" and t["kind"] == "answer"]
            nxt = plan.questions[st.q + 1]
            heard = Heard(
                question=q,
                asked=[q.repeat_text or q.text, *[t["asked"] for t in answers if t["asked"]]]
                + ([st.asked] if st.probed else []),
                answers=[*[t["text"] for t in answers], text],
                next_question=nxt.repeat_text or nxt.text,
                last_lines=[t["text"] for t in snap.turns if t["speaker"] == "ai"][-2:],
            )
            return decide(c, plan, st, text, self.writer.review(c, heard))
        reply = ""
        if q.phase == "candidate" and not wants_repeat(text) and not has_no_question(text):
            reply = self.writer.reply(c, text)
        return decide(c, plan, st, text, reply=reply)

    def end(self, sid: str) -> Snapshot:
        """Akhiri lebih awal. Jawaban yang masih menunggu balasan AI ikut disimpan dan dinilai."""
        while True:
            snap = self.get(sid)
            if snap.session["status"] in FINISHED:
                raise SessionConflict(f"Session is already {snap.session['status']}")
            version, user = self._pending.get(sid, (None, None))
            turns = [user] if user and version == snap.session["version"] else []
            try:
                after = self.store.commit(
                    sid, snap.session["version"], turns, **self._evaluating(snap, early=True)
                )
            except StaleSession:
                continue  # sebuah jawaban baru saja tersimpan, atau sesi dihapus: baca ulang
            self._schedule(after)
            return after

    def _speak(self, c: Config, steps: list[Step], question: str, answer: str) -> list[dict]:
        out = []
        for step in steps:
            line: Line = self.writer.write(c, step, question, answer)
            out.append(
                {
                    "speaker": "ai",
                    "text": line.text,
                    "phase": step.phase,
                    "kind": step.kind,
                    "question_index": step.question_index,
                    "probe": step.kind == "probe",
                    "writer": line.writer,
                }
            )
        return out

    def _commit(self, snap: Snapshot, turns: list[dict[str, Any]], **fields: Any) -> Snapshot:
        sid = snap.session["id"]
        try:
            return self.store.commit(sid, snap.session["version"], turns, **fields)
        except StaleSession:
            status = self.get(sid).session["status"]  # SessionNotFound bila sudah dihapus
            raise SessionConflict(f"Session is {status}, it changed while replying") from None

    # -- penilaian ----------------------------------------------------------

    def _evaluating(self, snap: Snapshot, early: bool) -> dict[str, Any]:
        return {
            "status": "evaluating",
            "ended_at": now_ms(),
            "evaluating_since": now_ms(),
            "ended_early": int(early),
            "eval_attempt": snap.session["eval_attempt"] + 1,
            "error": None,
        }

    def retry_evaluation(self, sid: str) -> Snapshot:
        """Nilai ulang bila gagal, atau bila laporannya hanya dari aturan cadangan."""
        snap = self.get(sid)
        s = snap.session
        fallback = s["status"] == "completed" and s["report"]["evaluator_fallback"]
        if s["status"] != "failed" and not fallback:
            raise SessionConflict(f"Session is {s['status']}, there is nothing to evaluate again")
        after = self._commit(
            snap,
            [],
            status="evaluating",
            evaluating_since=now_ms(),
            error=None,
            eval_attempt=s["eval_attempt"] + 1,
        )
        self._schedule(after)
        return after

    def _schedule(self, snap: Snapshot) -> None:
        try:
            self._executor.submit(self._run_evaluation, snap)
        except RuntimeError:  # server sedang dimatikan
            self._finish(snap, status="failed", error="interrupted")

    def _run_evaluation(self, snap: Snapshot) -> None:
        try:
            report = self._evaluate(snap.session["config"]["type"], evaluation_requests(snap))
            self._finish(snap, status="completed", report=report.model_dump())
        except EvaluatorError as e:
            self._finish(snap, status="failed", error=e.reason)
        except Exception as e:  # noqa: BLE001 - apa pun yang terjadi, sesi tidak boleh macet
            # Hanya jenis errornya: isi exception bisa memuat teks kandidat.
            log.error("evaluasi sesi %s gagal: %s", snap.session["id"], type(e).__name__)
            self._finish(snap, status="failed", error="internal_error")

    def _finish(self, snap: Snapshot, **fields: Any) -> None:
        try:
            self.store.commit(snap.session["id"], snap.session["version"], **fields)
        except StaleSession:
            log.info("sesi %s sudah dihapus sebelum penilaian selesai", snap.session["id"])


def _replay(snap: Snapshot, turn_id: str, text: str) -> ExchangeResult | None:
    user = next((t for t in snap.turns if t["turn_id"] == turn_id), None)
    if user is None:
        return None
    if user["text"] != text:
        raise SessionConflict("This turn_id was already used for a different answer")
    ai = [t for t in snap.turns if t["reply_to"] == user["seq"]]
    if not ai:  # sesi diakhiri saat jawaban ini menunggu balasan
        raise SessionConflict(f"Session is {snap.session['status']}, the answer was saved")
    return ExchangeResult(snap, ai, done=ai[-1]["kind"] == "close")
