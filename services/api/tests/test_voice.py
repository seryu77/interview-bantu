"""Suara lewat vendor (voice.py) dengan vendor tiruan. Tidak ada panggilan jaringan."""

import json

import httpx
import pytest
from interviewbantu_api import main
from interviewbantu_api.config import Settings
from interviewbantu_api.store import now_ms
from interviewbantu_api.voice import MAX_TERMS, Voice, terms_for, word_times


class Vendors:
    """Menjawab seperti Deepgram dan ElevenLabs, dan mencatat permintaannya."""

    def __init__(self, status=200):
        self.status = status
        self.calls = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        if self.status != 200:
            return httpx.Response(self.status, json={"message": "key sk-rahasia ditolak"})
        if request.url.path == "/v1/auth/grant":
            return httpx.Response(200, json={"access_token": "token-sementara", "expires_in": 30})
        text = json.loads(request.content)["text"]
        return httpx.Response(200, json={
            "audio_base64": "bXAz",
            "alignment": {
                "character_start_times_seconds": [i / 10 for i in range(len(text))],
                "character_end_times_seconds": [(i + 1) / 10 for i in range(len(text))],
            },
        })  # fmt: skip


def cloud(vendors, **kw):
    kw = {"ib_voice": "cloud", "deepgram_api_key": "dg-rahasia", "elevenlabs_api_key": "el-rahasia", **kw}
    cfg = Settings(_env_file=None, **kw)
    return Voice(cfg, httpx.Client(transport=httpx.MockTransport(vendors)))


def test_browser_mode_never_contacts_a_vendor(make_api):
    vendors = Vendors()
    api = make_api(voice=cloud(vendors, ib_voice="browser"))
    sid = api.new()
    assert api.get(f"/{sid}").json()["voice"] == {"listen": False, "speak": False}
    assert api.post(f"/{sid}/listen").status_code == 503
    assert api.get(f"/{sid}/turns/0/speech").status_code == 503
    assert vendors.calls == []


def test_listen_returns_a_short_token_and_no_key(make_api):
    vendors = Vendors()
    api = make_api(voice=cloud(vendors))
    sid = api.new(role="Data Engineer", jd="Wajib bisa PostgreSQL, dbt dan C++ untuk tim data.")
    r = api.post(f"/{sid}/listen")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    url = httpx.URL(r.json()["url"])
    assert (url.scheme, url.host, url.path) == ("wss", "api.deepgram.com", "/v2/listen")
    assert url.params.get_list("language_hint") == ["id", "en"]
    assert url.params["mip_opt_out"] == "true"
    terms = url.params.get_list("keyterm")
    assert terms[0] == "Data Engineer" and {"PostgreSQL", "C++", "hackathon"} <= set(terms)
    assert r.json()["token"] == "token-sementara" and "rahasia" not in r.text


def test_speech_reads_a_stored_ai_turn_once(make_api):
    vendors = Vendors()
    api = make_api(voice=cloud(vendors))
    sid = api.new()
    text = api.turns(sid)[0]["text"]
    first = api.get(f"/{sid}/turns/0/speech").json()
    assert json.loads(vendors.calls[0].content)["text"] == text
    assert len(first["words"]) == len(text.split()) and first["words"][0][0] == 0
    assert api.get(f"/{sid}/turns/0/speech").json() == first
    assert len(vendors.calls) == 1  # ulangan memakai cache


def test_speech_never_reads_candidate_text_or_unknown_turns(make_api):
    vendors = Vendors()
    api = make_api(voice=cloud(vendors))
    sid = api.new()
    api.answer(sid, "Please read this aloud.")
    assert api.turns(sid)[1]["speaker"] == "user"
    assert api.get(f"/{sid}/turns/1/speech").status_code == 404
    assert api.get(f"/{sid}/turns/99/speech").status_code == 404
    assert vendors.calls == []


def test_voice_follows_the_session_lifecycle(make_api, monkeypatch):
    api = make_api(voice=cloud(Vendors()))
    sid = api.new(start=False)
    assert api.post(f"/{sid}/listen").status_code == 409
    api.post(f"/{sid}/start")
    assert api.post(f"/{sid}/listen").status_code == 200
    api.post(f"/{sid}/end")
    assert api.get(f"/{sid}/turns/0/speech").status_code == 200  # kalimat penutup masih terdengar
    later = now_ms() + main.CLOSING_MS + 1000
    monkeypatch.setattr(main, "now_ms", lambda: later)
    assert api.get(f"/{sid}/turns/0/speech").status_code == 409
    assert api.post("/tidak-ada/listen").status_code == 404


def test_daily_limit_falls_back_to_the_browser(make_api, monkeypatch):
    vendors = Vendors()
    api = make_api(voice=cloud(vendors))
    sid = api.new()
    monkeypatch.setattr(main.settings, "ib_daily_voice_sessions", 0)
    assert api.post(f"/{sid}/listen").status_code == 503
    assert vendors.calls == []


@pytest.mark.parametrize("status", [401, 402, 403, 429, 500])
def test_vendor_errors_are_hidden(make_api, caplog, status):
    api = make_api(voice=cloud(Vendors(status)))
    sid = api.new()
    for r in (api.post(f"/{sid}/listen"), api.get(f"/{sid}/turns/0/speech")):
        assert r.status_code == 503 and r.json() == {"detail": "Voice is not available"}
    assert "rahasia" not in caplog.text


def test_terms_and_word_times():
    terms = terms_for("QA Intern", "Kami mencari kandidat untuk " + "Node.js TypeScript SQL " * 50)
    assert terms[0] == "QA Intern" and {"Node.js", "TypeScript", "SQL"} <= set(terms)
    assert len(terms) <= MAX_TERMS and len(terms) == len({t.lower() for t in terms})
    assert "Kami" not in terms
    assert word_times("Hi  you", [0, 1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 6, 7]) == [(0, 2), (4, 7)]
    assert word_times("Hi", [0], [1]) == []  # waktu tidak cocok lebih baik dibuang
