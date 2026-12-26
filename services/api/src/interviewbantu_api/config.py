from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# services/api/src/interviewbantu_api/config.py, jadi root repo ada empat tingkat di atas folder ini.
REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    # .env dicari di root repo, dari folder mana pun server dijalankan. .env di folder kerja menang.
    # hide_input_in_errors: pesan validasi tidak boleh mencetak isi .env.
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", ".env"), extra="ignore", hide_input_in_errors=True
    )

    redis_url: str = "redis://127.0.0.1:6379/0"
    supabase_url: str = "http://127.0.0.1:54321"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # Hackathon (K-36): SQLite lokal. ":memory:" untuk tes, hilang saat server berhenti.
    # Path relatif dihitung dari root repo.
    ib_db_path: str = ".data/interviewbantu.sqlite3"
    # Alamat Postgres (K-43). Kosong berarti SQLite. Wajib bila server berjalan lebih dari satu.
    ib_database_url: SecretStr = SecretStr("")

    # "script" (naskah tetap, deterministik) atau "gemini" (K-33, naskah jadi cadangan).
    ib_interviewer: Literal["script", "gemini"] = "script"
    # "auto" mengikuti ib_interviewer, jadi mode naskah tidak pernah memanggil Gemini sama sekali.
    ib_evaluator: Literal["auto", "rules", "gemini"] = "auto"
    ib_planner: Literal["auto", "standard", "gemini"] = "auto"

    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-3.5-flash-lite"
    # Model per peran belum diputuskan (D-14). Kosong berarti sama dengan gemini_model.
    gemini_evaluator_model: str = ""

    # "browser": suara dan pengenalan suara bawaan browser. "cloud": Deepgram dan ElevenLabs (K-44).
    ib_voice: Literal["browser", "cloud"] = "browser"
    deepgram_api_key: SecretStr = SecretStr("")  # izinnya harus Member, supaya bisa membuat token
    deepgram_url: str = "https://api.deepgram.com"
    elevenlabs_api_key: SecretStr = SecretStr("")
    elevenlabs_voice_id: str = "hpp4J3VqNfWAUOO0d1Us"  # Bella (K-34), berhenti 31 Desember 2026
    elevenlabs_model: str = "eleven_v4_turbo"
    # Setelah jumlah sesi ini dalam 24 jam, sesi baru memakai suara browser supaya tagihan terbatas.
    ib_daily_voice_sessions: int = 60

    # Batas waktu dalam detik.
    ib_writer_timeout_s: float = 4.0
    ib_planner_timeout_s: float = 15.0
    ib_evaluator_timeout_s: float = 30.0
    ib_evaluation_budget_s: float = 90.0
    # Nilai di dalam permintaan, bukan di thread latar. Untuk serverless (services/api/app.py).
    ib_evaluate_inline: bool = False

    @field_validator("gemini_model")
    @classmethod
    def _model_default(cls, v: str) -> str:
        return v or "gemini-3.5-flash-lite"  # GEMINI_MODEL= yang kosong di .env

    @field_validator("elevenlabs_voice_id")
    @classmethod
    def _voice_default(cls, v: str) -> str:
        return v.strip() or "hpp4J3VqNfWAUOO0d1Us"

    @property
    def use_gemini_writer(self) -> bool:
        return self.ib_interviewer == "gemini"

    @property
    def use_gemini_evaluator(self) -> bool:
        return self.ib_evaluator == "gemini" or (
            self.ib_evaluator == "auto" and self.use_gemini_writer
        )

    @property
    def use_gemini_planner(self) -> bool:
        return self.ib_planner == "gemini" or (self.ib_planner == "auto" and self.use_gemini_writer)

    @property
    def uses_gemini(self) -> bool:
        return self.use_gemini_writer or self.use_gemini_evaluator or self.use_gemini_planner

    @property
    def postgres_url(self) -> str:
        # ":memory:" selalu menang, supaya tes tidak pernah menulis ke database sungguhan.
        if self.ib_db_path == ":memory:":
            return ""
        return self.ib_database_url.get_secret_value().strip()

    @property
    def db_path(self) -> str:
        if self.ib_db_path == ":memory:":
            return self.ib_db_path
        return str(REPO_ROOT / self.ib_db_path)

    @model_validator(mode="after")
    def _gemini_needs_key(self) -> "Settings":
        if self.uses_gemini and not self.gemini_api_key.get_secret_value().strip():
            raise ValueError(
                "Mode gemini aktif (IB_INTERVIEWER, IB_EVALUATOR, atau IB_PLANNER) tapi "
                "GEMINI_API_KEY kosong. Isi kuncinya di .env atau pakai mode script."
            )
        return self


settings = Settings()
