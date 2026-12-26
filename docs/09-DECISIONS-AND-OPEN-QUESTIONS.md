# 09. Keputusan dan Pertanyaan Terbuka

Dokumen ini mencatat apa yang sudah diputuskan oleh pemilik produk, dan apa yang masih harus diputuskan. Tidak ada keputusan di daftar "terbuka" yang boleh diasumsikan saat implementasi.

---

## 1. Keputusan yang Sudah Diambil

### 1.1 Putaran 1 (2026-12-04)

| ID | Topik | Keputusan |
|---|---|---|
| K-01 | Nama produk | InterviewBantu |
| K-02 | Target user | Fresh graduate / mahasiswa, dan profesional yang pindah kerja (B2C) |
| K-03 | Bahasa | Indonesia + Inggris, dipilih per sesi |
| K-04 | Tipe interview MVP | HR/Screening, Behavioral (STAR), Technical lisan, User/Final |
| K-05 | Cakupan role | Bebas, dari input job description |
| K-06 | Platform | Web app (React) saja |
| K-07 | Arsitektur suara | Pipeline STT > LLM > TTS |
| K-08 | Strategi AI | Hybrid: evaluator fine-tune (async, serverless GPU), interviewer live via LLM API dulu |
| K-09 | Sumber data training | Sintetis, transkrip HR mitra, dataset publik, anotasi manual HR |
| K-10 | Yang dinilai | Konten, delivery (cara bicara), video/bahasa tubuh, dan CV dipakai untuk personalisasi |
| K-11 | Persona | Bisa dipilih user (Ramah / Netral / Tegas) |
| K-12 | Waktu feedback | Di akhir sesi saja |
| K-13 | Timeline | Tidak ada deadline, fokus kualitas |
| K-14 | Rekaman | Audio/video tidak disimpan, ada recap summary |
| K-15 | Durasi sesi | Mengikuti tipe interview |
| K-16 | Budget infrastruktur | Di bawah USD 200/bulan di fase awal |
| K-17 | Monetisasi | Freemium + langganan |
| K-18 | Rubrik | Disusun dari riset publik, divalidasi HR mitra nanti |
| K-19 | Mitra HR | Belum ada, akan dicari |

### 1.2 Putaran 2 (2026-12-04)

| ID | Topik | Keputusan | Dulu |
|---|---|---|---|
| K-20 | Transkrip teks | Disimpan selama akun aktif. User bisa menghapus per sesi atau seluruh akun | D-01 |
| K-21 | Model interviewer live | Claude Haiku 5.5 (`claude-haiku-5-5`). **Digantikan oleh K-33** | D-02 |
| K-22 | Model evaluator sementara, planner, parser, coach, dan data sintetis | Claude Opus 5.5 (`claude-opus-5-5`). **Digantikan oleh K-33** | D-02 |
| K-23 | Auth | Supabase Auth | D-04 |
| K-24 | Kuota gratis | Hanya 1 sesi trial per akun (seumur akun, bukan per bulan) | D-05 |
| K-25 | Paket berbayar | 2 paket: Basic dan Pro (harga Rupiah ditentukan setelah riset pasar) | D-05 |
| K-26 | Mitra HR | Mulai dengan 1-2 HR, ditambah nanti | D-06 |
| K-27 | Payment gateway | Midtrans | D-07 |
| K-28 | Usia minimum | 18 tahun ke atas | D-08 |
| K-29 | Gaya visual | Muda dan playful (warna cerah, ramah untuk fresh graduate). **Digantikan K-40** | D-09 |
| K-30 | Identitas perusahaan di sesi | Netral: interviewer menyebut "perusahaan yang Anda lamar", tidak mengarang fakta perusahaan nyata | D-10 |
| K-31 | Subtitle live | Default mati, user bisa menyalakan | D-11 |

### 1.3 Putaran 3 (2026-12-07)

