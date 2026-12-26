"""Pintu masuk khusus Vercel (vercel.json). Server biasa memakai interviewbantu_api.main:app langsung.

Di Vercel hanya /tmp yang bisa ditulis, dan proses bisa dibekukan begitu respons terkirim. Jadi
penilaian diselesaikan sebelum respons dikirim, dan data disimpan di Postgres (IB_DATABASE_URL).

Tanpa IB_DATABASE_URL, API tetap jalan dengan SQLite di /tmp. Isinya tidak dibagi antar instance,
jadi sesi bisa hilang di tengah interview: hanya untuk percobaan.
"""

import logging
import os

os.environ.setdefault("IB_DB_PATH", "/tmp/interviewbantu.sqlite3")
os.environ.setdefault("IB_EVALUATE_INLINE", "true")

from interviewbantu_api.main import app

if not os.environ.get("IB_DATABASE_URL", "").strip():
    logging.getLogger("uvicorn.error").warning("IB_DATABASE_URL kosong: sesi bisa hilang antar instance")

__all__ = ["app"]
