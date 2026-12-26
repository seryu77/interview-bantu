"""Postgres dengan beberapa server sekaligus. Dilewati bila IB_TEST_DATABASE_URL kosong."""

import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import psycopg
import pytest
from conftest import LONG_STAR, TEST_DATABASE_URL, Api
from interviewbantu_api.config import Settings
from interviewbantu_api.engine import EVALUATION_LOST_MS
from interviewbantu_api.postgres_store import PostgresStore, connection_info
from interviewbantu_api.store import StaleSession, now_ms
from interviewbantu_api.writer import ScriptWriter

needs_postgres = pytest.mark.skipif(not TEST_DATABASE_URL, reason="IB_TEST_DATABASE_URL kosong")


@pytest.fixture
def servers():
    """Dua server terpisah: engine, kunci, dan koneksi sendiri. Yang sama hanya databasenya."""
    stores = [PostgresStore(TEST_DATABASE_URL) for _ in range(2)]
    yield [Api(store=s) for s in stores]
    for s in stores:
        s.close()


class MeetingWriter(ScriptWriter):
    """Menahan kedua server sampai keduanya sudah membaca sesi yang sama."""

    def __init__(self, barrier):
        self.barrier = barrier

    def write(self, c, step, question, answer):
        if question:
            self.barrier.wait(5)
        return super().write(c, step, question, answer)


@needs_postgres
def test_interview_can_hop_between_servers(servers):
    a, b = servers
    sid = a.new(start=False)
    assert b.post(f"/{sid}/start").status_code == 200
    for i in range(12):
        if servers[i % 2].answer(sid).json()["done"]:
            break
    b.post(f"/{sid}/end")
    assert a.report(sid).json()["score"] > 0
    assert a.turns(sid) == b.turns(sid)
    assert b.http.delete(f"/api/v1/sessions/{sid}").status_code == 204
    assert a.get(f"/{sid}").status_code == 404


@needs_postgres
@pytest.mark.parametrize(
    "ids, statuses", [(("turn-0001",) * 2, [200, 200]), (("turn-0001", "turn-0002"), [200, 409])]
)
def test_simultaneous_answers_on_two_servers(ids, statuses):
    barrier = Barrier(2)
    stores = [PostgresStore(TEST_DATABASE_URL) for _ in range(2)]
    apis = [Api(store=s, writer=MeetingWriter(barrier)) for s in stores]
    sid = apis[0].new()
    with ThreadPoolExecutor(2) as pool:
        jobs = [
            pool.submit(api.answer, sid, LONG_STAR, turn_id=i)
            for api, i in zip(apis, ids, strict=True)
        ]
        replies = [j.result() for j in jobs]
    assert sorted(r.status_code for r in replies) == statuses
    assert [t["speaker"] for t in apis[0].turns(sid)] == ["ai", "user", "ai"]
    for s in stores:
        s.close()


@needs_postgres
def test_new_server_leaves_running_evaluations_alone(servers):
    a, b = servers
    sid = a.new()
    a.engine.store.commit(sid, 1, [], status="evaluating", evaluating_since=now_ms())
    late = PostgresStore(TEST_DATABASE_URL)
    assert Api(store=late).get(f"/{sid}").json()["status"] == "evaluating"
    late.close()
    # Server penilainya mati: setelah batas waktu, sesi boleh dinilai ulang dari server mana pun.
    a.engine.store.commit(sid, 2, [], evaluating_since=now_ms() - EVALUATION_LOST_MS - 1)
    assert b.get(f"/{sid}").json()["error"] == "interrupted"
    assert b.post(f"/{sid}/evaluate").status_code == 202


@needs_postgres
def test_failed_insert_rolls_back(servers):
    store, sid = servers[0].engine.store, str(uuid.uuid4())
    store.create(sid, {}, {}, "x")
    with pytest.raises(psycopg.Error):
        store.commit(sid, 0, [{"speaker": "user", "text": None, "phase": "core"}], status="live")
    assert (store.snapshot(sid).session["status"], store.snapshot(sid).session["version"]) == (
        "created",
        0,
    )
    store.commit(sid, 0, [], status="live")
    with pytest.raises(StaleSession):
        store.commit(sid, 0, [], status="completed")


@needs_postgres
def test_tables_are_created_once_by_servers_starting_together():
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True) as db:
        db.execute("DROP SCHEMA IF EXISTS interviewbantu CASCADE")
    stores = [PostgresStore(TEST_DATABASE_URL) for _ in range(6)]
    with ThreadPoolExecutor(6) as pool:
        assert list(pool.map(lambda s: s.snapshot("none"), stores)) == [None] * 6
    for s in stores:
        s.close()
    with psycopg.connect(TEST_DATABASE_URL) as db:
        rls = db.execute(
            "SELECT relrowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
            " WHERE nspname = 'interviewbantu' AND relkind = 'r'"
        ).fetchall()
    assert rls == [(True,)] * 3


@needs_postgres
def test_dropped_connections_are_replaced_at_once():
    """Vercel membekukan proses, lalu semua koneksinya mati bersamaan."""
    store = PostgresStore(TEST_DATABASE_URL, max_connections=8)
    api, together = Api(store=store), Barrier(8)
    sid = api.new()

    def hold(_):
        with store._reading():
            together.wait(5)

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(hold, range(8)))
    assert len(store._connections._idle) == 8
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True) as db:
        db.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE pid <> pg_backend_pid() AND datname = current_database()"
        )
    started = time.monotonic()
    assert api.answer(sid).status_code == 200
    assert time.monotonic() - started < 2
    store.close()


def test_unreachable_database_is_a_clean_503():
    store = PostgresStore("postgresql://u:secret@127.0.0.1:1/x")
    api = Api(store=store)
    assert api.http.get("/api/v1/health").status_code == 200
    r = api.get("/any-id")
    assert (r.status_code, "secret" in r.text) == (503, False)
    store.close()


def test_connection_address_rules():
    remote = connection_info("postgresql://u:p@db.example.test:6543/postgres")
    assert "sslmode=require" in remote
    assert "sslmode" not in connection_info("postgresql://u:p@localhost/postgres")
    assert "sslmode=verify-full" in connection_info(
        "postgresql://u:p@db.example.test/x?sslmode=verify-full"
    )
    for bad in ("postgresql://u:[YOUR-PASSWORD]@h/x", "postgresql://u:s3cret%zz@h/x"):
        with pytest.raises(ValueError) as e:
            connection_info(bad)
        assert "s3cret" not in str(e.value)


def test_memory_database_wins_over_the_postgres_address(monkeypatch):
    monkeypatch.setenv("IB_DATABASE_URL", " postgresql://u:p@h/x ")
    monkeypatch.setenv("IB_DB_PATH", ":memory:")
    assert Settings(_env_file=None).postgres_url == ""
    monkeypatch.setenv("IB_DB_PATH", "x.sqlite3")
    assert Settings(_env_file=None).postgres_url == "postgresql://u:p@h/x"


def test_nul_characters_never_reach_the_database(api):
    sid = api.new(role="QA\0 Engineer")
    assert api.get(f"/{sid}").json()["role"] == "QA Engineer"
    assert api.answer(sid, "I led\0 a team.").status_code == 200
    for blank in ("\0", "   ", "\n\t ", " \0 "):
        assert api.answer(sid, blank).status_code == 422
    assert api.post("", {"type": "screening", "role": "    "}).status_code == 422
    assert api.get("/a%00b").status_code == 404
    assert api.http.delete("/api/v1/sessions/a%00b").status_code == 404
