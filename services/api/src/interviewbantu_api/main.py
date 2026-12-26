"""API InterviewBantu (FastAPI), versi hackathon (K-36): tanpa auth, interview lewat REST berbasis teks.

Alur satu sesi:
    POST /sessions                buat sesi dan interview plan (created)
    POST /sessions/{id}/start     sapaan pembuka Gembul (live)
    POST /sessions/{id}/answer    jawaban user, balasan AI (berulang sampai done = true)
    POST /sessions/{id}/listen    token sekali jalan untuk pengenalan suara (voice.py)
    GET  /sessions/{id}/turns/{seq}/speech   suara satu giliran AI, dengan waktu per kata
    POST /sessions/{id}/end       akhiri lebih awal (opsional)
    GET  /sessions/{id}/report    202 selama evaluating, lalu laporan (completed) atau failed
    POST /sessions/{id}/evaluate  nilai ulang bila gagal atau memakai aturan cadangan

File ini hanya menerjemahkan HTTP. Aturan interview ada di engine.py.
Tidak ada endpoint daftar sesi: tanpa auth, itu akan membuka sesi milik semua orang.
"""

from __future__ import annotations

import logging
from dataclasses import asdict
from functools import partial
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from interviewbantu_evaluator.contract import EvaluationRequest
from interviewbantu_evaluator.gemini_backend import GeminiEvaluator
from interviewbantu_evaluator.gemini_client import GeminiClient
from interviewbantu_evaluator.heuristic import HeuristicEvaluator
from interviewbantu_evaluator.report import Report
from interviewbantu_evaluator.runner import evaluate_interview

from .config import Settings, settings
from .engine import (
    Evaluate,
    ExchangeResult,
    InlineExecutor,
    InterviewEngine,
    SessionConflict,
    SessionNotFound,
    plan_of,
)
from .plan import INTERVIEWER_NAME, GeminiPlanner, Planner, StandardPlanner
from .postgres_store import PostgresStore
from .schemas import (
    AVAILABLE_TYPES,
    AnswerIn,
    EndIn,
    Exchange,
    ListenOut,
    PlanItem,
    ReportOut,
    ReportPending,
    SessionCreate,
    SessionOut,
    SpeechOut,
    Transcript,
    TurnOut,
    VoiceOut,
)
from .store import Snapshot, StorageUnavailable, Store, now_ms
from .voice import Voice, VoiceUnavailable
from .writer import GeminiWriter, ScriptWriter, Writer

log = logging.getLogger(__name__)

DAY_MS = 24 * 60 * 60 * 1000
MAX_VOICE_MS = 2 * 60 * 60 * 1000
CLOSING_MS = 2 * 60 * 1000


def _open_store(cfg: Settings) -> Store:
    if cfg.postgres_url:
        return PostgresStore(cfg.postgres_url)
    path = cfg.db_path
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    return Store(path)


def rules_only(interview_type: str, requests: list[EvaluationRequest]) -> Report:
    return evaluate_interview(interview_type, requests, HeuristicEvaluator())


def build_engine(cfg: Settings) -> InterviewEngine:
    def client(model: str) -> GeminiClient:
        return GeminiClient(cfg.gemini_api_key.get_secret_value(), model)

    writer: Writer = ScriptWriter()
    planner: Planner = StandardPlanner()
    evaluate: Evaluate = rules_only
    if cfg.use_gemini_writer:
        writer = GeminiWriter(client(cfg.gemini_model), cfg.ib_writer_timeout_s)
    if cfg.use_gemini_planner:
        planner = GeminiPlanner(client(cfg.gemini_model), cfg.ib_planner_timeout_s)
    if cfg.use_gemini_evaluator:
        evaluate = partial(
            evaluate_interview,
            backend=GeminiEvaluator(client(cfg.gemini_evaluator_model or cfg.gemini_model)),
            fallback=HeuristicEvaluator(),
            budget_s=cfg.ib_evaluation_budget_s,
            call_timeout_s=cfg.ib_evaluator_timeout_s,
        )
    executor = InlineExecutor() if cfg.ib_evaluate_inline else None
    return InterviewEngine(_open_store(cfg), writer, evaluate, planner, executor)


def session_out(snap: Snapshot, voice: Voice) -> SessionOut:
    s, c = snap.session, snap.session["config"]
    plan = plan_of(s)
    return SessionOut(
        **{k: s[k] for k in ("id", "status", "ended_early", "error", "created_at", "started_at", "ended_at")},
        **{k: c[k] for k in ("type", "role", "jd", "level", "persona", "language", "camera")},
        interviewer={
            "name": INTERVIEWER_NAME,
            "voice_id": voice.voice_id,
            "model": s["interviewer_model"],
        },
        plan={
            "questions": len(plan.questions),
            "minutes": AVAILABLE_TYPES[c["type"]],
            "source": plan.source,
            "reason": plan.reason,
            "competencies": plan.competencies,
            "items": [
                PlanItem(
                    index=i,
                    phase=q.phase,
                    text=q.repeat_text or q.text,
                    competency_id=q.competency,
                    dimensions=q.targets,
                )
                for i, q in enumerate(plan.questions)
            ],
        },
        turn_count=len(snap.turns),
        voice={"listen": voice.can_listen, "speak": voice.can_speak},
    )  # fmt: skip


