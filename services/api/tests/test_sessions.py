import threading

import pytest
from fastapi.testclient import TestClient
from interviewbantu_api.interviewer import ScriptWriter
from interviewbantu_api.main import create_app
from interviewbantu_api.store import Store
from interviewbantu_evaluator.rubric import load_rubric

LONG_STAR = (
    "During my final year project I led a team of four. Our designer wanted a social feed but I "
    "decided to show him feedback from 30 students, who mostly asked for faster booking. "
    "In the end we launched two weeks earlier and bookings increased by 40 percent. I learned to agree early."
)


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(store=Store(":memory:"), writer=ScriptWriter()))


def new_session(client: TestClient, **kw) -> dict:
    body = {"type": "behavioral", "role": "Product Manager Intern", "persona": "friendly", **kw}
    r = client.post("/api/v1/sessions", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_create_returns_location_and_plan(client):
    r = client.post("/api/v1/sessions", json={"type": "screening", "role": "  Data Analyst  "})
    assert r.status_code == 201
    s = r.json()
    assert r.headers["location"] == f"/api/v1/sessions/{s['id']}"
    assert s["status"] == "created"
    assert s["role"] == "Data Analyst"  # spasi dipotong
    assert s["interviewer"]["name"] == "Gembul"
    assert s["plan"] == {"questions": 5, "minutes": 15}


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
def test_create_rejects_invalid_input(client, body):
    assert client.post("/api/v1/sessions", json=body).status_code == 422


def test_unknown_session_is_404(client):
    for method, path in [
        ("get", "/api/v1/sessions/nope"),
        ("get", "/api/v1/sessions/nope/transcript"),
        ("get", "/api/v1/sessions/nope/report"),
        ("post", "/api/v1/sessions/nope/start"),
        ("delete", "/api/v1/sessions/nope"),
    ]:
        assert getattr(client, method)(path).status_code == 404, path


def test_full_behavioral_interview(client):
    s = new_session(client)
    start = client.post(f"/api/v1/sessions/{s['id']}/start").json()
    assert start["session"]["status"] == "live"
    assert start["ai"][0]["text"].startswith("Hi, I'm Gembul")

    # Jawaban pendek pada pertanyaan inti memicu satu follow-up, bukan dua.
    # Pembuka dan warmup tidak pernah digali, walau jawabannya pendek.
    for text in ["I'm a student.", "I like building apps with friends."]:
        r = client.post(f"/api/v1/sessions/{s['id']}/answer", json={"text": text}).json()
        assert r["ai"][0]["probe"] is False
    short = client.post(
        f"/api/v1/sessions/{s['id']}/answer", json={"text": "We argued once."}
    ).json()
    assert short["ai"][0]["probe"] is True
    again = client.post(f"/api/v1/sessions/{s['id']}/answer", json={"text": "It was fine."}).json()
    assert again["ai"][0]["probe"] is False

    done = False
    while not done:
        r = client.post(
            f"/api/v1/sessions/{s['id']}/answer",
            json={"text": LONG_STAR, "input_mode": "voice", "duration_ms": 60000},
        ).json()
        done = r["done"]
    assert r["session"]["status"] == "completed"
    assert r["ai"][-1]["phase"] == "closing"

    turns = client.get(f"/api/v1/sessions/{s['id']}/transcript").json()["turns"]
    answers = [t["text"] for t in turns if t["speaker"] == "user"]
    rep = client.get(f"/api/v1/sessions/{s['id']}/report").json()
    assert 0 <= rep["score"] <= 100
    assert rep["rubric_version"] == "1.0-draft"
    # Bobot dimensi teks sama dengan rubrik (sumber kebenaran tunggal).
    weights = load_rubric()["weights"]["behavioral"]
    for d in rep["dimensions"]:
        if d["id"].startswith("A"):
            assert d["weight"] == weights[d["id"]]
    for d in rep["dimensions"]:
        assert 1 <= d["score"] <= 4
        if d["evidence"]:
            assert any(d["evidence"] in a for a in answers)  # bukti harus kutipan asli


def test_answer_before_start_and_after_end_is_409(client):
    s = new_session(client)
    assert client.post(f"/api/v1/sessions/{s['id']}/answer", json={"text": "hi"}).status_code == 409
    client.post(f"/api/v1/sessions/{s['id']}/start")
    assert client.post(f"/api/v1/sessions/{s['id']}/start").status_code == 409
    client.post(f"/api/v1/sessions/{s['id']}/end")
    assert client.post(f"/api/v1/sessions/{s['id']}/answer", json={"text": "hi"}).status_code == 409
    assert client.post(f"/api/v1/sessions/{s['id']}/end").status_code == 409


def test_report_not_ready_until_end(client):
    s = new_session(client)
    assert client.get(f"/api/v1/sessions/{s['id']}/report").status_code == 409
    ended = client.post(f"/api/v1/sessions/{s['id']}/end").json()
    assert ended["ended_early"] is True
    rep = client.get(f"/api/v1/sessions/{s['id']}/report").json()
    assert rep["answers"] == 0 and rep["score"] == 0


def test_concurrent_answers_do_not_skip_questions(client):
    s = new_session(client)
    client.post(f"/api/v1/sessions/{s['id']}/start")
    results = []

    def send():
        results.append(
            client.post(f"/api/v1/sessions/{s['id']}/answer", json={"text": LONG_STAR}).json()
        )

    threads = [threading.Thread(target=send) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    q = sorted(r["ai"][0]["question_index"] for r in results)
    assert q == [1, 2]  # tiap kiriman maju tepat satu pertanyaan
    turns = client.get(f"/api/v1/sessions/{s['id']}/transcript").json()["turns"]
    assert [t["seq"] for t in turns] == list(range(len(turns)))


def test_delete_removes_session_and_transcript(client):
    s = new_session(client)
    client.post(f"/api/v1/sessions/{s['id']}/start")
    assert client.delete(f"/api/v1/sessions/{s['id']}").status_code == 204
    assert client.get(f"/api/v1/sessions/{s['id']}").status_code == 404
    assert client.get(f"/api/v1/sessions/{s['id']}/transcript").status_code == 404


def test_list_is_newest_first_and_limited(client):
    ids = [new_session(client, role=f"Role {i}")["id"] for i in range(3)]
    listed = client.get("/api/v1/sessions", params={"limit": 2}).json()
    assert [x["id"] for x in listed] == ids[::-1][:2]
    assert client.get("/api/v1/sessions", params={"limit": 0}).status_code == 422
