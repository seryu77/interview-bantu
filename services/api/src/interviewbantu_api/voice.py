"""Suara lewat vendor (D-03): Deepgram mendengar kandidat, ElevenLabs menyuarakan interviewer.

Kunci vendor tidak pernah keluar dari server. Suara kandidat TIDAK melewati server ini: browser mengirimnya
langsung ke Deepgram dengan token sekali jalan, dan `mip_opt_out` meminta Deepgram tidak menyimpannya.
Yang disuarakan selalu giliran AI yang sudah tersimpan, jadi endpoint ini tidak bisa dipakai membacakan
teks sembarang. Kalau vendor gagal, web kembali ke suara browser atau mode ketik.
"""

from __future__ import annotations

import logging
import re
from collections import OrderedDict
from dataclasses import dataclass
from threading import Lock
from typing import Any
from urllib.parse import urlencode

import httpx

from .config import Settings

log = logging.getLogger(__name__)

LISTEN_MODEL = "flux-general-multi-v1.5"  # versi dikunci: alias tanpa versi belum mendukung Indonesia
SAMPLE_RATE = 16000
TOKEN_TTL_S = 30  # hanya untuk membuka koneksi
MAX_TERMS = 60
CACHE_SIZE = 64

# Kata yang sering salah dengar di interview kerja, terutama saat diucapkan di tengah kalimat Indonesia.
COMMON_TERMS = (
    "hackathon", "internship", "deadline", "stakeholder", "feedback", "teamwork", "leadership",
    "problem solving", "user research", "roadmap", "backlog", "sprint", "deployment", "roll back",
    "backend", "frontend", "full stack", "database", "API", "bug", "testing", "QA", "UI/UX",
    "machine learning", "React", "FastAPI", "Python", "JavaScript", "Postgres", "Supabase", "GitHub",
    "Figma", "Excel", "magang", "skripsi", "organisasi", "InterviewBantu", "Gembul",
)  # fmt: skip
# Nama teknologi di lowongan: ada huruf besar di tengah, angka, + atau #, atau singkatan.
_NAME = re.compile(r"\b(?:[A-Z][a-z]*[A-Z][\w+#.]*\w|[A-Z][\w]*[+#]+|[A-Z]{2,6}\d?|\w+\.js)(?!\w)")


class VoiceUnavailable(Exception):
    pass


@dataclass(frozen=True)
class Listening:
    url: str
    token: str
    sample_rate: int


@dataclass(frozen=True)
class Speech:
    audio: str  # mp3, base64
    words: list[tuple[float, float]]  # mulai dan selesai tiap kata, detik


def terms_for(role: str, jd: str) -> list[str]:
    found = [role.strip(), *_NAME.findall(jd), *COMMON_TERMS]
    unique = {t.lower(): t for t in reversed(found) if 1 < len(t) <= 60}
    return list(reversed(unique.values()))[:MAX_TERMS]


def word_times(text: str, starts: list[float], ends: list[float]) -> list[tuple[float, float]]:
    """Waktu per huruf menjadi waktu per kata, dengan pembagian kata yang sama seperti di web."""
    if len(starts) != len(text) or len(ends) != len(text):
        return []
    return [(starts[m.start()], ends[m.end() - 1]) for m in re.finditer(r"\S+", text)]


class Voice:
    def __init__(self, cfg: Settings, http: httpx.Client | None = None):
        cloud = cfg.ib_voice == "cloud"
        self._deepgram = cfg.deepgram_api_key.get_secret_value().strip() if cloud else ""
        self._elevenlabs = cfg.elevenlabs_api_key.get_secret_value().strip() if cloud else ""
        self._deepgram_url = cfg.deepgram_url.rstrip("/")
        self.voice_id = cfg.elevenlabs_voice_id
        self._model = cfg.elevenlabs_model
        self._http = http or httpx.Client(timeout=8)
        self._cache: OrderedDict[str, Speech] = OrderedDict()  # hanya suara AI, bukan suara user
        self._lock = Lock()

    @property
    def can_listen(self) -> bool:
        return bool(self._deepgram)

    @property
    def can_speak(self) -> bool:
        return bool(self._elevenlabs and self.voice_id)

    def _post(self, vendor: str, url: str, **kw: Any) -> dict[str, Any]:
        try:
            r = self._http.post(url, **kw)
        except httpx.HTTPError as e:
            log.warning("%s tidak terjangkau: %s", vendor, type(e).__name__)
            raise VoiceUnavailable(vendor) from None
        if r.status_code != 200:
            # Isi respons tidak dicatat, bisa memuat potongan kunci.
            log.warning("%s menolak permintaan: %s", vendor, r.status_code)
            raise VoiceUnavailable(vendor)
        return r.json()

    def listen(self, role: str, jd: str) -> Listening:
        if not self.can_listen:
            raise VoiceUnavailable("deepgram")
        data = self._post(
            "Deepgram",
            f"{self._deepgram_url}/v1/auth/grant",
            headers={"Authorization": f"Token {self._deepgram}"},
            json={"ttl_seconds": TOKEN_TTL_S},
        )
        query = [
            ("model", LISTEN_MODEL),
            ("encoding", "linear16"),
            ("sample_rate", str(SAMPLE_RATE)),
            ("language_hint", "id"),
            ("language_hint", "en"),
            ("mip_opt_out", "true"),
            *(("keyterm", t) for t in terms_for(role, jd)),
        ]
        ws = re.sub(r"^http", "ws", self._deepgram_url)
        return Listening(f"{ws}/v2/listen?{urlencode(query)}", data["access_token"], SAMPLE_RATE)

    def speak(self, text: str) -> Speech:
        if not self.can_speak:
            raise VoiceUnavailable("elevenlabs")
        with self._lock:
            if hit := self._cache.get(text):
                self._cache.move_to_end(text)
                return hit
        data = self._post(
            "ElevenLabs",
            f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}/with-timestamps",
            params={"output_format": "mp3_44100_64"},
            headers={"xi-api-key": self._elevenlabs},
            json={"text": text, "model_id": self._model},
        )
        times = data.get("alignment") or {}
        speech = Speech(
            data["audio_base64"],
            word_times(
                text,
                times.get("character_start_times_seconds") or [],
                times.get("character_end_times_seconds") or [],
            ),
        )
        with self._lock:
            self._cache[text] = speech
            while len(self._cache) > CACHE_SIZE:
                self._cache.popitem(last=False)
        return speech
