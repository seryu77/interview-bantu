# 02. System Design: InterviewBantu

Status: Draft v0.1
Pemilik: Engineering

---

## 1. Keputusan Arsitektur Utama

| Keputusan | Pilihan | Alasan |
|---|---|---|
| Platform | Web app (React), responsif | Keputusan user |
| Arsitektur suara | Pipeline STT > LLM > TTS (bukan speech-to-speech) | Keputusan user. Transkrip jelas untuk penilaian, tiap komponen bisa diganti |
| Strategi AI | Hybrid: interviewer live via LLM API, evaluator = model open-weight hasil fine-tune di serverless GPU | Keputusan user (budget di bawah USD 200/bulan) |
| Backend | **Python (FastAPI)** | Rekomendasi: ekosistem voice agent, ML, dan fine-tuning semuanya Python. Satu bahasa untuk API, voice worker, dan evaluator |
| Transport audio | **WebRTC via LiveKit** (open source, self-host) + LiveKit Agents (Python) | VAD, turn detection, barge-in, dan reconnection sudah tersedia. Alternatif: WebSocket mentah (lebih murah, tapi semua itu harus dibangun sendiri) |
| Auth | Supabase Auth (K-23) | Email + Google login, JWT diverifikasi oleh FastAPI |
| Database | PostgreSQL, rekomendasi di project Supabase yang sama (R-03) | Relasional, JSONB untuk hasil evaluasi |
| Payment | Midtrans (K-27) | Langganan Basic dan Pro |
| LLM | Gemini untuk semua peran (K-33): kelas Flash-Lite/Flash untuk interviewer, kelas terbesar untuk evaluator sementara | Lihat 03-AI-ARCHITECTURE.md. Tier berbayar wajib sebelum user nyata |
| Queue | Redis + worker (arq atau Celery) | Evaluasi pasca-sesi berjalan async |
| Analisis kamera | Di browser (MediaPipe Tasks Web) | Video tidak pernah meninggalkan perangkat user |

Semua pilihan vendor bertanda "rekomendasi" di dokumen ini masih bisa diubah. Daftar keputusan yang perlu konfirmasi ada di 09-DECISIONS-AND-OPEN-QUESTIONS.md.

---

## 2. Diagram Komponen

```
                         +-----------------------------+
                         |   Browser (React + Vite)    |
                         |  - UI setup, sesi, laporan  |
                         |  - LiveKit client (WebRTC)  |
                         |  - MediaPipe (kamera, lokal)|
                         +------+---------------+------+
                                |               |
                     HTTPS/REST |               | WebRTC (audio) + data channel
                                v               v
+---------------------+   +-----------+   +---------------------------+
| Object storage (CV) |<--| API       |   | LiveKit Server (SFU)      |
+---------------------+   | (FastAPI) |   +-------------+-------------+
                          +--+-----+--+                 |
                             |     |                    v
                   +---------+     |      +---------------------------+
                   v               |      | Voice Agent Worker (Python|
           +--------------+        |      | LiveKit Agents)           |
           | PostgreSQL   |<-------+------| - VAD + turn detection    |
           +--------------+        |      | - STT streaming (vendor)  |
                   ^               |      | - Interview Orchestrator  |
                   |               |      | - LLM interviewer (API)   |
           +--------------+        |      | - TTS streaming (vendor)  |
           | Redis (queue,|<-------+------| - Delivery metrics        |
           | session state)       |      +---------------------------+
           +------+-------+        |
                  |                |
                  v                |
         +-------------------+     |
         | Evaluation Worker |-----+
         | - susun bukti     |
         | - panggil evaluator ---> Serverless GPU (vLLM, model fine-tune)
         | - fallback API    ---> LLM API (evaluator sementara)
         | - tulis laporan   |
         +-------------------+
```

---

## 3. Komponen

### 3.1 Frontend (React)
- Stack: React + TypeScript + Vite, Tailwind CSS + shadcn/ui, TanStack Query (data server), Zustand (state sesi), React Router.
- Audio: LiveKit client SDK untuk mikrofon dan playback. Echo cancellation dan noise suppression browser diaktifkan.
- Kamera (opsional): MediaPipe Face Landmarker dan Pose Landmarker di Web Worker. Hitung metrik per detik (arah pandangan, gerakan kepala, variasi ekspresi), kirim agregat per jawaban lewat data channel. Frame video tidak dikirim.
- Halaman: Landing, Auth, Dashboard (riwayat + progres), Setup Sesi (JD, CV, tipe, level, bahasa, persona), Device Check, Ruang Interview, Laporan, Pengaturan & Privasi, Billing.

