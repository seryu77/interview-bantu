"""Membuat data halaman contoh laporan (/laporan/contoh) dari kandidat TIRUAN, dinilai evaluator Gemini.

    IB_INTERVIEWER=gemini IB_DB_PATH=:memory: IB_PLANNER_TIMEOUT_S=45 uv run --package interviewbantu-api \
        python services/api/scripts/make_sample.py

Memakai kuota Gemini (sekitar 14 panggilan). Kunci dibaca dari .env lewat Settings.
File hanya ditulis bila laporannya benar-benar dari Gemini, bukan dari aturan cadangan.
"""

import json
import time

from interviewbantu_api.config import REPO_ROOT, settings
from interviewbantu_api.main import build_engine, session_out
from interviewbantu_api.schemas import ReportOut, TurnOut

OUT = REPO_ROOT / "apps/web/src/data/sample.json"
JD = (
    "Product Manager Intern. You will turn user feedback into features for our mobile app. You work with "
    "design and engineering and resolve disagreements early. You use data to show the impact of your work, "
    "and you present your findings to the product team every two weeks."
)
INTRO = (
    "Sure. I'm a final-year information systems student. Last semester I led a team of four to build a "
    "booking app for our campus sports hall, and um, I enjoy the part where I talk to users and turn "
    "their problems into features."
)
WARMUP = (
    "The booking app was my favorite, because I ran the user interviews myself. I spoke with 30 students, "
    "and it changed what we built, so I want to do that with a real product team."
)
# Kata di pertanyaan -> cerita yang cocok, supaya kandidat contoh menjawab apa yang ditanya.
CORE = {
    ("disagree", "conflict"): "During the booking app project, our designer wanted to add a social feed, but "
    "I thought we had no time. I was responsible for the release plan. I asked for a short meeting and "
    "showed him the feedback from 30 students, who mostly asked for faster booking. We agreed to drop the "
    "feed, and um, we launched two weeks earlier.",
    ("present", "explain", "communicat"): "I had to present our usage numbers to the sports hall managers, "
    "who don't read charts. My job was to get a yes for longer opening hours. I replaced the dashboard with "
    "three slides and one story about a student who gave up booking. They approved two extra hours, and "
    "evening bookings went up by 25 percent.",
    ("feedback", "user", "initiative", "customer"): "We had some problems with the payment page. The team "
    "worked hard on it and we fixed most of them before the launch, so it went pretty well overall.",
    ("data", "metric", "number", "deadline", "time", "goal"): "Our first release had a lot of late tasks, "
    "around nine every sprint. My task was to get the team back on schedule. I counted the late tasks by "
    "cause, then set up a shared tracker and a ten minute check-in every morning. In the end we cut late "
    "tasks from nine to two in a month. I learned that I should agree on a process at the start.",
}
PROBE = "I think I helped with the testing, and um, the page was better after that."


def pick(question: str, unused: dict[tuple[str, ...], str]) -> str:
    q = question.lower()
    key = next((k for k in unused if any(word in q for word in k)), next(iter(unused)))
    return unused.pop(key)


def main() -> None:
    assert settings.use_gemini_evaluator, "Jalankan dengan IB_INTERVIEWER=gemini"
    engine = build_engine(settings)
    config = {"type": "behavioral", "role": "Product Manager Intern", "jd": JD, "level": "junior",
              "persona": "friendly", "language": "en", "camera": False}  # fmt: skip
    for _ in range(4):
        snap = engine.create(config)
        if snap.session["plan"]["source"] == "job_description":
            break
        print("rencana dari lowongan belum berhasil, coba lagi", flush=True)
        time.sleep(5)
    else:
        raise SystemExit("Gemini sedang tidak tersedia, file contoh tidak diubah")
    sid = snap.session["id"]
    unused = dict(CORE)
    result = engine.start(sid)
    while not result.done:
        last = result.ai[-1]
        text = {
            "intro": INTRO,
            "warmup": WARMUP,
            "candidate": "Yes, what does success look like for an intern in the first three months?",
        }.get(last["phase"]) or (PROBE if last["probe"] else pick(last["text"], unused))
        # Kecepatan bicara wajar, sekitar 135 kata per menit.
        ms = int(len(text.split()) / 135 * 60_000)
        result = engine.answer(sid, text, "voice", ms)
    for _ in range(4):
        while (snap := engine.get(sid)).session["status"] == "evaluating":
            time.sleep(1)
        s = snap.session
        if s["status"] == "completed" and not s["report"]["evaluator_fallback"]:
            break
        print("coba nilai ulang:", s["error"] or s["report"]["fallback_reason"], flush=True)
        time.sleep(5)
        engine.retry_evaluation(sid)
    else:
        raise SystemExit("Gemini sedang tidak tersedia, file contoh tidak diubah")
    data = {
        "session": session_out(snap).model_dump(),
        "turns": [TurnOut(**t).model_dump() for t in snap.turns],
        "report": ReportOut(session_id="contoh", **s["report"]).model_dump(),
    }
    data["session"]["id"] = "contoh"
    data["session"]["plan"]["items"] = []
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    r = data["report"]
    print("skor", r["score"], r["evaluator"], "plan", data["session"]["plan"]["source"])


main()
