from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://postgres:postgres@127.0.0.1:54322/postgres"
    redis_url: str = "redis://127.0.0.1:6379/0"
    supabase_url: str = "http://127.0.0.1:54321"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # Hackathon (K-36): SQLite lokal. ":memory:" untuk tes, hilang saat server berhenti.
    ib_db_path: str = ".data/interviewbantu.sqlite3"
    # "script" (naskah tetap, deterministik) atau "gemini" (K-33, naskah jadi cadangan).
    ib_interviewer: str = "script"


settings = Settings()
