"""Pintu masuk khusus Vercel (vercel.json). Server biasa memakai interviewbantu_api.main:app langsung.

Di Vercel hanya /tmp yang bisa ditulis, dan proses bisa dibekukan begitu respons terkirim. Jadi
database ditaruh di /tmp dan penilaian diselesaikan sebelum respons dikirim. Isi /tmp tidak dibagi
antar instance dan hilang saat instance mati: hanya cukup untuk demo, belum untuk user nyata.
"""

import os

os.environ.setdefault("IB_DB_PATH", "/tmp/interviewbantu.sqlite3")
os.environ.setdefault("IB_EVALUATE_INLINE", "true")

from interviewbantu_api.main import app

__all__ = ["app"]
