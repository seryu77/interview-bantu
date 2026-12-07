# voice-agent

Worker suara InterviewBantu. Saat ini berisi **spike latency Fase 0** berbasis terminal (teks).

## Spike v0

- Mengukur dengan LLM nyata: time-to-first-token dan waktu kalimat pertama (Gemini).
- Endpointing, STT, TTS masih nilai ASUMSI dari argumen CLI sampai vendor dipilih (D-03).
- Mode `fake` berjalan tanpa API key. Mode `gemini` butuh `GEMINI_API_KEY` di `.env`.

```bash
pnpm spike:voice --provider fake
pnpm spike:voice --provider gemini --lang id
pnpm spike:voice --list-models
```

Jika token pertama lambat, coba `GEMINI_THINKING_BUDGET=0` di `.env` (tidak semua model menerimanya).

Berikutnya: adapter STT dan TTS nyata, mikrofon/speaker, lalu LiveKit. Lihat docs/08-ROADMAP.md Fase 0.

## Tes STT (Deepgram, mikrofon)

Butuh `DEEPGRAM_API_KEY` di `.env` dan paket sistem `portaudio` (Arch: `sudo pacman -S portaudio`).

```bash
pnpm spike:stt --lang id --seconds 30
```

Mengukur lag hasil transkripsi terhadap akhir audio. Gunakan headset kalau nanti dipadukan dengan suara AI, supaya tidak ada gema.

## Tes TTS (ElevenLabs)

```bash
pnpm spike:tts --list-voices
pnpm spike:tts --runs 3 --play
```

Mengukur time-to-first-byte audio. Kalau API menolak `language_code`, tambahkan `--no-lang-code`.

Opsi ekspresivitas TTS: `--stability 0.3 --style 0.3 --speed 1.0`, ganti model dengan `--model eleven_multilingual_v2`.
