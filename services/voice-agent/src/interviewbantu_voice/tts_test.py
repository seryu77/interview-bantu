"""Tes TTS streaming ElevenLabs (spike Fase 0).

Mengukur time-to-first-byte (TTFB) audio untuk kalimat interviewer, dan opsional memutar suaranya.
Jalankan:
    pnpm spike:tts --list-voices
    pnpm spike:tts --runs 3 --play
Butuh ELEVENLABS_API_KEY dengan izin Text to Speech, Voices (Read), Models.
"""

import argparse
import os
import time

import httpx
from dotenv import find_dotenv, load_dotenv

from .timing import percentile

BASE = "https://api.elevenlabs.io/v1"
SAMPLE_RATE = 16000

SENTENCES = {
    "id": [
        "Selamat pagi, terima kasih sudah bergabung.",
        "Bisa ceritakan sedikit tentang diri Anda dan latar belakang profesional Anda?",
        "Menarik. Apa yang Anda kerjakan sendiri dalam proyek itu, dan apa hasil akhirnya?",
    ],
    "en": [
        "Good morning, thank you for joining us today.",
        "Could you tell me a little about yourself and your professional background?",
        "Interesting. What did you personally do on that project, and what was the outcome?",
    ],
}


def headers(key: str) -> dict[str, str]:
    return {"xi-api-key": key}


def list_voices(key: str) -> list[dict]:
    r = httpx.get(f"{BASE}/voices", headers=headers(key), timeout=20)
    r.raise_for_status()
    return r.json().get("voices", [])


def synth(
    client: httpx.Client,
    key: str,
    voice_id: str,
    text: str,
    model: str,
    lang: str | None,
    voice_settings: dict | None = None,
):
    """Streaming. Mengembalikan (ttfb_ms, total_ms, audio_bytes)."""
    body: dict = {"text": text, "model_id": model}
    if lang:
        body["language_code"] = lang
    if voice_settings:
        body["voice_settings"] = voice_settings
    t0 = time.perf_counter()
    ttfb = None
    audio = bytearray()
    with client.stream(
        "POST",
        f"{BASE}/text-to-speech/{voice_id}/stream",
        params={"output_format": f"pcm_{SAMPLE_RATE}"},
        headers=headers(key),
        json=body,
        timeout=30,
    ) as r:
        if r.status_code != 200:
            r.read()
            raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
        for chunk in r.iter_bytes():
            if chunk and ttfb is None:
                ttfb = (time.perf_counter() - t0) * 1000
            audio.extend(chunk)
    total = (time.perf_counter() - t0) * 1000
    if ttfb is None:
        raise RuntimeError("tidak ada audio diterima")
    return ttfb, total, bytes(audio)


def play(audio: bytes) -> None:
    import sounddevice as sd

    with sd.RawOutputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16") as out:
        out.write(audio)


def main() -> None:
    load_dotenv(find_dotenv(usecwd=True))
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["id", "en"], default="id")
    ap.add_argument("--model", default="eleven_flash_v2_5")
    ap.add_argument("--voice-id", default=os.environ.get("ELEVENLABS_VOICE_ID"))
    ap.add_argument("--runs", type=int, default=2, help="ulangan per kalimat")
    ap.add_argument("--play", action="store_true", help="putar audio (butuh portaudio)")
    ap.add_argument("--no-lang-code", action="store_true", help="jangan kirim language_code")
    ap.add_argument("--list-voices", action="store_true")
    ap.add_argument("--stability", type=float, help="0-1, lebih rendah = lebih ekspresif")
    ap.add_argument("--style", type=float, help="0-1, lebih tinggi = lebih ekspresif, bisa menambah latency")
    ap.add_argument("--similarity", type=float, help="0-1")
    ap.add_argument("--speed", type=float, help="kecepatan bicara, mis. 0.9 sampai 1.1")
    args = ap.parse_args()

    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise SystemExit("ELEVENLABS_API_KEY belum diisi di file .env")

    try:
        if args.list_voices:
            for v in list_voices(key):
                print(f"{v['voice_id']}  {v.get('name', '?')}")
            return

        voice_id = args.voice_id
        if not voice_id:
            voices = list_voices(key)
            if not voices:
                raise SystemExit("Tidak ada suara tersedia. Isi ELEVENLABS_VOICE_ID atau --voice-id")
            voice_id = voices[0]["voice_id"]
            print(f"Memakai suara pertama: {voices[0].get('name', '?')} ({voice_id})")

        lang = None if args.no_lang_code else args.lang
        vs: dict = {}
        if args.stability is not None:
            vs["stability"] = args.stability
        if args.style is not None:
            vs["style"] = args.style
        if args.similarity is not None:
            vs["similarity_boost"] = args.similarity
        if args.speed is not None:
            vs["speed"] = args.speed
        ttfbs: list[float] = []
        print(f"Model={args.model} lang={lang} voice_settings={vs or 'bawaan'}\n")
        client = httpx.Client()  # satu koneksi dipakai ulang, seperti di aplikasi nyata
        first_call = True
        for text in SENTENCES[args.lang]:
            for i in range(args.runs):
                ttfb, total, audio = synth(client, key, voice_id, text, args.model, lang, vs)
                warmup = first_call  # hanya pemanggilan paling pertama yang dingin
                first_call = False
                if not warmup:
                    ttfbs.append(ttfb)
                tag = "(pemanasan)" if warmup else ""
                print(f"ttfb={ttfb:6.0f}ms total={total:6.0f}ms {len(text):3d} huruf {tag} {text[:50]}")
                if args.play and i == 0:
                    play(audio)
        if ttfbs:
            print("\n=== Ringkasan TTS (ElevenLabs) ===")
            print(
                f"TTFB  n={len(ttfbs)}  p50={percentile(ttfbs, 50):.0f} ms  "
                f"p95={percentile(ttfbs, 95):.0f} ms"
            )
            print("Catatan: belum termasuk jaringan ke pemutar. Dengarkan juga naturalnya suara.")
    except httpx.HTTPStatusError as e:
        raise SystemExit(f"HTTP {e.response.status_code}: {e.response.text[:300]}")
    except Exception as e:  # noqa: BLE001
        raise SystemExit(f"Gagal: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
