"""Regresi untuk cacat yang ditemukan audit: konkurensi, atomisitas, idempotensi, dan evaluasi."""

import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import LONG_STAR
from interviewbantu_api.engine import TurnLocks
from interviewbantu_api.main import rules_only
from interviewbantu_api.store import SCHEMA, StaleSession, Store
from interviewbantu_api.writer import Line, ScriptWriter
from interviewbantu_evaluator.contract import EvaluatorError
from interviewbantu_evaluator.heuristic import HeuristicEvaluator
from interviewbantu_evaluator.runner import evaluate_interview


class BlockingWriter(ScriptWriter):
    """Menahan balasan sampai dilepas, seperti Gemini yang lambat."""

    def __init__(self):
        self.entered, self.release = threading.Event(), threading.Event()
        self.block = False

    def write(self, c, step, question, answer):
        if self.block:
            self.entered.set()
            assert self.release.wait(5)
        return super().write(c, step, question, answer)


class BrokenWriter(ScriptWriter):
    broken = False

    def write(self, c, step, question, answer):
        if self.broken:
            raise RuntimeError("boom")
        return super().write(c, step, question, answer)


# -- 1. baca dan tulis bersamaan --------------------------------------------


def test_concurrent_mixed_load_never_fails(api):
    sids = [api.new() for _ in range(6)]
    codes: list[int] = []

    def user(i: int) -> None:
        sid = sids[i % len(sids)]
        for _ in range(12):
            codes.append(api.get(f"/{sid}").status_code)
            codes.append(api.get(f"/{sid}/transcript").status_code)
            codes.append(api.answer(sid, "Short.").status_code)
            codes.append(api.get(f"/{sid}/report").status_code)

    with ThreadPoolExecutor(24) as pool:
        for f in [pool.submit(user, i) for i in range(24)]:
            f.result()
    assert len(codes) == 24 * 12 * 4
    assert set(codes) <= {200, 202, 409}  # tidak ada 5xx dan tidak ada 404 palsu
    for sid in sids:
        assert [t["seq"] for t in api.turns(sid)] == list(range(len(api.turns(sid))))
        assert api.report(sid).status_code == 200


def test_double_click_moves_one_question_at_a_time(api):
    sid = api.new()
    with ThreadPoolExecutor(2) as pool:
        rs = [f.result().json() for f in [pool.submit(api.answer, sid) for _ in range(2)]]
    assert sorted(r["ai"][0]["question_index"] for r in rs) == [1, 2]
    assert [t["seq"] for t in api.turns(sid)] == [0, 1, 2, 3, 4]


# -- 2. satu transaksi dan idempotensi --------------------------------------


def test_writer_failure_leaves_nothing_behind(make_api):
    w = BrokenWriter()
    api = make_api(writer=w)
    sid = api.new()
    w.broken = True
    assert api.answer(sid, LONG_STAR, turn_id="turn-0001").status_code == 500
    assert len(api.turns(sid)) == 1
    w.broken = False
    assert api.answer(sid, LONG_STAR, turn_id="turn-0001").status_code == 200
    assert [t["speaker"] for t in api.turns(sid)] == ["ai", "user", "ai"]


def test_failed_insert_rolls_back_session_update():
    store = Store(":memory:")
    store.create("s", {}, {}, "x")
    with pytest.raises(sqlite3.Error):
        store.commit("s", 0, [{"speaker": "user", "text": None, "phase": "core"}], status="live")
    snap = store.snapshot("s")
    assert (snap.session["status"], snap.session["version"], snap.turns) == ("created", 0, [])
    store.commit("s", 0, [], status="live")
    with pytest.raises(StaleSession):
        store.commit("s", 0, [], status="completed")


def test_same_turn_id_returns_the_original_result(api):
    sid = api.new()
    first = api.answer(sid, LONG_STAR, turn_id="turn-0001").json()
    api.answer(sid, LONG_STAR, turn_id="turn-0002")
    again = api.answer(sid, LONG_STAR, turn_id="turn-0001").json()
    assert (again["ai"], again["done"]) == (first["ai"], first["done"])
    assert len(api.turns(sid)) == 5
    # Id yang sama dengan isi berbeda adalah bug klien, jangan dibuang diam-diam.
    assert api.answer(sid, "Something else", turn_id="turn-0001").status_code == 409


def test_replay_of_the_last_answer_works_after_the_session_ended(api):
    sid = api.new()
    api.to_candidate_phase(sid)
    first = api.answer(sid, "No, thanks.", turn_id="turn-last").json()
    api.report(sid)
    again = api.answer(sid, "No, thanks.", turn_id="turn-last")
    assert again.status_code == 200
    assert again.json()["ai"] == first["ai"] and again.json()["done"] is True
    assert again.json()["session"]["status"] == "completed"


