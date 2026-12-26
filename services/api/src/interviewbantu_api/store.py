"""Penyimpanan sesi, giliran, dan laporan.

Store memakai SQLite bawaan Python (K-36): tanpa server, dan ":memory:" untuk tes. Bila server
berjalan lebih dari satu, pakai PostgresStore di postgres_store.py.
Skema mengikuti subset docs/06 (interview_sessions, turns, evaluations). Hanya TEKS yang disimpan:
tidak ada kolom untuk audio atau video (CLAUDE.md, docs/07).

Satu koneksi dipakai bersama semua thread, jadi SEMUA akses (baca maupun tulis) lewat satu kunci.
Setiap perubahan sesi menaikkan `version`. Penulis menyebut versi yang ia baca, dan commit ditolak
bila sesi sudah berubah: tidak ada kunci yang perlu ditahan selama menunggu Gemini.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY,
  config TEXT NOT NULL,
  status TEXT NOT NULL,
  flow TEXT NOT NULL,
  interviewer_model TEXT NOT NULL,
  ended_early INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL,
  started_at INTEGER,
  ended_at INTEGER,
  report TEXT
);
CREATE TABLE IF NOT EXISTS turns (
  session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  seq INTEGER NOT NULL,
  speaker TEXT NOT NULL,
  text TEXT NOT NULL,
  phase TEXT NOT NULL,
  question_index INTEGER,
  probe INTEGER NOT NULL DEFAULT 0,
  input_mode TEXT,
  duration_ms INTEGER,
  at INTEGER NOT NULL,
  PRIMARY KEY (session_id, seq)
);
"""
# Kolom yang ditambahkan setelah versi pertama. Database lama dilengkapi saat dibuka.
ADDED_COLUMNS = {
    "sessions": {
        "plan": "TEXT",
        "version": "INTEGER NOT NULL DEFAULT 0",
        "eval_attempt": "INTEGER NOT NULL DEFAULT 0",
        "error": "TEXT",
        "evaluating_since": "INTEGER",
    },
    "turns": {
        "kind": "TEXT",  # user: answer, repeat_request. ai: ask, probe, repeat, answer_candidate, close
        "writer": "TEXT",
        "turn_id": "TEXT",  # kunci idempotensi dari klien
        "reply_to": "INTEGER",  # seq giliran user yang dibalas
        "asked": "TEXT",  # giliran user: pertanyaan follow-up yang dijawab
    },
}
JSON_FIELDS = ("config", "flow", "plan", "report")


def now_ms() -> int:
    return int(time.time() * 1000)


class StaleSession(Exception):
    """Sesi sudah berubah atau terhapus sejak dibaca."""


class StorageUnavailable(Exception):
    """Database tidak bisa dihubungi. Aman dicoba lagi."""


@dataclass
class Snapshot:
    """Sesi dan gilirannya, dibaca dalam satu kunci sehingga selalu cocok."""

    session: dict[str, Any]
    turns: list[dict[str, Any]] = field(default_factory=list)


