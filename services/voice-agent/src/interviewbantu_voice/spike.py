"""Spike latency Fase 0 (terminal, teks).

Mengukur LLM nyata (TTFT dan waktu kalimat pertama). Endpointing, STT, dan TTS masih nilai ASUMSI
sampai vendor suara dipilih (D-03). Jalankan:
    uv run --package interviewbantu-voice python -m interviewbantu_voice.spike --provider fake
    uv run --package interviewbantu-voice python -m interviewbantu_voice.spike --provider gemini
"""

import argparse
import os

from dotenv import find_dotenv, load_dotenv

from .pipeline import run_turn
from .prompts import INTERVIEWER_SYSTEM, OPENING_USER_MESSAGE
from .providers import (
    FakeLLM,
    FakeTTS,
    GeminiLLM,
    default_gemini_model,
    list_gemini_models,
)
from .timing import TurnTiming, percentile


def build_llm(provider: str):
    if provider == "fake":
        return FakeLLM(
            "Terima kasih sudah bergabung. Bisa ceritakan sedikit tentang diri Anda? "
            "Saya ingin tahu latar belakang Anda."
        )
    if provider == "gemini":
        budget = os.environ.get("GEMINI_THINKING_BUDGET")
        return GeminiLLM(default_gemini_model(), thinking_budget=int(budget) if budget else None)
    raise ValueError(f"provider tidak dikenal: {provider}")


def summarize(timings: list[TurnTiming]) -> None:
    if not timings:
        print("Belum ada giliran.")
        return
    print("\n=== Ringkasan ===")
    print(f"Giliran: {len(timings)}")
    for label, vals in [
        ("LLM token pertama (DIUKUR)", [t.llm_first_token_ms for t in timings]),
        ("LLM kalimat pertama (DIUKUR)", [t.llm_first_sentence_ms for t in timings]),
        ("Total ke audio pertama (sebagian ASUMSI)", [t.total_ms for t in timings]),
    ]:
        print(f"{label:<44} p50={percentile(vals, 50):7.0f} ms  p95={percentile(vals, 95):7.0f} ms")
    print("Target (docs/08): total p50 < 1500 ms, p95 < 2500 ms")


def main() -> None:
    load_dotenv(find_dotenv(usecwd=True))
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["fake", "gemini"], default="fake")
    ap.add_argument("--lang", choices=["id", "en"], default="id")
    ap.add_argument("--endpointing-ms", type=float, default=800.0, help="ASUMSI")
    ap.add_argument("--stt-ms", type=float, default=200.0, help="ASUMSI")
    ap.add_argument("--tts-ms", type=float, default=200.0, help="ASUMSI")
    ap.add_argument("--list-models", action="store_true", help="daftar model Gemini yang tersedia")
    args = ap.parse_args()

    if (args.provider == "gemini" or args.list_models) and not (
        os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    ):
        raise SystemExit("GEMINI_API_KEY belum diisi di file .env. Buat key di Google AI Studio.")
    if args.list_models:
        print("\n".join(list_gemini_models()))
        return

    llm = build_llm(args.provider)
    tts = FakeTTS(args.tts_ms)
    system = INTERVIEWER_SYSTEM[args.lang]
    messages: list[dict] = [{"role": "user", "content": OPENING_USER_MESSAGE[args.lang]}]
    timings: list[TurnTiming] = []

    print(f"Provider: {args.provider}. Ketik jawabanmu, kosongkan baris untuk selesai.\n")
    while True:
        try:
            reply, timing = run_turn(llm, tts, system, messages, args.endpointing_ms, args.stt_ms)
        except Exception as e:  # tampilkan pesan API ringkas, bukan traceback panjang
            print(f"\nGagal memanggil {args.provider}: {type(e).__name__}: {e}")
            summarize(timings)
            raise SystemExit(1)
        timings.append(timing)
        messages.append({"role": "assistant", "content": reply})
        print(f"\nAI: {reply}")
        print(
            f"  [token1={timing.llm_first_token_ms:.0f}ms "
            f"kalimat1={timing.llm_first_sentence_ms:.0f}ms total~{timing.total_ms:.0f}ms]\n"
        )
        user = input("Kamu: ").strip()
        if not user:
            break
        messages.append({"role": "user", "content": user})

    summarize(timings)


if __name__ == "__main__":
    main()
