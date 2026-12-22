# InterviewBantu

Web app untuk latihan wawancara kerja lewat **percakapan suara langsung dengan AI interviewer**, lalu mendapat penilaian berdasarkan matriks HR terstruktur.

Status: tahap perencanaan (belum ada kode).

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

## Ringkasan Stack (usulan)

- Frontend: React + TypeScript + Vite, Tailwind + shadcn/ui
- Backend: Python FastAPI
- Realtime voice: LiveKit + LiveKit Agents (STT > LLM > TTS)
- Database: PostgreSQL, Redis
- AI: LLM API untuk interviewer live, model open-weight fine-tune (QLoRA) untuk evaluator di serverless GPU
- Kamera: MediaPipe di browser (video tidak dikirim ke server)

## Struktur Repo

```
apps/web/              React + Vite + Tailwind
services/api/          FastAPI
services/voice-agent/  LiveKit Agents worker (kosong, diisi di Fase 0)
services/evaluator/    Evaluator + report writer (rubrik loader sudah ada)
packages/rubric/       Rubrik versioned (YAML)
ml/                    Data, training, evals
infra/                 docker compose lokal
docs/                  PRD, System Design, dll
```

## Menjalankan Lokal

Prasyarat: Node 22 ke atas, pnpm, uv, Docker. Supabase CLI dijalankan lewat `pnpm supabase ...` (tanpa install global).

```bash
cp .env.example .env
pnpm install
uv sync --all-packages
pnpm infra:up
pnpm supabase init && pnpm supabase start
pnpm dev:api    # terminal 1, http://127.0.0.1:8000/docs
pnpm dev:web    # terminal 2, http://localhost:5173
```

Cek kualitas: `pnpm typecheck`, `pnpm test:py`, `pnpm lint:py`, `pnpm rubric:check`.

Tes otomatis Java (detail di `qa/e2e-selenium/README.md`): `pnpm test:e2e` untuk tes browser (butuh `pnpm dev:web`), `pnpm test:api` untuk tes API (butuh `pnpm qa:api-server`).