class Store:
    _sessions = "sessions"
    _turns = "turns"

    def __init__(self, path: str = ":memory:"):
        self._lock = threading.RLock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")
        self._migrate()

    def _migrate(self) -> None:
        with self._transaction() as db:
            for statement in SCHEMA.split(";"):
                db.execute(statement)
            outdated = False
            for table, columns in ADDED_COLUMNS.items():
                have = {r["name"] for r in db.execute(f"PRAGMA table_info({table})")}
                for name, kind in columns.items():
                    if name not in have:
                        db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
                        outdated |= name == "plan"  # laporan dari sebelum ada interview plan
            db.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS turns_turn_id ON turns (session_id, turn_id)"
                " WHERE turn_id IS NOT NULL"
            )
            if outdated:
                # Laporan format lama tidak bisa dibaca lagi. Transkripnya utuh, jadi bisa dinilai ulang.
                db.execute(
                    "UPDATE sessions SET status = 'failed', report = NULL, error = 'outdated_report'"
                    " WHERE status = 'completed'"
                )
            # Proses yang mati di tengah penilaian tidak boleh meninggalkan sesi macet.
            db.execute(
                "UPDATE sessions SET status = 'failed', error = 'interrupted', version = version + 1"
                " WHERE status = 'evaluating'"
            )

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        """Satu transaksi: semua tersimpan, atau tidak sama sekali."""
        with self._lock:
            if not self._db.in_transaction:
                self._db.execute("BEGIN")
            try:
                yield self._db
            except BaseException:
                self._db.rollback()
                raise
            self._db.commit()

    @contextmanager
    def _reading(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            yield self._db

    def _run(self, db: Any, sql: str, params: tuple = ()) -> Any:
        """Jalankan satu perintah. Tanda parameter selalu `?`."""
        return db.execute(sql, params)

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def create(self, sid: str, config: dict, plan: dict, interviewer_model: str) -> None:
        with self._transaction() as db:
            self._run(
                db,
                f"INSERT INTO {self._sessions}"
                " (id, config, status, flow, plan, interviewer_model, created_at)"
                " VALUES (?, ?, 'created', '{}', ?, ?, ?)",
                (sid, json.dumps(config), json.dumps(plan), interviewer_model, now_ms()),
            )

    def snapshot(self, sid: str) -> Snapshot | None:
        if "\0" in sid:  # Postgres menolak karakter ini, dan id seperti itu pasti tidak ada
            return None
        with self._reading() as db:
            return self._load(db, sid)

    def _load(self, db: Any, sid: str) -> Snapshot | None:
        row = self._run(db, f"SELECT * FROM {self._sessions} WHERE id = ?", (sid,)).fetchone()
        if row is None:
            return None
        turns = self._run(
            db, f"SELECT * FROM {self._turns} WHERE session_id = ? ORDER BY seq", (sid,)
        ).fetchall()
        return Snapshot(_session(row), [_turn(t) for t in turns])

    def commit(
        self, sid: str, version: int, turns: list[dict[str, Any]] | None = None, **fields: Any
    ) -> Snapshot:
        """Simpan giliran baru dan perubahan sesi sekaligus. StaleSession bila versinya sudah lewat."""
        encoded = {
            k: json.dumps(v) if k in JSON_FIELDS and v is not None else v
            for k, v in fields.items()
        }
        sets = "".join(f", {k} = ?" for k in encoded)
        with self._transaction() as db:
            cur = self._run(
                db,
                f"UPDATE {self._sessions} SET version = version + 1{sets} WHERE id = ? AND version = ?",
                (*encoded.values(), sid, version),
            )
            if cur.rowcount != 1:
                raise StaleSession(sid)
            seq = self._run(
                db,
                f"SELECT COALESCE(MAX(seq), -1) + 1 AS seq FROM {self._turns} WHERE session_id = ?",
                (sid,),
            ).fetchone()["seq"]
            reply_to = None
            for turn in turns or []:
                row = {"at": now_ms(), "reply_to": reply_to, **turn, "session_id": sid, "seq": seq}
                row["probe"] = int(row.get("probe") or 0)
                self._run(
                    db,
                    f"INSERT INTO {self._turns} ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})",
                    tuple(row.values()),
                )
                if turn["speaker"] == "user":
                    reply_to = seq
                seq += 1
            snap = self._load(db, sid)
            assert snap is not None
            return snap

    def created_between(self, start: int, end: int) -> int:
        with self._reading() as db:
            row = self._run(
                db,
                f"SELECT COUNT(*) AS n FROM {self._sessions} WHERE created_at >= ? AND created_at < ?",
                (start, end),
            ).fetchone()
            return row["n"]

    def delete(self, sid: str) -> bool:
        if "\0" in sid:
            return False
        with self._transaction() as db:
            cur = self._run(db, f"DELETE FROM {self._sessions} WHERE id = ?", (sid,))
            return cur.rowcount > 0


def _session(row: Any) -> dict[str, Any]:
    d = dict(row)
    for k in JSON_FIELDS:
        d[k] = json.loads(d[k]) if d[k] else None
    d["ended_early"] = bool(d["ended_early"])
    return d


def _turn(row: Any) -> dict[str, Any]:
    d = dict(row)
    d.pop("session_id")
    d["probe"] = bool(d["probe"])
    if d["kind"] is None:  # giliran dari database lama
        ai = "close" if d["phase"] == "closing" else "probe" if d["probe"] else "ask"
        d["kind"] = "answer" if d["speaker"] == "user" else ai
    return d