def test_simultaneous_retries_answer_once(api):
    sid = api.new()
    with ThreadPoolExecutor(5) as pool:
        jobs = [pool.submit(api.answer, sid, LONG_STAR, turn_id="turn-0001") for _ in range(5)]
        ai = [j.result().json()["ai"] for j in jobs]
    assert all(a == ai[0] for a in ai)
    assert len(api.turns(sid)) == 3


# -- 3. Gemini lambat tidak menahan yang lain -------------------------------


def test_end_does_not_wait_and_keeps_the_pending_answer(make_api):
    w = BlockingWriter()
    api = make_api(writer=w)
    sid = api.new()
    w.block = True
    with ThreadPoolExecutor(1) as pool:
        slow = pool.submit(api.answer, sid, LONG_STAR)
        assert w.entered.wait(5)
        started = time.monotonic()
        assert api.post(f"/{sid}/end").status_code == 200
        assert api.get(f"/{sid}").status_code == 200
        assert time.monotonic() - started < 1
        w.release.set()
        assert slow.result().status_code == 409
    assert [t["speaker"] for t in api.turns(sid)] == ["ai", "user"]
    assert api.report(sid).json()["answers"] == 1  # kalimat terakhir kandidat ikut dinilai


def test_delete_while_replying(make_api):
    w = BlockingWriter()
    api = make_api(writer=w)
    sid = api.new()
    w.block = True
    with ThreadPoolExecutor(1) as pool:
        slow = pool.submit(api.answer, sid, LONG_STAR)
        assert w.entered.wait(5)
        assert api.http.delete(f"/api/v1/sessions/{sid}").status_code == 204
        w.release.set()
        assert slow.result().status_code == 404
    assert api.get(f"/{sid}").status_code == 404


# -- 4. siapa yang menulis kalimat ------------------------------------------


def test_each_turn_records_its_writer(make_api):
    class Half(ScriptWriter):
        name = "gemini:x"

        def write(self, c, step, question, answer):
            line = super().write(c, step, question, answer)
            return Line(line.text, "gemini:x") if step.kind == "probe" else line

    api = make_api(writer=Half())
    sid = api.new()
    for text in ("Hi.", "Apps.", "We argued."):
        api.answer(sid, text)
    ai = [t for t in api.turns(sid) if t["speaker"] == "ai"]
    assert [t["writer"] for t in ai] == ["script-v1", "script-v1", "script-v1", "gemini:x"]
    assert api.turns(sid)[1]["writer"] is None


# -- 7. minta diulang ---------------------------------------------------------


def test_repeat_request_does_not_consume_the_answer(api):
    sid = api.new()
    api.answer(sid, "Hi.")
    question = api.answer(sid, "Apps.").json()["ai"][0]
    r = api.answer(sid, "Sorry, could you repeat the question?").json()["ai"][0]
    assert r["kind"] == "repeat" and r["question_index"] == question["question_index"]
    assert r["text"] == "Of course. " + question["text"].split(". ", 1)[1].split(", thank you. ")[-1]
    # Jatah follow-up belum terpakai, dan setelah digali yang diulang adalah follow-up-nya.
    probe = api.answer(sid, "We argued.").json()["ai"][0]
    assert probe["probe"] is True
    again = api.answer(sid, "Can you say that again?").json()["ai"][0]
    assert again["text"].startswith("Of course.") and "How did it turn out?" in again["text"]
    api.post(f"/{sid}/end")
    texts = [a["text"] for a in api.report(sid).json()["answer_details"]]
    assert texts == ["Hi.", "Apps.", "We argued."]


@pytest.mark.parametrize(
    ("text", "asked"),
    [("No, but what is the salary range?", True), ("Now, what are the hours?", True), ("No.", False)],
)
def test_candidate_question_is_not_mistaken_for_no(api, text, asked):
    sid = api.new()
    api.to_candidate_phase(sid)
    kinds = [t["kind"] for t in api.answer(sid, text).json()["ai"]]
    assert kinds == (["answer_candidate", "close"] if asked else ["close"])


# -- 8. kunci per sesi ------------------------------------------------------


def test_unknown_ids_leave_no_locks(api):
    for i in range(50):
        api.answer(f"ghost-{i}", "hi")
        api.post(f"/ghost-{i}/start")
    sid = api.new()
    api.answer(sid)
    assert len(api.engine.turn_locks) == 0