### 3.2 API Service (FastAPI)
Tanggung jawab: auth, profil, upload dan parsing CV, JD, pembuatan sesi, token LiveKit, laporan, riwayat, kuota, billing webhook, hapus data.
- Parsing CV: ekstrak teks PDF lalu LLM mengubahnya menjadi JSON profil terstruktur.
- Parsing JD: LLM mengekstrak role, seniority, requirement wajib, requirement nilai tambah, dan kompetensi.
- Membuat **Interview Plan** sebelum sesi (lihat 03-AI-ARCHITECTURE.md bagian 3).

### 3.3 Voice Agent Worker (LiveKit Agents, Python)
Satu proses agent per sesi aktif.
1. **VAD** (contoh: Silero) mendeteksi suara user.
2. **Turn detection**: gabungan jeda diam + model end-of-turn agar user yang sedang berpikir tidak dipotong. Ambang jeda awal 700-900 ms, dikalibrasi.
3. **STT streaming** dengan timestamp per kata (untuk metrik delivery).
4. **Interview Orchestrator** (state machine, lihat 3.4).
5. **LLM interviewer** dengan streaming token.
6. **TTS streaming**: kalimat pertama dikirim ke TTS segera setelah selesai, tidak menunggu seluruh jawaban LLM.
7. **Barge-in**: jika VAD mendeteksi user bicara saat TTS berjalan, playback berhenti dan konteks LLM dicatat bahwa AI terpotong.
8. Setiap giliran (turn) ditulis ke Redis lalu di-flush ke Postgres.

### 3.4 Interview Orchestrator
State machine deterministik yang membungkus LLM, supaya durasi dan cakupan terkendali:

```
INTRO -> WARMUP -> CORE_QUESTIONS (loop: ASK -> LISTEN -> [FOLLOW_UP]*) -> CANDIDATE_QUESTIONS -> CLOSING -> END
```

- Orchestrator memegang interview plan, daftar kompetensi yang belum tercakup, dan sisa waktu.
- Pada setiap giliran, orchestrator memberi LLM instruksi ringkas: fase sekarang, pertanyaan berikutnya yang disarankan, sisa waktu, batas follow-up (maksimal 2 per pertanyaan).
- Peringatan waktu dikirim sebagai instruksi sistem di tengah percakapan, misalnya "Sisa 3 menit, mulai fase pertanyaan kandidat."
- Batas keras: jika durasi habis, orchestrator memaksa CLOSING.

### 3.5 Evaluation Worker
Dipicu event `session.ended`.
1. Ambil transkrip, plan, metrik delivery, metrik non-verbal.
2. Segmentasi transkrip jadi pasangan pertanyaan-jawaban (termasuk follow-up).
3. Hitung metrik delivery deterministik (filler, WPM, durasi, jeda).
4. Panggil **evaluator** per pasangan Q&A (paralel) lalu agregasi (rumus di 04-SCORING-RUBRIC.md bagian 5).
5. Validasi: setiap kutipan bukti harus ada di transkrip (string match ternormalisasi). Jika gagal, ulangi atau tandai.
6. Panggil **coach/report writer** untuk recap summary, feedback per jawaban, contoh jawaban lebih baik.
7. Simpan laporan, kirim notifikasi ke frontend (polling atau Server-Sent Events).

### 3.6 Model Serving
- **Interviewer**: LLM API (rekomendasi di 03-AI-ARCHITECTURE.md bagian 2).
- **Evaluator fine-tune**: vLLM di serverless GPU (contoh: Modal atau RunPod Serverless). Scale to zero saat tidak ada sesi. Cold start 10-60 detik dapat diterima karena laporan async.
- **Fallback**: jika serverless GPU gagal atau model fine-tune belum lolos gate, evaluator memakai LLM API.

---

## 4. Alur Data Satu Sesi

1. Frontend `POST /sessions` (jd_id, cv_id, type, level, language, persona, camera_enabled).
2. API cek kuota, buat Interview Plan, simpan, kembalikan `session_id` + token LiveKit.
3. Frontend join room LiveKit. Agent worker otomatis join ke room yang sama.
4. Loop percakapan (realtime). Turn disimpan bertahap.
5. User klik "akhiri" atau waktu habis, agent mengirim `session.ended` ke queue.
6. Evaluation worker membuat laporan (target p90 di bawah 2 menit).
7. Frontend menampilkan laporan.
8. Audio tidak pernah ditulis ke disk. Buffer audio dibuang setelah STT.

---

## 5. Anggaran Latency (target p50)

| Tahap | Target |
|---|---|
| Deteksi akhir giliran (endpointing) | 500-800 ms |
| STT final | 100-300 ms |
| LLM time-to-first-token | 300-600 ms |
| TTS first audio chunk | 100-300 ms |
| Jaringan (dua arah) | 100-200 ms |
| **Total (user selesai bicara sampai AI terdengar)** | **sekitar 1,2-2,0 detik** |

