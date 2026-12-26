"""Kontrak HTTP dan alur sesi dengan interviewer naskah."""

import pytest
from conftest import LONG_STAR
from interviewbantu_evaluator.rubric import dimension_weights


def test_create_returns_location_and_plan(api):
    r = api.post("", {"type": "screening", "role": "  Data Analyst  "})
    assert r.status_code == 201
    s = r.json()
    assert r.headers["location"] == f"/api/v1/sessions/{s['id']}"
    assert s["status"] == "created"
    assert s["role"] == "Data Analyst"  # spasi dipotong
    assert s["interviewer"]["name"] == "Gembul"
    p = s["plan"]
    assert (p["questions"], p["minutes"]) == (5, 15)
    assert (p["source"], p["reason"]) == ("standard", "no_job_description")
    assert [i["phase"] for i in p["items"]] == ["intro", "warmup", "core", "core", "candidate"]


@pytest.mark.parametrize(
    "body",
    [
        {"type": "behavioral"},
        {"type": "behavioral", "role": " "},
        {"type": "behavioral", "role": "x" * 101},
        {"type": "unknown", "role": "Analyst"},
        {"type": "technical", "role": "Analyst"},
        {"type": "behavioral", "role": "Analyst", "persona": "tough"},
        {"type": "behavioral", "role": "Analyst", "language": "id"},
        {"type": "behavioral", "role": "Analyst", "audio": "base64..."},
    ],
)
def test_create_rejects_invalid_input(api, body):
    assert api.post("", body).status_code == 422


def test_unknown_session_is_404(api):
    assert api.get("/nope").status_code == 404
    assert api.get("/nope/transcript").status_code == 404
    assert api.get("/nope/report").status_code == 404
    assert api.post("/nope/start").status_code == 404
    assert api.post("/nope/end").status_code == 404
    assert api.post("/nope/evaluate").status_code == 404
    assert api.answer("nope").status_code == 404
    assert api.http.delete("/api/v1/sessions/nope").status_code == 404


def test_sessions_of_other_people_cannot_be_listed(api):
    api.new()
    r = api.get("")
    assert r.status_code == 405 and "id" not in r.json()


def test_full_behavioral_interview(api):
    s = api.new(start=False)
    start = api.post(f"/{s}/start").json()
    assert start["session"]["status"] == "live"
    assert start["ai"][0]["text"].startswith("Hi, I'm Gembul")

    # Jawaban inti yang kurang digali paling banyak dua kali, tentang bagian yang berbeda.
    # Pembuka dan warmup tidak pernah digali, walau jawabannya pendek.
    for text in ["I'm a student.", "I like building apps with friends."]:
        assert api.answer(s, text).json()["ai"][0]["probe"] is False
    assert api.answer(s, "We argued once.").json()["ai"][0]["probe"] is True
    second = api.answer(s, "It was fine.").json()["ai"][0]
    assert second["probe"] is True and "yourself" in second["text"]
    assert api.answer(s, "Not much.").json()["ai"][0]["probe"] is False

    done = False
    while not done:
        r = api.answer(s, input_mode="voice", duration_ms=60000).json()
        done = r["done"]
    assert r["session"]["status"] in ("evaluating", "completed")
    assert r["ai"][-1]["phase"] == "closing"

    rep = api.report(s).json()
    assert rep["status"] == "completed"
    assert 0 <= rep["score"] <= 100
    assert rep["rubric_version"] == "1.0-draft"
    assert rep["evaluator"] == "rules-v2" and rep["evaluator_fallback"] is False
    # Semua bobot sama dengan rubrik, termasuk kelompok delivery (sumber kebenaran tunggal).
    shown = {d["id"]: d["weight"] for d in rep["dimensions"]}
    assert shown == pytest.approx(dimension_weights("behavioral"), abs=0.005)
    answers = [t["text"] for t in api.turns(s) if t["speaker"] == "user"]
    for d in rep["dimensions"]:
        if d["score"] is None:
            assert d["na_reason"] and not d["evidence"]
        else:
            assert 1 <= d["score"] <= 4
            assert d["evidence"] or d["measurement"]
        for e in d["evidence"]:
            assert any(e["text"] in a for a in answers)  # bukti harus kutipan asli

    # Jawaban utama dan follow-up dinilai sebagai satu jawaban.
    conflict = next(a for a in rep["answer_details"] if a["question_id"] == "conflict")
    assert conflict["text"] == "We argued once.\n\nIt was fine.\n\nNot much."
    assert [p["follow_up"] is None for p in conflict["parts"]] == [True, False, False]


def test_answer_before_start_and_after_end_is_409(api):
    s = api.new(start=False)
    assert api.answer(s, "hi").status_code == 409
    api.post(f"/{s}/start")
    assert api.post(f"/{s}/start").status_code == 409
    api.post(f"/{s}/end")
    assert api.answer(s, "hi").status_code == 409
    assert api.post(f"/{s}/end").status_code == 409


def test_report_not_ready_until_end(api):
    s = api.new(start=False)
    assert api.get(f"/{s}/report").status_code == 409
    ended = api.post(f"/{s}/end").json()
    assert ended["ended_early"] is True
    rep = api.report(s).json()
    # Tanpa jawaban tidak ada yang bisa dinilai: kosong, bukan nilai 0.
    assert (rep["answers"], rep["score"], rep["signal"]) == (0, None, None)


def test_delete_removes_session_and_transcript(api):
    s = api.new()
    assert api.http.delete(f"/api/v1/sessions/{s}").status_code == 204
    assert api.get(f"/{s}").status_code == 404
    assert api.get(f"/{s}/transcript").status_code == 404


def test_star_ranges_do_not_overlap(api):
    s = api.new()
    api.answer(s, LONG_STAR)
    api.post(f"/{s}/end")
    a = api.report(s).json()["answer_details"][0]
    assert [x["label"] for x in a["star"]] == ["situation", "action", "result"]
    ends = 0
    for x in a["star"]:
        assert ends <= x["start"] < x["end"] <= len(a["text"])
        ends = x["end"]
