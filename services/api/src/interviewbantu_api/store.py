"""Penyimpanan sesi, giliran, dan laporan.

Untuk hackathon (K-36) memakai SQLite bawaan Python: tanpa server, dan ":memory:" untuk tes.
Skema mengikuti subset docs/06 (interview_sessions, turns, evaluations). Hanya TEKS yang disimpan:
tidak ada kolom untuk audio atau video (CLAUDE.md, docs/07).
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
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


def now_ms() -> int:
    return int(time.time() * 1000)


class Store:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA)
        self.lock = threading.RLock()

    # -- sesi ---------------------------------------------------------------

    def create(self, sid: str, config: dict, interviewer_model: str) -> None:
        with self.lock, self.db:
            self.db.execute(
                "INSERT INTO sessions (id, config, status, flow, interviewer_model, created_at)"
                " VALUES (?, ?, 'created', ?, ?, ?)",
                (
                    sid,
                    json.dumps(config),
                    json.dumps({"q": 0, "probed": False}),
                    interviewer_model,
                    now_ms(),
                ),
            )

    def get(self, sid: str) -> dict[str, Any] | None:
        row = self.db.execute("SELECT * FROM sessions WHERE id = ?", (sid,)).fetchone()
        return _session(row) if row else None

    def list(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = self.db.execute(
            "SELECT * FROM sessions ORDER BY created_at DESC, rowid DESC LIMIT ?", (limit,)
        ).fetchall()
        return [_session(r) for r in rows]

    def update(self, sid: str, **fields: Any) -> None:
        enc = {
            k: json.dumps(v) if k in ("flow", "report") and v is not None else v
            for k, v in fields.items()
        }
        cols = ", ".join(f"{k} = ?" for k in enc)
        with self.lock, self.db:
            self.db.execute(f"UPDATE sessions SET {cols} WHERE id = ?", (*enc.values(), sid))

    def delete(self, sid: str) -> bool:
        with self.lock, self.db:
            cur = self.db.execute("DELETE FROM sessions WHERE id = ?", (sid,))
        return cur.rowcount > 0

    # -- giliran ------------------------------------------------------------

    def add_turn(self, sid: str, turn: dict[str, Any]) -> dict[str, Any]:
        with self.lock, self.db:
            seq = self.db.execute(
                "SELECT COALESCE(MAX(seq), -1) + 1 FROM turns WHERE session_id = ?", (sid,)
            ).fetchone()[0]
            row = {
                "seq": seq,
                "speaker": turn["speaker"],
                "text": turn["text"],
                "phase": turn["phase"],
                "question_index": turn.get("question_index"),
                "probe": bool(turn.get("probe", False)),
                "input_mode": turn.get("input_mode"),
                "duration_ms": turn.get("duration_ms"),
                "at": now_ms(),
            }
            self.db.execute(
                "INSERT INTO turns (session_id, seq, speaker, text, phase, question_index, probe,"
                " input_mode, duration_ms, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    sid,
                    row["seq"],
                    row["speaker"],
                    row["text"],
                    row["phase"],
                    row["question_index"],
                    int(row["probe"]),
                    row["input_mode"],
                    row["duration_ms"],
                    row["at"],
                ),
            )
        return row

    def turns(self, sid: str) -> list[dict[str, Any]]:
        rows = self.db.execute(
            "SELECT * FROM turns WHERE session_id = ? ORDER BY seq", (sid,)
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d.pop("session_id")
            d["probe"] = bool(d["probe"])
            out.append(d)
        return out


def _session(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    d["config"] = json.loads(d["config"])
    d["flow"] = json.loads(d["flow"])
    d["report"] = json.loads(d["report"]) if d["report"] else None
    d["ended_early"] = bool(d["ended_early"])
    return d
