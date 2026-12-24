"""Satu pintu ke Gemini (K-33): structured output dengan batas waktu yang benar-benar ditepati.

Dua jebakan yang ditangani di sini (dicek ke API sungguhan, 2026-12-22):
- SDK mengirim timeout sebagai header X-Server-Timeout, dan API menolak nilai di bawah 10 detik
  dengan error 400. Jadi header itu dipatok minimal 10, sementara batas kita dijaga di klien.
- Timeout httpx berlaku per operasi baca, bukan total. Karena itu panggilan dijalankan di thread
  dan ditunggu dengan jam dinding: pemanggil selalu kembali paling lambat setelah `timeout_s`.
"""

from __future__ import annotations

import logging
import math
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

log = logging.getLogger(__name__)

API_MIN_DEADLINE_S = 10
RETRYABLE = {408, 429, 500, 502, 503, 504}

T = TypeVar("T", bound=BaseModel)


class GeminiError(Exception):
    """Pesan hanya berisi jenis kesalahan: tanpa kunci, prompt, atau teks kandidat."""

    def __init__(self, reason: str, retryable: bool = False):
        super().__init__(reason)
        self.reason = reason
        self.retryable = retryable


class GeminiClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        thinking_level: str | None = None,
        base_url: str | None = None,
        max_workers: int = 16,
    ):
        if not api_key:
            raise ValueError("GEMINI_API_KEY kosong")
        from google import genai  # import lazy: mode naskah tidak perlu memuat SDK
        from google.genai import types

        self._types = types
        self._client = genai.Client(
            api_key=api_key, http_options=types.HttpOptions(base_url=base_url)
        )
        self.model = model
        self.thinking_level = thinking_level
        self._pool = ThreadPoolExecutor(max_workers, thread_name_prefix="gemini")

    def generate(
        self,
        *,
        system: str,
        content: str,
        schema: type[T],
        timeout_s: float,
        max_output_tokens: int,
        temperature: float = 0.0,
        seed: int | None = None,
    ) -> T:
        types = self._types
        extra: dict[str, Any] = {}
        if self.thinking_level:
            extra["thinking_config"] = types.ThinkingConfig(thinking_level=self.thinking_level)
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
            max_output_tokens=max_output_tokens,
            temperature=temperature,
            seed=seed,
            http_options=types.HttpOptions(
                timeout=max(1, int(timeout_s * 1000)),
                headers={"X-Server-Timeout": str(max(API_MIN_DEADLINE_S, math.ceil(timeout_s)))},
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
            **extra,
        )
        future = self._pool.submit(
            self._client.models.generate_content, model=self.model, contents=content, config=config
        )
        try:
            res = future.result(timeout=timeout_s)
        except FutureTimeout:
            future.cancel()
            raise GeminiError("timeout", retryable=True) from None
        except Exception as e:  # noqa: BLE001 - SDK dan httpx punya banyak jenis error
            code = getattr(e, "code", None)
            if "Timeout" in type(e).__name__:
                raise GeminiError("timeout", retryable=True) from None
            name = f"http_{code}" if isinstance(code, int) else type(e).__name__
            transport = type(e).__module__.startswith("httpx")
            raise GeminiError(name, retryable=code in RETRYABLE or transport) from None

        candidate = (res.candidates or [None])[0]
        finish = getattr(getattr(candidate, "finish_reason", None), "name", None)
        if finish != "STOP":
            raise GeminiError(f"finish_{(finish or 'empty').lower()}", retryable=True)
        try:
            return schema.model_validate_json(res.text or "")
        except ValidationError:
            raise GeminiError("invalid_output", retryable=True) from None