def exchange_out(r: ExchangeResult, voice: Voice) -> Exchange:
    return Exchange(session=session_out(r.snapshot, voice), ai=[TurnOut(**t) for t in r.ai], done=r.done)


def create_app(engine: InterviewEngine | None = None, voice: Voice | None = None) -> FastAPI:
    engine = engine or build_engine(settings)
    voice = voice or Voice(settings)

    app = FastAPI(title="InterviewBantu API", version="0.2.0")
    app.state.engine = engine
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(SessionNotFound)
    def not_found(_: Request, __: SessionNotFound) -> JSONResponse:
        return JSONResponse({"detail": "Session not found"}, 404)

    @app.exception_handler(SessionConflict)
    def conflict(_: Request, e: SessionConflict) -> JSONResponse:
        return JSONResponse({"detail": str(e)}, 409)

    @app.exception_handler(StorageUnavailable)
    def storage_down(_: Request, e: StorageUnavailable) -> JSONResponse:
        log.error("database tidak bisa dihubungi: %s", e)
        return JSONResponse({"detail": "Storage is temporarily unavailable"}, 503)

    @app.exception_handler(VoiceUnavailable)
    def voice_down(_: Request, __: VoiceUnavailable) -> JSONResponse:
        return JSONResponse({"detail": "Voice is not available"}, 503)

    v1 = APIRouter(prefix="/api/v1")

    @v1.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @v1.get("/voice")
    def voice_services() -> VoiceOut:
        return VoiceOut(listen=voice.can_listen, speak=voice.can_speak)

    @v1.post("/sessions", status_code=201)
    def create_session(body: SessionCreate, response: Response) -> SessionOut:
        if body.type not in AVAILABLE_TYPES:
            raise HTTPException(422, detail=f"Interview type '{body.type}' is not available yet")
        out = session_out(engine.create(body.model_dump()), voice)
        response.headers["Location"] = f"/api/v1/sessions/{out.id}"
        return out

    @v1.get("/sessions/{sid}")
    def get_session(sid: str) -> SessionOut:
        return session_out(engine.get(sid), voice)

    @v1.delete("/sessions/{sid}", status_code=204)
    def delete_session(sid: str) -> Response:
        engine.delete(sid)
        return Response(status_code=204)

    @v1.post("/sessions/{sid}/start")
    def start(sid: str) -> Exchange:
        return exchange_out(engine.start(sid), voice)

    @v1.post("/sessions/{sid}/answer")
    def answer(sid: str, body: AnswerIn) -> Exchange:
        return exchange_out(engine.answer(sid, **body.model_dump()), voice)

    @v1.post("/sessions/{sid}/end")
    def end(sid: str, body: EndIn | None = None) -> SessionOut:
        return session_out(engine.end(sid), voice)

    @v1.post("/sessions/{sid}/evaluate", status_code=202)
    def evaluate(sid: str) -> SessionOut:
        return session_out(engine.retry_evaluation(sid), voice)

    def voice_session(sid: str) -> Snapshot:
        """Suara vendor hanya untuk sesi yang sedang berjalan, dan jumlah sesinya dibatasi per hari."""
        snap = engine.get(sid)
        s, now = snap.session, now_ms()
        closing = s["ended_at"] is not None and now - s["ended_at"] < CLOSING_MS  # kalimat penutup
        fresh = s["started_at"] is not None and now - s["started_at"] < MAX_VOICE_MS
        if not fresh or not (s["status"] == "live" or closing):
            raise HTTPException(409, detail="Voice needs a live session")
        earlier = engine.store.created_between(s["created_at"] - DAY_MS, s["created_at"])
        if earlier >= settings.ib_daily_voice_sessions:
            log.warning("batas sesi bersuara harian tercapai")
            raise VoiceUnavailable("limit")
        return snap

    @v1.post("/sessions/{sid}/listen")
    def listen(sid: str, response: Response) -> ListenOut:
        c = voice_session(sid).session["config"]
        response.headers["Cache-Control"] = "no-store"
        return ListenOut(**asdict(voice.listen(c["role"], c["jd"])))

    @v1.get("/sessions/{sid}/turns/{seq}/speech")
    def speech(sid: str, seq: int) -> SpeechOut:
        turns = voice_session(sid).turns
        turn = next((t for t in turns if t["seq"] == seq and t["speaker"] == "ai"), None)
        if turn is None:
            raise HTTPException(404, detail="Turn not found")
        return SpeechOut(**asdict(voice.speak(turn["text"])))

    @v1.get("/sessions/{sid}/transcript")
    def transcript(sid: str) -> Transcript:
        snap = engine.get(sid)
        return Transcript(session_id=sid, turns=[TurnOut(**t) for t in snap.turns])

    @v1.get("/sessions/{sid}/report", responses={202: {"model": ReportPending}})
    def report(sid: str, response: Response) -> ReportOut | ReportPending:
        s = engine.get(sid).session
        if s["status"] == "completed":
            return ReportOut(session_id=sid, **s["report"])
        if s["status"] not in ("evaluating", "failed"):
            raise HTTPException(409, detail="Report is not ready, the session has not ended")
        waiting = s["status"] == "evaluating"
        if waiting:
            response.status_code = 202
            response.headers["Retry-After"] = "1"
        return ReportPending(
            session_id=sid, status=s["status"], error=s["error"], retryable=not waiting
        )

    app.include_router(v1)
    return app


app = create_app()
