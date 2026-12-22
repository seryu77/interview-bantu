"""API InterviewBantu (FastAPI), versi hackathon (K-36): tanpa auth, interview lewat REST berbasis teks.

Alur satu sesi:
    POST /sessions            buat sesi (status created)
    POST /sessions/{id}/start sapaan pembuka Gembul (status live)
    POST /sessions/{id}/answer jawaban user, balasan AI (berulang sampai done = true)
    POST /sessions/{id}/end   akhiri lebih awal (opsional)
    GET  /sessions/{id}/report laporan skor (status completed)

Loop suara (WebSocket: Deepgram, lalu endpoint ini, lalu ElevenLabs) dibangun di atas alur yang sama.
"""

from __future__ import annotations

import threading
import uuid
from collections import defaultdict
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from interviewbantu_evaluator.heuristic import Answer, evaluate

from . import interviewer as iv
from .config import settings
from .schemas import (
    AVAILABLE_TYPES,
    AnswerIn,
    DimensionOut,
    EndIn,
    Exchange,
    ReportOut,
    SessionCreate,
    SessionOut,
    Transcript,
    TurnOut,
)
from .store import Store, now_ms


def _open_store(path: str) -> Store:
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    return Store(path)


def create_app(store: Store | None = None, writer: iv.Writer | None = None) -> FastAPI:
    store = store or _open_store(settings.ib_db_path)
    writer = writer or iv.make_writer(settings.ib_interviewer)
    # Satu kunci per sesi: dua kiriman jawaban yang bersamaan tidak boleh memajukan alur dua kali.
    locks: defaultdict[str, threading.Lock] = defaultdict(threading.Lock)

    app = FastAPI(title="InterviewBantu API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    v1 = APIRouter(prefix="/api/v1")

    # -- helper ---------------------------------------------------------------

    def load(sid: str) -> dict:
        s = store.get(sid)
        if s is None:
            raise HTTPException(404, detail="Session not found")
        return s

    def config_of(s: dict) -> iv.Config:
        c = s["config"]
        return iv.Config(
            type=c["type"], role=c["role"], persona=c["persona"], jd=c["jd"], level=c["level"]
        )

    def out(s: dict) -> SessionOut:
        c = s["config"]
        return SessionOut(
            id=s["id"],
            status=s["status"],
            type=c["type"],
            role=c["role"],
            jd=c["jd"],
            level=c["level"],
            persona=c["persona"],
            language=c["language"],
            camera=c["camera"],
            interviewer={
                "name": iv.INTERVIEWER_NAME,
                "voice_id": iv.VOICES[c["type"]],
                "model": s["interviewer_model"],
            },
            plan={
                "questions": len(iv.build_plan(config_of(s))),
                "minutes": AVAILABLE_TYPES[c["type"]],
            },
            turn_count=len(store.turns(s["id"])),
            ended_early=s["ended_early"],
            created_at=s["created_at"],
            started_at=s["started_at"],
            ended_at=s["ended_at"],
        )

    def say(s: dict, step: iv.Step) -> dict:
        history = store.turns(s["id"])
        text = writer.write(config_of(s), step, history)
        return store.add_turn(
            s["id"],
            {
                "speaker": "ai",
                "text": text,
                "phase": step.phase,
                "question_index": step.question_index,
                "probe": step.probe,
            },
        )

    def finish(sid: str, early: bool) -> None:
        s = load(sid)
        answers = [
            Answer(
                text=t["text"], input_mode=t["input_mode"] or "text", duration_ms=t["duration_ms"]
            )
            for t in store.turns(sid)
            if t["speaker"] == "user"
        ]
        r = evaluate(s["config"]["type"], s["config"]["role"], answers)
        report = {
            "score": r.score,
            "readiness": r.readiness,
            "signal": r.signal,
            "dimensions": [
                {"id": d.id, "score": d.score, "weight": d.weight, "evidence": d.evidence}
                for d in r.dims
            ],
            "answers": r.answers,
            "total_words": r.total_words,
            "fillers": r.fillers,
            "avg_words": r.avg_words,
            "wpm": r.wpm,
            "strengths": r.strengths,
            "improve": r.improve,
            "rubric_version": r.rubric_version,
            "evaluator": r.evaluator,
        }
        store.update(
            sid, status="completed", ended_at=now_ms(), ended_early=int(early), report=report
        )

    # -- endpoint -------------------------------------------------------------

    @v1.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @v1.post("/sessions", status_code=201, response_model=SessionOut)
    def create_session(body: SessionCreate, response: Response) -> SessionOut:
        if body.type not in AVAILABLE_TYPES:
            raise HTTPException(422, detail=f"Interview type '{body.type}' is not available yet")
        sid = str(uuid.uuid4())
        store.create(sid, body.model_dump(), writer.name)
        response.headers["Location"] = f"/api/v1/sessions/{sid}"
        return out(load(sid))

    @v1.get("/sessions", response_model=list[SessionOut])
    def list_sessions(limit: int = Query(20, ge=1, le=100)) -> list[SessionOut]:
        return [out(s) for s in store.list(limit)]

    @v1.get("/sessions/{sid}", response_model=SessionOut)
    def get_session(sid: str) -> SessionOut:
        return out(load(sid))

    @v1.delete("/sessions/{sid}", status_code=204)
    def delete_session(sid: str) -> Response:
        with locks[sid]:
            if not store.delete(sid):
                raise HTTPException(404, detail="Session not found")
        locks.pop(sid, None)
        return Response(status_code=204)

    @v1.post("/sessions/{sid}/start", response_model=Exchange)
    def start(sid: str) -> Exchange:
        with locks[sid]:
            s = load(sid)
            if s["status"] != "created":
                raise HTTPException(409, detail=f"Session is already {s['status']}")
            plan = iv.build_plan(config_of(s))
            turn = say(s, iv.opening_step(plan))
            store.update(sid, status="live", started_at=now_ms())
            return Exchange(session=out(load(sid)), ai=[TurnOut(**turn)], done=False)

    @v1.post("/sessions/{sid}/answer", response_model=Exchange)
    def answer(sid: str, body: AnswerIn) -> Exchange:
        with locks[sid]:
            s = load(sid)
            if s["status"] != "live":
                raise HTTPException(409, detail=f"Session is {s['status']}, not live")
            c = config_of(s)
            plan = iv.build_plan(c)
            st = iv.FlowState(**s["flow"])
            store.add_turn(
                sid,
                {
                    "speaker": "user",
                    "text": body.text,
                    "phase": plan[st.q].phase,
                    "question_index": st.q,
                    "input_mode": body.input_mode,
                    "duration_ms": body.duration_ms,
                },
            )
            steps = iv.next_steps(c, plan, st, body.text)
            ai = [say(s, step) for step in steps]
            store.update(sid, flow={"q": st.q, "probed": st.probed})
            done = steps[-1].kind == "close"
            if done:
                finish(sid, early=False)
            return Exchange(session=out(load(sid)), ai=[TurnOut(**t) for t in ai], done=done)

    @v1.post("/sessions/{sid}/end", response_model=SessionOut)
    def end(sid: str, body: EndIn | None = None) -> SessionOut:
        with locks[sid]:
            s = load(sid)
            if s["status"] == "completed":
                raise HTTPException(409, detail="Session is already completed")
            finish(sid, early=True)
            return out(load(sid))

    @v1.get("/sessions/{sid}/transcript", response_model=Transcript)
    def transcript(sid: str) -> Transcript:
        load(sid)
        return Transcript(session_id=sid, turns=[TurnOut(**t) for t in store.turns(sid)])

    @v1.get("/sessions/{sid}/report", response_model=ReportOut)
    def report(sid: str) -> ReportOut:
        s = load(sid)
        if s["status"] != "completed" or not s["report"]:
            raise HTTPException(409, detail="Report is not ready, the session has not ended")
        r = s["report"]
        return ReportOut(
            session_id=sid, **{**r, "dimensions": [DimensionOut(**d) for d in r["dimensions"]]}
        )

    app.include_router(v1)
    return app


app = create_app()