def test_lock_survives_while_someone_waits():
    locks, order = TurnLocks(), []

    def work(i):
        with locks.hold("a"):
            order.append(i)
            time.sleep(0.01)
            order.append(i)

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(work, range(8)))
    assert all(order[i] == order[i + 1] for i in range(0, 16, 2))
    assert len(locks) == 0


# -- evaluasi async ---------------------------------------------------------


def test_report_is_202_while_evaluating(make_api):
    go = threading.Event()

    def slow(kind, requests):
        assert go.wait(5)
        return rules_only(kind, requests)

    api = make_api(evaluate=slow)
    sid = api.new()
    api.answer(sid)
    assert api.post(f"/{sid}/end").json()["status"] == "evaluating"
    r = api.get(f"/{sid}/report")
    assert r.status_code == 202 and r.headers["retry-after"] == "1"
    assert r.json() == {
        "session_id": sid, "status": "evaluating", "error": None, "retryable": False,
    }  # fmt: skip
    assert api.post(f"/{sid}/evaluate").status_code == 409
    go.set()
    assert api.report(sid).json()["status"] == "completed"


@pytest.mark.parametrize(
    ("error", "shown"),
    [(EvaluatorError("http_429"), "http_429"), (RuntimeError("candidate text"), "internal_error")],
)
def test_failed_evaluation_is_visible_and_retryable(make_api, error, shown):
    failing = [True]

    def evaluate(kind, requests):
        if failing:
            raise error
        return rules_only(kind, requests)

    api = make_api(evaluate=evaluate)
    sid = api.new()
    api.answer(sid)
    api.post(f"/{sid}/end")
    r = api.report(sid)
    assert r.status_code == 200
    assert r.json() == {
        "session_id": sid, "status": "failed", "error": shown, "retryable": True,
    }  # fmt: skip
    assert api.get(f"/{sid}").json()["error"] == shown
    failing.clear()
    assert api.post(f"/{sid}/evaluate").status_code == 202
    assert api.report(sid).json()["status"] == "completed"
    assert api.post(f"/{sid}/evaluate").status_code == 409  # sudah beres


def test_fallback_report_is_labelled_and_can_be_retried(make_api):
    class Down:
        name = "gemini:x"
        down = True

        def evaluate(self, request, timeout_s):
            if self.down:
                raise EvaluatorError("http_503")
            return HeuristicEvaluator().evaluate(request)

    backend = Down()
    api = make_api(
        evaluate=lambda k, r: evaluate_interview(k, r, backend, HeuristicEvaluator())
    )
    sid = api.new()
    api.answer(sid)
    api.post(f"/{sid}/end")
    rep = api.report(sid).json()
    assert (rep["evaluator"], rep["evaluator_fallback"], rep["fallback_reason"]) == (
        "rules-v2", True, "http_503",
    )  # fmt: skip
    backend.down = False
    assert api.post(f"/{sid}/evaluate").status_code == 202
    assert api.report(sid).json()["evaluator"] == "gemini:x"


def test_restart_during_evaluation_does_not_leave_it_stuck(tmp_path, make_api):
    path = str(tmp_path / "a.sqlite3")
    store = Store(path)
    store.create("s", {}, {}, "x")
    store.commit("s", 0, [], status="evaluating")
    store.close()
    snap = Store(path).snapshot("s")
    assert (snap.session["status"], snap.session["error"]) == ("failed", "interrupted")


def test_database_from_the_previous_version_still_opens(tmp_path, make_api):
    path = str(tmp_path / "old.sqlite3")
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    cfg = (
        '{"type":"behavioral","role":"Analyst","jd":"","level":"junior","persona":"friendly",'
        '"language":"en","camera":false}'
    )
    db.execute(
        "INSERT INTO sessions (id, config, status, flow, interviewer_model, created_at, report)"
        " VALUES ('old', ?, 'completed', '{\"q\": 1, \"probed\": false}', 'script-v1', 1, '{}')",
        (cfg,),
    )
    db.execute(
        "INSERT INTO turns (session_id, seq, speaker, text, phase, question_index, at)"
        " VALUES ('old', 0, 'ai', 'Hi', 'intro', 0, 1), ('old', 1, 'user', ?, 'intro', 0, 2)",
        (LONG_STAR,),
    )
    db.commit()
    db.close()
    api = make_api(store=Store(path))
    assert api.report("old").json()["error"] == "outdated_report"
    assert api.post("/old/evaluate").status_code == 202
    assert api.report("old").json()["answers"] == 1