| ID | Topik | Keputusan |
|---|---|---|
| K-32 | LLM untuk spike dan pengembangan | Gemini tier gratis selama fase uji, karena butuh yang gratis. Hanya data tiruan |
| K-33 | LLM produksi | Gemini penuh untuk semua peran (interviewer, parser, planner, coach, evaluator sementara, data sintetis). Tidak memakai Claude. Menggantikan K-21 dan K-22. Syarat: tier berbayar sebelum user nyata |
| K-34 | Suara interviewer (TTS ElevenLabs, fase uji, Bahasa Inggris) | Bella (`hpp4J3VqNfWAUOO0d1Us`) untuk interview biasa (HR/Screening, Behavioral, Technical). Brian (`nPczCjzI2devNBz1zQrb`) untuk User/Final interview. Suara bawaan ElevenLabs berbahasa Inggris, suara Indonesia belum diputuskan |
| K-35 | Bahasa di fase uji Fase 0 | Fokus Bahasa Inggris dulu. Bahasa Indonesia ditunda karena suara TTS Indonesia terdengar kaku (suara bawaan ElevenLabs berbahasa Inggris asli). Bahasa Indonesia tetap target produk (K-03), jadi D-15 wajib dikembalikan ke meja |
| K-36 | Hackathon (video demo + submission, deadline sekitar 8 Februari 2027) | Lingkup dipotong: 2 tipe interview (HR/Screening dan Behavioral), 2 persona (Ramah dan Tegas), interview Bahasa Inggris saja, tanpa Midtrans, tanpa analisis video, tanpa upload CV (JD ditempel sebagai teks). Transport suara memakai WebSocket langsung browser ke FastAPI, LiveKit ditunda. Supabase hanya untuk transkrip dan laporan, auth boleh dilewati untuk demo. Tim 2 orang: satu memegang produk, satu memegang training model. Fitur dibekukan 29 Januari 2027. Menggeser K-13 (tidak ada deadline) |
| K-37 | Tampilan web dan QA (2026-12-21) | Fase 1: web dengan avatar interviewer animasi (SVG, gerak mulut mengikuti ucapan, GSAP dan Motion), tata letak seperti interview online. Fase 2: tes end-to-end Selenium + JUnit (Java) di `qa/e2e-selenium`, termasuk penjelajah "pengguna awam" yang mengklik semua tombol. Proyek QA juga dipakai sebagai portofolio magang |
| K-38 | Maskot (2026-12-21) | Gembul: kucing oren putih gendut bergaya figur koleksi, ekspresi netral untuk cowok dan cewek. Peran: interviewer berjas di ruang interview (persona Ramah: jas navy, Tegas: jas abu arang dan kacamata) sekaligus teman latihan di halaman lain. Avatar manusia Bella dan Brian tidak dipakai lagi di UI. Suara TTS tetap mengikuti K-34 sampai ada pilihan suara baru untuk Gembul. Hero landing memakai Gembul, bukan tampilan video call. Lembar karakter di `design/mascot/gembul/` (6 ekspresi, 4 pose, 6 pose interviewer berjas, 3 ikon). Render 3D asli menyusul, lembar ini jadi acuan |
| K-39 | Tes API (2026-12-22) | Tes API backend memakai REST Assured (Java) di proyek QA yang sama dengan Selenium (`qa/`), dijalankan lewat Maven. Pytest tetap dipakai untuk unit dan integrasi di dalam service Python. Tes API ditulis bersamaan dengan endpoint Fase 3 dan 4 (sesi, WebSocket suara, evaluator, laporan). |
| K-40 | Arah desain baru (2026-12-22) | Profesional dan elegan, menggantikan K-29. Hero landing adalah ruang interview 3D dari sudut pandang kandidat: pintu tersorot lampu selama aset dimuat, pintu terbuka, kamera masuk dan duduk, lalu kursi HR berputar dan Gembul terlihat. Film dirender lebih dulu (Blender Cycles, sumber di `design/hero-3d`), jadi pengunjung hanya memutar video. Pembuka diputar sekali per tab, bisa dilewati, dan tidak diputar untuk pengguna reduced motion atau penghemat data. Gembul hanya berperan sebagai interviewer AI: di kursi HR pada hero, di wizard, dan di ruang interview. Perannya sebagai teman latihan di halaman lain (K-38) dihapus, dan avatar SVG (K-37) diganti render 3D |
| K-41 | Alur interview dan penilaian (2026-12-22) | API menjadi satu-satunya sumber. Salinan naskah dan penilaian di web sudah dihapus (2026-12-26), jadi web butuh server API. Evaluator memakai Gemini, dengan penilai berbasis aturan sebagai cadangan. Fitur yang dipilih: laporan berbukti, rencana dari lowongan, dan pewarnaan STAR |
| K-42 | Deploy demo di Vercel | Satu proyek dengan dua layanan: `web` (publik, `/`) dan `api` (publik, `/api/`), tanpa binding. Evaluator tetap library di dalam `api`, voice-agent belum di-deploy. SQLite di `/tmp` hanya sementara, belum untuk user nyata | R-04 |
| K-43 | Penyimpanan API | Postgres di Supabase untuk Vercel (`IB_DATABASE_URL`, Transaction pooler), SQLite tetap untuk laptop dan tes. Tabel ada di skema `interviewbantu` yang tidak dibuka Data API Supabase, ditambah RLS tanpa policy. Hanya teks yang disimpan | R-03 |
| K-44 | Pengenal suara (2026-12-26, menjawab D-03) | Deepgram Flux multibahasa, versi dikunci ke `flux-general-multi-v1.5`, dengan petunjuk bahasa Indonesia dan Inggris serta daftar istilah dari posisi dan lowongan. Uji 6 kalimat campuran dengan suara sintetis: salah 7% kata, dibanding 46% pada model yang dikunci ke Bahasa Inggris. Belum diuji dengan rekaman orang sungguhan. Browser mengirim suara langsung ke Deepgram memakai token sekali jalan dan `mip_opt_out=true`. Web Speech API jadi cadangan | R-04 |
| K-45 | Suara interviewer (2026-12-26, menjawab D-03) | ElevenLabs `eleven_v4_turbo`, paket Starter. Semua suara bawaan ElevenLabs, termasuk Bella dan Brian (K-34), berhenti 31 Desember 2026. Penggantinya dipilih user dari Voice Library, lalu diisi di `ELEVENLABS_VOICE_ID`. Satu suara untuk semua tipe interview, karena tampilannya selalu Gembul (K-38). Suara browser jadi cadangan |
| K-46 | Follow-up (2026-12-26) | Interviewer membaca jawaban per bagian (hasil, peran pribadi, situasi) dan menanyakan bagian yang belum disebut. "Diskusi sama tim" dihitung sebagai tindakan, bukan hasil. Paling banyak 2 per pertanyaan dan 5 per sesi, tidak pernah tentang bagian yang sama, dan tidak mendesak kandidat yang memang tidak punya contohnya. Jawaban campuran Indonesia dan Inggris diterima, interviewer tetap berbahasa Inggris (K-35) |
| K-47 | Gemini di situs demo (2026-12-26) | Tier gratis, hanya dengan jawaban tiruan untuk merekam demo. User nyata tetap menunggu tier berbayar (D-14) |