Teknik penurunan latency: streaming di semua tahap, prompt caching untuk system prompt + plan, model interviewer kecil, region server dekat user (Singapura/Jakarta), filler akustik pendek ("Oke,") hanya jika TTFT lambat (P1, perlu diuji agar tidak terdengar palsu).

---

## 6. Skalabilitas

- Voice agent worker stateless per sesi, bisa ditambah horizontal. Satu VPS kecil kira-kira cukup untuk belasan sesi paralel karena STT/LLM/TTS ada di vendor (angka pasti perlu load test).
- Evaluator scale-to-zero di serverless GPU.
- Postgres tunggal cukup untuk fase awal.

---

## 7. Keandalan

- Reconnect WebRTC otomatis (LiveKit). Jika putus lebih dari 30 detik, sesi dijeda. Lebih dari 3 menit, sesi diakhiri dan dinilai sebagian (ditandai "sesi tidak lengkap").
- Retry dengan backoff untuk vendor STT/TTS/LLM. Vendor cadangan dikonfigurasi lewat interface adapter (P1).
- Evaluasi idempotent per `session_id`.

---

## 8. Observability

- Error tracking: Sentry (frontend + backend).
- LLM tracing: Langfuse (bisa self-host) untuk prompt, latency, biaya per sesi.
- Metrik: latency per tahap (endpointing, STT, TTFT, TTS), sesi gagal, biaya per sesi, durasi sesi.
- Log transkrip hanya disimpan sesuai kebijakan privasi (07-PRIVACY-SECURITY.md).

---

## 9. Estimasi Biaya

Semua angka adalah **perkiraan kasar** dan harus diverifikasi di halaman harga vendor sebelum diputuskan.

### 9.1 Biaya tetap bulanan (perkiraan)
| Item | Perkiraan |
|---|---|
| VPS untuk API + LiveKit + agent worker + Redis | USD 20-50 |
| Postgres managed (atau di VPS yang sama) | USD 0-25 |
| Frontend hosting (Vercel / Cloudflare Pages) | USD 0 |
| Object storage CV | di bawah USD 5 |
| Domain, email transaksional | di bawah USD 10 |
| **Total tetap** | **sekitar USD 30-90** |

### 9.2 Biaya variabel per sesi 20 menit (rumus + perkiraan)
| Komponen | Rumus | Catatan |
|---|---|---|
| STT | menit audio user (sekitar 10-12 menit) x tarif per menit | Cek harga Deepgram/Soniox/Google untuk Bahasa Indonesia |
| TTS | karakter yang diucapkan AI (sekitar 8.000-15.000) x tarif per karakter | Sumber pihak ketiga menyebut tarif sekitar USD 10-15 per 1 juta karakter untuk beberapa vendor (belum diverifikasi) |
| LLM interviewer | sekitar 20-30 giliran x (input dengan cache + output pendek) | Harga Gemini tier berbayar belum diverifikasi, dihitung setelah spike (lihat 03-AI-ARCHITECTURE.md bagian 9) |
| Evaluator | Fase awal via API, lalu serverless GPU per detik | Lihat 03-AI-ARCHITECTURE.md bagian 9 |

Kesimpulan sementara: dengan budget di bawah USD 200/bulan, kapasitas realistis fase awal adalah ratusan sesi per bulan, bukan ribuan. Karena kuota gratis hanya 1 sesi trial per akun (K-24), biaya per user baru terkendali. Tetap perlu proteksi penyalahgunaan trial (verifikasi email, rate limit per perangkat/IP).

---

## 10. Deployment

- Lingkungan: `local` (docker compose), `staging`, `production`.
- Container: Docker untuk API, agent worker, evaluation worker. Satu VPS dengan docker compose untuk fase awal.
- CI/CD: GitHub Actions (lint, test, build image, deploy).
- Region: Asia Tenggara (Singapura/Jakarta) untuk latency.
- Secrets: environment variable via secret manager penyedia hosting, tidak di repo.

---

## 11. Struktur Repo (usulan)

```
interview-bantu/
  apps/
    web/                 React + Vite
  services/
    api/                 FastAPI
    voice-agent/         LiveKit Agents worker
    evaluator/           evaluation worker + prompt + schema
  ml/
    data/                pipeline data sintetis, anotasi, split
    training/            QLoRA / SFT config
    evals/               eval set + skrip metrik
  packages/
    rubric/              definisi rubrik versioned (YAML/JSON), dipakai bersama
  infra/                 docker compose, deploy
  docs/
```

Rubrik disimpan sebagai data versioned (`packages/rubric`) supaya evaluator, frontend, dan pipeline anotasi memakai definisi yang sama persis.
