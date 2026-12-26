import os

# Harus di-set sebelum interviewbantu_api diimpor: tes tidak boleh menulis file DB atau memanggil
# Gemini. Variabel lingkungan menang atas .env, jadi kunci asli di .env tidak pernah terpakai.
os.environ["IB_DB_PATH"] = ":memory:"
os.environ["IB_DATABASE_URL"] = ""
os.environ["IB_INTERVIEWER"] = "script"
os.environ["IB_EVALUATOR"] = "rules"
os.environ["IB_PLANNER"] = "standard"
os.environ["GEMINI_API_KEY"] = ""
os.environ["IB_VOICE"] = "browser"

import time

import pytest
from fastapi.testclient import TestClient
from interviewbantu_api.engine import InterviewEngine
from interviewbantu_api.main import create_app, rules_only
from interviewbantu_api.postgres_store import PostgresStore
from interviewbantu_api.store import Store
from interviewbantu_api.writer import ScriptWriter

LONG_STAR = (
    "During my final year project I led a team of four. Our designer wanted a social feed but I "
    "decided to show him feedback from 30 students, who mostly asked for faster booking. "
    "In the end we launched two weeks earlier and bookings increased by 40 percent. "
    "I learned to agree early."
)

# Diisi alamat Postgres khusus tes: semua tes API lalu berjalan di Postgres, bukan SQLite.
TEST_DATABASE_URL = os.environ.get("IB_TEST_DATABASE_URL", "")
_shared: list[PostgresStore] = []


def new_store() -> Store:
    if not TEST_DATABASE_URL:
        return Store(":memory:")
    if not _shared:
        _shared.append(PostgresStore(TEST_DATABASE_URL, max_connections=8))
    return _shared[0]


class Api:
    """Pembungkus tipis TestClient supaya tes terbaca sebagai langkah user."""

    def __init__(self, voice=None, **engine):
        self.engine = InterviewEngine(
            store=engine.pop("store", None) or new_store(),
            writer=engine.pop("writer", None) or ScriptWriter(),
            evaluate=engine.pop("evaluate", rules_only),
            **engine,
        )
        # raise_server_exceptions=False: error tak terduga terlihat sebagai 500, seperti klien asli.
        self.http = TestClient(create_app(self.engine, voice), raise_server_exceptions=False)

    def post(self, path, body=None):
        return self.http.post(f"/api/v1/sessions{path}", json=body)

    def get(self, path):
        return self.http.get(f"/api/v1/sessions{path}")

    def new(self, start=True, **kw) -> str:
        body = {"type": "behavioral", "role": "Product Manager Intern", **kw}
        r = self.post("", body)
        assert r.status_code == 201, r.text
        sid = r.json()["id"]
        if start:
            assert self.post(f"/{sid}/start").status_code == 200
        return sid

    def answer(self, sid, text=LONG_STAR, **kw):
        return self.post(f"/{sid}/answer", {"text": text, **kw})

    def to_candidate_phase(self, sid):
        for _ in range(12):
            if self.answer(sid).json()["ai"][0]["phase"] == "candidate":
                return
        raise AssertionError("fase kandidat tidak tercapai")

    def turns(self, sid):
        return self.get(f"/{sid}/transcript").json()["turns"]

    def report(self, sid, timeout_s=5.0):
        """Polling seperti web: 202 berarti belum selesai."""
        end = time.monotonic() + timeout_s
        while (r := self.get(f"/{sid}/report")).status_code == 202:
            assert r.json()["status"] == "evaluating"
            assert time.monotonic() < end, "laporan macet di evaluating"
            time.sleep(0.01)
        return r


@pytest.fixture
def make_api():
    return Api


@pytest.fixture
def api():
    return Api()
