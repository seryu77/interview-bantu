"""Tes STT streaming Deepgram dengan mikrofon (spike Fase 0).

Mengukur "lag" hasil: selisih antara waktu hasil tiba dan waktu akhir audio yang dicakup hasil itu.
Perkiraan: audio dikirim real-time, jadi waktu audio kira-kira sama dengan waktu sejak stream mulai.

Prasyarat sistem: portaudio (Arch: sudo pacman -S portaudio).
Jalankan:
    pnpm spike:stt --lang id --seconds 30
Bicara ke mikrofon. Jangan ucapkan data pribadi (ini hanya uji).
"""

import argparse
import asyncio
import json
import os
import time
from urllib.parse import urlencode

from dotenv import find_dotenv, load_dotenv

from .timing import percentile

URL = "wss://api.deepgram.com/v1/listen"
SAMPLE_RATE = 16000


async def run(lang: str, seconds: float, model: str, endpointing_ms: int) -> None:
    import sounddevice as sd  # import lazy: butuh portaudio
    import websockets

    key = os.environ.get("DEEPGRAM_API_KEY")
    if not key:
        raise SystemExit("DEEPGRAM_API_KEY belum diisi di file .env")

    params = {
        "model": model,
        "language": lang,
        "encoding": "linear16",
        "sample_rate": SAMPLE_RATE,
        "channels": 1,
        "interim_results": "true",
        "endpointing": endpointing_ms,
        "utterance_end_ms": 1000,
        "vad_events": "true",
        "smart_format": "true",
    }
    url = f"{URL}?{urlencode(params)}"

    loop = asyncio.get_running_loop()
    q: asyncio.Queue[bytes] = asyncio.Queue()

    def on_audio(indata, frames, t, status):  # thread audio
        loop.call_soon_threadsafe(q.put_nowait, bytes(indata))

    final_lags: list[float] = []
    speech_final_lags: list[float] = []
    first_partial_lags: list[float] = []
    utterance_end_lags: list[float] = []

    async with websockets.connect(url, additional_headers={"Authorization": f"Token {key}"}) as ws:
        t0 = time.perf_counter()
        print(f"Terhubung (model={model}, lang={lang}). Bicara sekarang selama {seconds:.0f} detik...\n")

        with sd.RawInputStream(
            samplerate=SAMPLE_RATE, channels=1, dtype="int16", blocksize=800, callback=on_audio
        ):

            async def sender() -> None:
                while time.perf_counter() - t0 < seconds:
                    try:
                        chunk = await asyncio.wait_for(q.get(), timeout=0.5)
                    except TimeoutError:
                        continue
                    await ws.send(chunk)
                await ws.send(json.dumps({"type": "CloseStream"}))

            async def receiver() -> None:
                seen_partial_for_utterance = False
                async for msg in ws:
                    data = json.loads(msg)
                    if data.get("type") == "UtteranceEnd":
                        lag = ((time.perf_counter() - t0) - data["last_word_end"]) * 1000
                        utterance_end_lags.append(lag)
                        print(f"[UTTERANCE_END lag={lag:6.0f}ms] (user selesai bicara)")
                        continue
                    if data.get("type") != "Results":
                        continue
                    text = data["channel"]["alternatives"][0].get("transcript", "")
                    if not text:
                        continue
                    audio_end = data["start"] + data["duration"]
                    lag_ms = ((time.perf_counter() - t0) - audio_end) * 1000
                    if data.get("is_final"):
                        final_lags.append(lag_ms)
                        tag = "SPEECH_FINAL" if data.get("speech_final") else "FINAL"
                        if data.get("speech_final"):
                            speech_final_lags.append(lag_ms)
                        print(f"[{tag:<12} lag={lag_ms:6.0f}ms] {text}")
                        seen_partial_for_utterance = False
                    else:
                        if not seen_partial_for_utterance:
                            first_partial_lags.append(lag_ms)
                            seen_partial_for_utterance = True
                        print(f"  ... {text}  (lag={lag_ms:.0f}ms)")

            await asyncio.gather(sender(), receiver())

    print("\n=== Ringkasan STT (Deepgram) ===")
    for label, vals in [
        ("Partial pertama per ucapan", first_partial_lags),
        ("Hasil final", final_lags),
        ("Speech final (akhir ucapan)", speech_final_lags),
        ("Utterance end (cadangan)", utterance_end_lags),
    ]:
        if vals:
            print(
                f"{label:<30} n={len(vals):3d}  p50={percentile(vals, 50):6.0f} ms  "
                f"p95={percentile(vals, 95):6.0f} ms"
            )
        else:
            print(f"{label:<30} belum ada data")
    print("Catatan: lag diperkirakan, dan endpointing ikut menambah waktu pada speech final.")


def main() -> None:
    load_dotenv(find_dotenv(usecwd=True))
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="id", help="id atau en")
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--model", default="nova-3")
    ap.add_argument("--endpointing-ms", type=int, default=300)
    args = ap.parse_args()
    try:
        asyncio.run(run(args.lang, args.seconds, args.model, args.endpointing_ms))
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        raise SystemExit(f"Gagal: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