## 2. Rekomendasi yang Masih Perlu Dikonfirmasi

| ID | Topik | Rekomendasi | Alasan |
|---|---|---|---|
| R-01 | Backend | Python (FastAPI) | Ekosistem voice + ML dalam satu bahasa |
| R-02 | Transport realtime | LiveKit (self-host) + LiveKit Agents | VAD, turn detection, barge-in, reconnect sudah ada |
| R-03 | Database dan storage | PostgreSQL + Storage di project Supabase yang sama dengan Auth | Satu vendor, ada tier gratis, mengurangi biaya tetap |
| R-04 | Hosting | VPS di Asia Tenggara + Vercel/Cloudflare untuk frontend + serverless GPU (Modal/RunPod) | Masuk budget |

## 3. Pertanyaan Terbuka

| ID | Pertanyaan | Kapan diputuskan |
|---|---|---|
| D-12 | Harga Basic dan Pro dalam Rupiah, serta isi tiap paket (jumlah sesi, fitur) | Sebelum Fase 4, setelah riset pasar dan data biaya per sesi dari Fase 0-1 |
| D-14 | Model Gemini spesifik per peran (interviewer, evaluator) dan verifikasi syarat data tier berbayar (tidak dipakai untuk training/review). Harga tier berbayar juga perlu diverifikasi karena biaya per sesi belum dihitung ulang | Interviewer: setelah ukur latency di spike. Evaluator: dengan eval set. Syarat data dan harga: sebelum closed beta (Fase 3) |
| D-15 | **DITUNDA, WAJIB DIINGATKAN KE USER.** Suara untuk Bahasa Indonesia: coba suara asli Indonesia dari Voice Library ElevenLabs, ubah prompt interviewer ke bahasa lisan natural, lalu jika masih kaku coba Google Chirp 3 HD atau Azure (id-ID). Juga putuskan apakah suara mengikuti tipe interview atau persona (K-11). Opsi cadangan: luncurkan dulu sesi Bahasa Inggris | Sebelum closed beta (Fase 3), dan ingatkan user saat Fase 0 Bahasa Inggris selesai |
| D-13 | Kompensasi untuk 1-2 HR mitra awal (dibayar per item, barter, atau advisor) | Sebelum Fase 2 |
| D-16 | Tugas training model untuk partner hackathon. Rekomendasi: fine-tune evaluator (skor rubrik 1-4 dan kutipan bukti) dengan data sintetis dari Gemini, QLoRA di GPU lokal, Gemini tetap jadi cadangan. Menunggu konfirmasi user dan info VRAM GPU partner | Secepatnya, karena data sintetis butuh 2-3 minggu |

## 4. Catatan Dampak Keputusan

- **K-24 (1 sesi trial):** biaya akuisisi per user rendah dan aman untuk budget. Risikonya: satu sesi mungkin tidak cukup untuk menunjukkan nilai "peningkatan dari sesi ke sesi". Pertimbangkan laporan trial yang menonjolkan apa yang bisa diperbaiki di sesi berikutnya.
- **K-26 (1-2 HR):** kesepakatan antar-penilai (kappa HR-HR) hanya bisa dihitung jika ada minimal 2 HR. Jika hanya 1 HR, validasi memakai uji ulang (HR yang sama menilai ulang sampel setelah 2 minggu) dan kesepakatan HR vs teacher model. Detail di 04-SCORING-RUBRIC.md bagian 8.
- **K-28 (18+):** registrasi wajib konfirmasi usia, dan syarat layanan menyatakan batas usia.
