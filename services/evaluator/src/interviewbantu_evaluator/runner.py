"""Menjalankan evaluator untuk satu interview: paralel per jawaban, coba ulang, lalu cadangan.

Satu laporan selalu dinilai oleh satu backend. Kalau satu jawaban saja gagal dinilai Gemini,
semuanya dinilai ulang oleh aturan cadangan, supaya skor antar jawaban tetap sebanding.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from .contract import AnswerEvaluation, EvaluationRequest, EvaluatorBackend, EvaluatorError
from .report import Report, build_report

log = logging.getLogger(__name__)

ATTEMPTS = 4
PARALLEL = 4


def _with_retry(
    backend: EvaluatorBackend,
    request: EvaluationRequest,
    deadline: float,
    call_timeout_s: float,
    sleep: Callable[[float], None],
) -> AnswerEvaluation:
    for attempt in range(ATTEMPTS):
        left = deadline - time.monotonic()
        if left <= 1:
            raise EvaluatorError("timeout")
        try:
            return backend.evaluate(request, min(call_timeout_s, left))
        except EvaluatorError as e:
            wait = 1.5 * 2**attempt
            if not e.retryable or attempt == ATTEMPTS - 1:
                raise
            if time.monotonic() + wait >= deadline:
                raise
            log.info("evaluator %s, coba lagi (%s)", e.reason, attempt + 1)
            sleep(wait)
    raise AssertionError("tidak tercapai")


def evaluate_interview(
    interview_type: str,
    requests: list[EvaluationRequest],
    backend: EvaluatorBackend,
    fallback: EvaluatorBackend | None = None,
    budget_s: float = 90,
    call_timeout_s: float = 30,
    sleep: Callable[[float], None] = time.sleep,
) -> Report:
    """Selalu selesai dalam sekitar `budget_s`. Melempar EvaluatorError bila tidak ada cadangan."""
    # Jawaban yang tidak menguji dimensi apa pun tetap tampil di laporan, tapi tidak dinilai.
    todo = [i for i, r in enumerate(requests) if r.dimensions]
    results = [AnswerEvaluation() for _ in requests]
    deadline = time.monotonic() + budget_s
    try:
        with ThreadPoolExecutor(PARALLEL, thread_name_prefix="evaluate") as pool:
            jobs = [
                pool.submit(_with_retry, backend, requests[i], deadline, call_timeout_s, sleep)
                for i in todo
            ]
            try:
                for i, job in zip(todo, jobs, strict=True):
                    results[i] = job.result()
            except BaseException:
                for job in jobs:
                    job.cancel()
                raise
        return build_report(interview_type, requests, results, backend.name)
    except EvaluatorError as e:
        if fallback is None:
            raise
        log.warning("evaluator %s gagal (%s), memakai %s", backend.name, e.reason, fallback.name)
        for i in todo:
            results[i] = fallback.evaluate(requests[i], call_timeout_s)
        return build_report(
            interview_type, requests, results, fallback.name, fallback_reason=e.reason
        )
