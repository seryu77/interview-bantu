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
