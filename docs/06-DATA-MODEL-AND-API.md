# 06. Data Model dan API

Status: Draft v0.1
Pemilik: Engineering

---

## 1. Entitas Utama (PostgreSQL)

```
users (id = Supabase auth user id, email, name, auth_provider, locale,
       age_confirmed_18 BOOL, trial_used BOOL, created_at, deleted_at)
profiles (user_id PK/FK, field, experience_level, target_roles[], updated_at)

consents (id, user_id, type ENUM[terms, privacy, camera_analysis, transcript_for_training],
          granted BOOL, version, granted_at, revoked_at)

cvs (id, user_id, storage_key, parsed_json JSONB, parser_version, created_at, deleted_at)
job_descriptions (id, user_id, raw_text, source_url, parsed_json JSONB, parser_version, created_at)

interview_sessions (
  id, user_id, cv_id NULL, jd_id,
  type ENUM[screening, behavioral, technical, final],
  level ENUM[junior, mid, senior], language ENUM[id, en],
  persona ENUM[friendly, neutral, tough],
  duration_min, camera_enabled BOOL,
  status ENUM[created, live, ended, evaluating, completed, failed, incomplete],
  started_at, ended_at,
  rubric_version, interviewer_model, evaluator_model, prompt_versions JSONB,
  created_at
)

interview_plans (session_id PK/FK, plan_json JSONB, planner_model, created_at)

turns (
  id, session_id, seq, speaker ENUM[ai, user],
  text, question_id NULL, phase,
  started_at_ms, ended_at_ms,
  stt_words JSONB NULL,          -- timestamp per kata, untuk metrik delivery
  interrupted BOOL
)

delivery_metrics (session_id, question_id, wpm, filler_per_min, long_pauses,
                  answer_duration_s, response_latency_s, details JSONB)

nonverbal_metrics (session_id, question_id, gaze_on_screen_pct, head_motion_score,
                   expression_variability, details JSONB)    -- hanya angka agregat

evaluations (
  id, session_id, status, overall_score, readiness_level,
  hiring_signal ENUM[strong_no, no, yes, strong_yes],
  recap_summary TEXT, strengths JSONB, priorities JSONB, next_practice JSONB,
  evaluator_model, rubric_version, created_at
)

dimension_scores (evaluation_id, dimension, score NUMERIC NULL, weight, evidence JSONB, rationale)
answer_feedback (evaluation_id, question_id, scores JSONB, improvement, better_answer_example, red_flags JSONB)

subscriptions (id, user_id, plan ENUM[basic, pro], status, provider = 'midtrans',
               provider_ref, current_period_end)
usage_quota (user_id, period_month, sessions_used, sessions_limit)   -- untuk pelanggan; trial dicatat di users.trial_used

-- Pipeline ML / anotasi (fase data)
annotation_items (id, source ENUM[synthetic, partner, public, user_optin], payload JSONB, rubric_version)
annotations (id, item_id, annotator_id, scores JSONB, notes, created_at)
annotators (id, name, background, active)
model_versions (id, component, base_model, adapter_uri, eval_report JSONB, status, created_at)
```

Catatan:
- Tidak ada tabel atau kolom untuk audio/video. Audio tidak pernah disimpan.
- `turns.text` (transkrip) disimpan selama akun aktif dan bisa dihapus user (K-20).
- `rubric_version` dan `prompt_versions` disimpan agar skor bisa direproduksi.

---

## 2. REST API versi hackathon (sudah dibangun)

Lingkup K-36: tanpa auth, SQLite di laptop (`IB_DB_PATH`) atau Postgres di Vercel (`IB_DATABASE_URL`, K-43), interview lewat REST. Yang disimpan dan diproses API hanya teks: suara user dikirim browser langsung ke Deepgram (K-44). Interviewer `IB_INTERVIEWER=script` (naskah tetap) atau `gemini` (K-33, naskah jadi cadangan bila Gemini gagal). Evaluator memakai Gemini, dengan aturan (`rules-v2`) sebagai cadangan. Web memakai API ini untuk semua sesi (K-41).

