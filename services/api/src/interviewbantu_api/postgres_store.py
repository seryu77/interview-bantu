"""Penyimpanan Postgres untuk server yang berjalan lebih dari satu, misalnya di Vercel (K-43).

Aturannya sama dengan Store (SQLite), hanya koneksi dan skemanya yang berbeda. Dibuat untuk pooler
Supabase mode transaksi: tanpa prepared statement, tanpa SET, dan tanpa kunci tingkat koneksi.

Tabel ada di skema `interviewbantu`, bukan `public`. Data API Supabase membuka `public` ke siapa pun
yang punya anon key. RLS tanpa policy menjadi lapisan kedua bila skema ini suatu saat ikut dibuka.
"""

from __future__ import annotations

import threading
from collections import deque
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.pq import TransactionStatus
from psycopg.rows import dict_row

from .store import StorageUnavailable, Store

SCHEMA_VERSION = 1
LOCAL_HOSTS = ("", "localhost", "127.0.0.1", "::1")
# Angka tetap untuk kunci migrasi, supaya dua server yang menyala bersamaan membuat tabel bergantian.
MIGRATION_LOCK = 4_311_220_026

SCHEMA = """
CREATE SCHEMA IF NOT EXISTS interviewbantu;
CREATE TABLE IF NOT EXISTS interviewbantu.sessions (
  id TEXT PRIMARY KEY,
  config TEXT NOT NULL,
  status TEXT NOT NULL,
  flow TEXT NOT NULL,
  plan TEXT,
  interviewer_model TEXT NOT NULL,
  ended_early INTEGER NOT NULL DEFAULT 0,
  created_at BIGINT NOT NULL,
  started_at BIGINT,
  ended_at BIGINT,
  evaluating_since BIGINT,
  eval_attempt INTEGER NOT NULL DEFAULT 0,
  report TEXT,
  error TEXT,
  version INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS interviewbantu.turns (
  session_id TEXT NOT NULL REFERENCES interviewbantu.sessions(id) ON DELETE CASCADE,
  seq INTEGER NOT NULL,
  speaker TEXT NOT NULL,
  kind TEXT,
  text TEXT NOT NULL,
  phase TEXT NOT NULL,
  question_index INTEGER,
  probe INTEGER NOT NULL DEFAULT 0,
  input_mode TEXT,
  duration_ms INTEGER,
  writer TEXT,
  turn_id TEXT,
  reply_to INTEGER,
  asked TEXT,
  at BIGINT NOT NULL,
  PRIMARY KEY (session_id, seq)
);
CREATE UNIQUE INDEX IF NOT EXISTS turns_turn_id ON interviewbantu.turns (session_id, turn_id)
  WHERE turn_id IS NOT NULL;
CREATE TABLE IF NOT EXISTS interviewbantu.schema_version (version INTEGER PRIMARY KEY);
ALTER TABLE interviewbantu.sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE interviewbantu.turns ENABLE ROW LEVEL SECURITY;
ALTER TABLE interviewbantu.schema_version ENABLE ROW LEVEL SECURITY;
"""


def connection_info(url: str) -> str:
    """Lengkapi alamat database. Pesan error tidak pernah memuat alamatnya, karena berisi password."""
    url = url.strip()
    if "[" in url and "PASSWORD" in url.upper():
        raise ValueError(
            "IB_DATABASE_URL masih berisi [YOUR-PASSWORD]. Ganti dengan password database."
        )
    try:
        have = conninfo_to_dict(url)
    except psycopg.Error:
        raise ValueError(
            "IB_DATABASE_URL tidak bisa dibaca. Karakter khusus di password harus di-encode, "
            "misalnya @ menjadi %40."
        ) from None
    extra: dict[str, Any] = {"connect_timeout": 5, "tcp_user_timeout": 5000}
    if str(have.get("host") or "") not in LOCAL_HOSTS:
        extra["sslmode"] = "require"
    return make_conninfo(url, **{k: v for k, v in extra.items() if k not in have})


