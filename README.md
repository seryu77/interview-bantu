# InterviewBantu

Web app untuk latihan wawancara kerja lewat **percakapan suara langsung dengan AI interviewer**, lalu mendapat penilaian berdasarkan matriks HR terstruktur.

Status: versi hackathon. Interview Bahasa Inggris berjalan dari wizard sampai laporan. Jawaban lisan dikenali Deepgram (campuran Indonesia dan Inggris) dan Gembul bersuara lewat ElevenLabs. Tanpa kunci vendor, dipakai suara bawaan browser.

## Dokumen

| # | Dokumen | Isi |
|---|---|---|
| 01 | [PRD](docs/01-PRD.md) | Masalah, tujuan, persona, fitur, user stories, metrik |
| 02 | [System Design](docs/02-SYSTEM-DESIGN.md) | Arsitektur, komponen, latency budget, biaya, deployment |
| 03 | [AI / ML Architecture](docs/03-AI-ARCHITECTURE.md) | Interviewer, evaluator, data pipeline, fine-tuning, evaluasi model |
| 04 | [Scoring Rubric](docs/04-SCORING-RUBRIC.md) | Matriks penilaian HR, skala, bobot, rumus skor |
| 05 | [Interview Types](docs/05-INTERVIEW-TYPES.md) | Alur dan bank pertanyaan per tipe interview |
| 06 | [Data Model & API](docs/06-DATA-MODEL-AND-API.md) | Skema database, REST API, event realtime |
| 07 | [Privacy & Security](docs/07-PRIVACY-SECURITY.md) | UU PDP, consent, retensi, keamanan AI |
| 08 | [Roadmap](docs/08-ROADMAP.md) | Fase dan exit criteria |
| 09 | [Decisions & Open Questions](docs/09-DECISIONS-AND-OPEN-QUESTIONS.md) | Keputusan yang sudah diambil dan yang masih terbuka |

## Stack Saat Ini

- Frontend: React, TypeScript, Vite, Tailwind
- Backend: FastAPI dengan SQLite di laptop dan Postgres di Vercel (K-43), satu-satunya sumber alur interview dan penilaian (K-41)
- AI: Gemini untuk interviewer, rencana dari lowongan, dan evaluator. Tanpa kunci API semuanya tetap jalan dengan naskah dan aturan
- Suara: Deepgram Flux dan ElevenLabs (K-44, K-45), dengan suara browser sebagai cadangan
- Deploy demo: Vercel, dua layanan di `vercel.json` (K-42). Isi `IB_DATABASE_URL` di Vercel dengan alamat Transaction pooler Supabase

Target jangka panjang (LiveKit, PostgreSQL, model fine-tune) ada di [System Design](docs/02-SYSTEM-DESIGN.md).

## Struktur Repo

```
apps/web/              React + Vite + Tailwind
services/api/          FastAPI
services/voice-agent/  Skrip uji latensi suara, belum menjadi server
services/evaluator/    Evaluator dan penyusun laporan, dipakai API sebagai library
packages/rubric/       Rubrik versioned (YAML)
design/                Draf desain dan ruang 3D (Blender)
qa/e2e-selenium/       Tes browser dan API (Java)
ml/                    Data, training, evals
infra/                 docker compose lokal
docs/                  PRD, System Design, dll
```

## Menjalankan Lokal

Prasyarat: Node 22 ke atas, pnpm, dan uv.

```bash
pnpm install
uv sync --all-packages
pnpm dev:api    # terminal 1, http://127.0.0.1:8000/docs
pnpm dev:web    # terminal 2, http://localhost:5173
```

Web butuh server API menyala. Untuk memakai Gemini, salin `.env.example` ke `.env`, lalu isi `GEMINI_API_KEY` dan `IB_INTERVIEWER=gemini`. Untuk suara, isi `IB_VOICE=cloud`, `DEEPGRAM_API_KEY` (izin Member), `ELEVENLABS_API_KEY`, dan `ELEVENLABS_VOICE_ID`.

Cek kualitas: `pnpm typecheck`, `pnpm test:py`, `pnpm lint:py`, `pnpm rubric:check`.

Tes otomatis Java (detail di `qa/e2e-selenium/README.md`): `pnpm test:e2e` untuk tes browser (butuh `pnpm dev:web` dan `pnpm qa:api-server`), `pnpm test:api` untuk tes API (butuh `pnpm qa:api-server`).