| Method | Path | Fungsi | Error |
|---|---|---|---|
| GET | /health | Status server | |
| GET | /voice | Layanan suara yang aktif: `listen`, `speak` | |
| POST | /sessions | Buat sesi (screening atau behavioral). 201 + header Location | 422 isian tidak valid atau tipe belum tersedia |
| GET | /sessions/{id} | Detail sesi | 404 |
| POST | /sessions/{id}/start | Sapaan pembuka Gembul, status live | 409 bila sudah dimulai |
| POST | /sessions/{id}/answer | Jawaban user (`text`, `input_mode`, `duration_ms`), balasan AI, `done` | 409 bila belum live, 422 teks kosong atau lebih dari 4000 karakter |
| POST | /sessions/{id}/listen | Alamat WebSocket Deepgram dan token sekali jalan (30 detik) | 409 bila tidak live, 503 bila suara mati atau batas harian tercapai |
| GET | /sessions/{id}/turns/{seq}/speech | Suara satu giliran AI (mp3 base64) dan waktu tiap kata | 404 bila bukan giliran AI, 409, 503 |
| POST | /sessions/{id}/end | Akhiri lebih awal, laporan dibuat | 409 bila sudah selesai |
| GET | /sessions/{id}/transcript | Semua giliran | 404 |
| GET | /sessions/{id}/report | Laporan skor | 409 bila sesi belum selesai |
| DELETE | /sessions/{id} | Hapus sesi, transkrip, laporan | 404 |

Kontrak respons: `qa/e2e-selenium/src/test/resources/schemas/`. Tes: `services/api/tests` (pytest) dan `qa/e2e-selenium/.../api` (REST Assured).

## 3. REST API target (FastAPI)

Prefix: `/api/v1`. Auth: bearer token (JWT dari penyedia auth).

### Auth & Akun
| Method | Path | Fungsi |
|---|---|---|
| GET | /me | Profil user |
| PATCH | /me | Ubah profil |
| GET | /me/consents | Daftar consent |
| PUT | /me/consents/{type} | Beri / cabut consent |
| DELETE | /me | Hapus akun + semua data (hard delete terjadwal, lihat 07) |
| GET | /me/export | Unduh data pribadi (P1) |

### CV & JD
| Method | Path | Fungsi |
|---|---|---|
| POST | /cvs | Upload PDF (multipart), memicu parsing |
| GET | /cvs/{id} | Hasil parsing |
| DELETE | /cvs/{id} | Hapus CV |
| POST | /job-descriptions | Kirim teks JD (atau URL di P1), memicu parsing |
| GET | /job-descriptions/{id} | Hasil parsing |

### Sesi
| Method | Path | Fungsi |
|---|---|---|
| POST | /sessions | Buat sesi (cek kuota, buat plan). Response: session_id, ringkasan plan untuk dikonfirmasi |
| POST | /sessions/{id}/start | Mulai sesi. Response: LiveKit URL + token |
| POST | /sessions/{id}/end | Akhiri sesi lebih awal |
| GET | /sessions | Riwayat |
| GET | /sessions/{id} | Detail + status |
| GET | /sessions/{id}/transcript | Transkrip |
| GET | /sessions/{id}/report | Laporan evaluasi |
| GET | /sessions/{id}/events | SSE: status evaluasi (evaluating, completed) |
| DELETE | /sessions/{id} | Hapus sesi beserta transkrip dan laporan |

### Progres & Billing
| Method | Path | Fungsi |
|---|---|---|
| GET | /progress | Skor per dimensi dari waktu ke waktu |
| GET | /quota | Sisa kuota bulan ini |
| POST | /billing/checkout | Buat transaksi langganan (P1) |
| POST | /billing/webhook | Webhook Midtrans, verifikasi signature (P1) |

---

## 4. Pesan Realtime (LiveKit data channel)

Agent ke browser:
| Event | Payload |
|---|---|
| `agent.state` | `{state: "listening" | "thinking" | "speaking"}` |
| `transcript.partial` | `{speaker, text}` (untuk subtitle, P1) |
| `transcript.final` | `{turn_id, speaker, text}` |
| `session.phase` | `{phase, remaining_s}` |
| `session.ended` | `{reason: "completed" | "user_ended" | "timeout" | "error"}` |

Browser ke agent:
| Event | Payload |
|---|---|
| `user.repeat_request` | `{}` (minta ulangi pertanyaan) |
| `user.end` | `{}` |
| `nonverbal.metrics` | `{question_id, gaze_on_screen_pct, head_motion_score, expression_variability}` per jawaban |