class Connections:
    """Koneksi yang dipakai ulang, tanpa thread latar.

    Vercel membekukan proses di antara permintaan, sehingga semua koneksi yang menganggur bisa mati
    bersamaan. Begitu satu ketahuan mati, semuanya dibuang dan dibuat baru. (psycopg_pool mencobanya
    satu per satu dengan jeda yang terus bertambah: 8 koneksi mati berarti macet lebih dari 8 detik.)
    """

    def __init__(self, info: str, limit: int, wait_s: float = 8):
        self._info = info
        self._slots = threading.BoundedSemaphore(limit)
        self._wait_s = wait_s
        self._idle: deque[psycopg.Connection] = deque()

    @contextmanager
    def use(self, isolation: psycopg.IsolationLevel) -> Iterator[psycopg.Connection]:
        if not self._slots.acquire(timeout=self._wait_s):
            raise psycopg.OperationalError("semua koneksi sedang dipakai")
        try:
            db = self._alive() or psycopg.connect(
                self._info, row_factory=dict_row, prepare_threshold=None
            )
            try:
                db.isolation_level = isolation
                with db.transaction():
                    yield db
            finally:
                if db.closed or db.info.transaction_status != TransactionStatus.IDLE:
                    db.close()
                else:
                    self._idle.append(db)
        finally:
            self._slots.release()

    def _alive(self) -> psycopg.Connection | None:
        try:
            db = self._idle.pop()
        except IndexError:
            return None
        try:
            db.autocommit = True
            db.execute("SELECT 1")
            db.autocommit = False
            return db
        except psycopg.Error:
            db.close()
            self.close()
            return None

    def close(self) -> None:
        while self._idle:
            try:
                self._idle.pop().close()
            except IndexError:
                return


class PostgresStore(Store):
    _sessions = "interviewbantu.sessions"
    _turns = "interviewbantu.turns"

    def __init__(self, url: str, max_connections: int = 4):
        self._ready = False
        self._migration = threading.Lock()
        self._connections = Connections(connection_info(url), max_connections)

    def _run(self, db: psycopg.Connection, sql: str, params: tuple = ()) -> psycopg.Cursor:
        return db.execute(sql.replace("?", "%s"), params)

    @contextmanager
    def _connection(self, isolation: psycopg.IsolationLevel) -> Iterator[psycopg.Connection]:
        try:
            with self._connections.use(isolation) as db:
                yield db
        except psycopg.OperationalError as e:
            raise StorageUnavailable(type(e).__name__) from None

    def _migrate(self) -> None:
        if self._ready:
            return
        with self._migration:
            if self._ready:
                return
            with self._connection(psycopg.IsolationLevel.READ_COMMITTED) as db:
                if not self._up_to_date(db):
                    db.execute("SELECT pg_advisory_xact_lock(%s)", (MIGRATION_LOCK,))
                    db.execute(SCHEMA)
                    db.execute(
                        "INSERT INTO interviewbantu.schema_version VALUES (%s) ON CONFLICT DO NOTHING",
                        (SCHEMA_VERSION,),
                    )
            self._ready = True

    @staticmethod
    def _up_to_date(db: psycopg.Connection) -> bool:
        found = db.execute("SELECT to_regclass('interviewbantu.schema_version') AS t").fetchone()
        if found["t"] is None:
            return False
        row = db.execute("SELECT MAX(version) AS v FROM interviewbantu.schema_version").fetchone()
        return (row["v"] or 0) >= SCHEMA_VERSION

    @contextmanager
    def _transaction(self) -> Iterator[psycopg.Connection]:
        self._migrate()
        with self._connection(psycopg.IsolationLevel.READ_COMMITTED) as db:
            yield db

    @contextmanager
    def _reading(self) -> Iterator[psycopg.Connection]:
        """Sesi dan gilirannya dibaca dari keadaan database yang sama, walau server lain menulis."""
        self._migrate()
        with self._connection(psycopg.IsolationLevel.REPEATABLE_READ) as db:
            yield db

    def close(self) -> None:
        self._connections.close()
