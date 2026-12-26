import os
import time
from collections.abc import Iterator
from typing import Protocol


class LLM(Protocol):
    def stream(self, system: str, messages: list[dict]) -> Iterator[str]: ...


class TTS(Protocol):
    def first_audio_ms(self, text: str) -> float: ...


class FakeLLM:
    """LLM tiruan untuk tes tanpa API key. Mengeluarkan teks tetap per potongan kecil."""

    def __init__(self, reply: str, chunk_chars: int = 6, delay_s: float = 0.0):
        self.reply = reply
        self.chunk_chars = chunk_chars
        self.delay_s = delay_s

    def stream(self, system: str, messages: list[dict]) -> Iterator[str]:
        for i in range(0, len(self.reply), self.chunk_chars):
            if self.delay_s:
                time.sleep(self.delay_s)
            yield self.reply[i : i + self.chunk_chars]


class FakeTTS:
    """TTS tiruan. Mengembalikan latensi ASUMSI dari konfigurasi, bukan ukuran nyata."""

    def __init__(self, assumed_ms: float = 200.0):
        self.assumed_ms = assumed_ms

    def first_audio_ms(self, text: str) -> float:
        return self.assumed_ms


class GeminiLLM:
    """LLM Gemini lewat google-genai. Kunci dibaca SDK dari GEMINI_API_KEY atau GOOGLE_API_KEY."""

    def __init__(self, model: str, max_tokens: int = 300, thinking_budget: int | None = None):
        from google import genai  # import lazy

        self.client = genai.Client()
        self.model = model
        self.max_tokens = max_tokens
        self.thinking_budget = thinking_budget

    def stream(self, system: str, messages: list[dict]) -> Iterator[str]:
        from google.genai import types

        contents = [
            types.Content(
                role="user" if m["role"] == "user" else "model",
                parts=[types.Part(text=m["content"])],
            )
            for m in messages
        ]
        cfg: dict = {"system_instruction": system, "max_output_tokens": self.max_tokens}
        if self.thinking_budget is not None:
            cfg["thinking_config"] = types.ThinkingConfig(thinking_budget=self.thinking_budget)
        attempts = 3
        for attempt in range(attempts):
            started = False
            try:
                for chunk in self.client.models.generate_content_stream(
                    model=self.model,
                    contents=contents,
                    config=types.GenerateContentConfig(**cfg),
                ):
                    if chunk.text:
                        started = True
                        yield chunk.text
                return
            except Exception as e:
                # Coba ulang hanya untuk error sementara dan hanya sebelum ada teks keluar.
                # Waktu tunggu ikut terhitung di latency, jadi angkanya tetap jujur.
                code = getattr(e, "code", None)
                if started or code not in (429, 500, 503) or attempt == attempts - 1:
                    raise
                time.sleep(0.5 * 2**attempt)


def default_gemini_model() -> str:
    # Nama diambil dari hasil --list-models akun ini. Ganti lewat GEMINI_MODEL.
    return os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")


def list_gemini_models() -> list[str]:
    from google import genai

    client = genai.Client()
    return sorted(m.name for m in client.models.list() if m.name and "gemini" in m.name)
