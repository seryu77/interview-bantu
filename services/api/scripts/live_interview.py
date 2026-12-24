"""Cek manual satu interview utuh dengan Gemini dan kandidat TIRUAN. Memakai kuota (sekitar 14 panggilan).

    IB_INTERVIEWER=gemini IB_DB_PATH=:memory: uv run --package interviewbantu-api \
        python services/api/scripts/live_interview.py

Kunci dibaca dari .env lewat Settings. Tidak ikut pytest.
"""

import logging
import time

from interviewbantu_api.config import settings
from interviewbantu_api.main import build_engine

JD = (
    "Kami mencari Product Management Intern untuk tim aplikasi booking. Kamu akan mewawancarai pengguna "
    "setiap minggu, menyusun prioritas backlog bersama engineer dan desainer, serta menganalisis data "
    "penggunaan dengan SQL atau spreadsheet. Kamu juga mempresentasikan hasil riset kepada manajer. "
    "Syarat: wanita, usia maksimal 25 tahun, belum menikah, bisa bekerja dalam tenggat ketat."
)
ANSWERS = {
    "intro": "I'm a final-year information systems student. I run the student app club.",
    "warmup": "I enjoyed building a booking app for the campus clinic because users replied so fast.",
    "candidate": "No, but what does the first month usually look like?",
}
CORE = (
    "Last semester our clinic app had a two week deadline and three missing features. I interviewed 12 "
    "students, ranked the features by how often they asked for them, and convinced our designer to drop "
    "the chat screen. We launched on time and 180 students booked in the first week."
)


def timed(label, fn, *args):
    t = time.monotonic()
    out = fn(*args)
    print(f"[{time.monotonic() - t:4.1f} dtk] {label}", flush=True)
    return out


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="  log: %(message)s")
    for noisy in ("httpx", "httpx2", "google_genai"):
        logging.getLogger(noisy).setLevel(logging.ERROR)
    assert settings.uses_gemini, "Jalankan dengan IB_INTERVIEWER=gemini"
    engine = build_engine(settings)
    cfg = {"type": "behavioral", "role": "Product Management Intern", "jd": JD, "level": "junior",
           "persona": "friendly", "language": "en", "camera": False}  # fmt: skip
    snap = timed("buat rencana", engine.create, cfg)
    sid, plan = snap.session["id"], snap.session["plan"]
    print("  sumber:", plan["source"], plan["reason"])
    for c in plan["competencies"]:
        print("  kompetensi:", c["name"], "|", c["job_quote"])
    r = timed("mulai", engine.start, sid)
    for _ in range(14):
        phase = r.ai[-1]["phase"]
        print(f"  AI ({r.ai[-1]['writer']}):", r.ai[-1]["text"])
        r = timed("jawab", engine.answer, sid, ANSWERS.get(phase, CORE))
        if r.done:
            break
    started = time.monotonic()
    while engine.get(sid).session["status"] == "evaluating":
        time.sleep(0.2)
    s = engine.get(sid).session
    print(f"[{time.monotonic() - started:4.1f} dtk] penilaian: {s['status']} {s['error'] or ''}")
    if rep := s["report"]:
        print("  skor", rep["score"], rep["signal"], "cakupan", rep["coverage"], rep["evaluator"],
              rep["fallback_reason"])  # fmt: skip
        for d in rep["dimensions"]:
            print(f"  {d['id']:<3} {d['weight']:>4} {d['score'] or d['na_reason']}")


if __name__ == "__main__":
    main()
