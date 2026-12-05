# 01. Product Requirements Document (PRD): InterviewBantu

Status: Draft v0.1
Tanggal: 2026-12-04
Pemilik: Product

---

## 1. Ringkasan

InterviewBantu adalah web app tempat pencari kerja berlatih wawancara kerja dengan **AI interviewer yang berbicara langsung lewat suara**. User memasukkan job description (dan opsional CV), memilih tipe interview, lalu melakukan simulasi wawancara secara lisan seperti panggilan sungguhan. Setelah sesi selesai, user mendapat laporan penilaian berdasarkan **matriks HR terstruktur** (lihat 04-SCORING-RUBRIC.md), lengkap dengan bukti dari jawabannya sendiri dan saran perbaikan.

Referensi pengalaman: percakapan suara dua arah ala aplikasi latihan bahasa (contoh yang diberikan: gliglish.com), tapi untuk konteks wawancara kerja.

---

## 2. Masalah

1. Banyak kandidat gagal bukan karena tidak mampu, tapi karena tidak terbiasa menjawab dengan terstruktur di bawah tekanan.
2. Latihan dengan teman atau mentor terbatas waktu, mahal, dan feedback-nya tidak konsisten.
3. Latihan tertulis (baca daftar pertanyaan) tidak melatih aspek lisan: kelancaran, durasi jawaban, dan respons terhadap pertanyaan lanjutan (follow-up).
4. Kandidat tidak tahu standar penilaian HR, sehingga tidak tahu apa yang harus diperbaiki.

---

## 3. Tujuan dan Non-Tujuan

### Tujuan
- G1. Simulasi wawancara suara yang terasa natural (jeda respons AI rendah, bisa dipotong/barge-in, ada follow-up).
- G2. Penilaian konsisten dan bisa dijelaskan, berbasis rubrik HR dengan bukti kutipan.
- G3. User bisa melihat peningkatan dari sesi ke sesi.
- G4. Mendukung Bahasa Indonesia dan Bahasa Inggris.
- G5. Biaya infrastruktur fase awal di bawah USD 200/bulan.

### Non-Tujuan (MVP)
- Live coding / code editor (technical hanya lisan).
- Aplikasi mobile native (web responsif saja).
- Fitur B2B (kampus, perusahaan, dashboard HR).
- Menjadi alat seleksi untuk perusahaan. Produk ini alat latihan untuk kandidat.
- Menyimpan rekaman audio/video.

---

## 4. Target User dan Persona

| Persona | Deskripsi | Kebutuhan utama |
|---|---|---|
| P1. Fresh graduate / mahasiswa tingkat akhir | Belum pernah atau baru sedikit interview kerja. Sering gugup, jawaban belum terstruktur | Latihan dasar screening + behavioral, belajar STAR, mengurangi gugup |
| P2. Profesional yang pindah kerja | Punya pengalaman, ingin naik level atau pindah industri. Waktu terbatas | Latihan sesuai JD spesifik, technical + final interview, menonjolkan dampak terukur |

---

## 5. Tipe Interview (MVP)

Detail alur ada di 05-INTERVIEW-TYPES.md.

| Tipe | Tujuan | Durasi default |
|---|---|---|
| HR / Screening | Background, motivasi, ekspektasi, kecocokan dasar dengan JD | 15 menit |
| Behavioral (STAR) | Pengalaman masa lalu sebagai prediktor perilaku | 25 menit |
| Technical (lisan) | Konsep, studi kasus, dan cara berpikir teknis sesuai role | 30-45 menit (user pilih) |
| User / Final interview | Hiring manager: kedalaman pengalaman, ekspektasi kerja, ownership | 30 menit |

Durasi mengikuti tipe interview (keputusan user). Angka di atas adalah default awal, bisa dikalibrasi.

---

## 6. Fitur dan Prioritas

P0 = wajib MVP, P1 = setelah MVP stabil, P2 = nanti.

### 6.1 Onboarding dan Setup Sesi
| ID | Fitur | Prioritas |
|---|---|---|
| F1 | Registrasi/login (email + Google) via Supabase Auth, dengan konfirmasi usia 18+ | P0 |
| F2 | Input job description (paste teks atau URL lowongan) | P0 (teks), P1 (URL) |
| F3 | Upload CV (PDF), diparsing menjadi profil terstruktur | P0 |
| F4 | Pilih tipe interview, level (Junior/Mid/Senior), bahasa (ID/EN) | P0 |
| F5 | Pilih persona interviewer (Ramah / Netral / Tegas) | P0 |
| F6 | Cek mikrofon, speaker, dan kamera (opsional) sebelum mulai | P0 |
| F7 | Consent: kamera on/off, transkrip boleh dipakai untuk training (opt-in) | P0 |

### 6.2 Sesi Wawancara Suara
| ID | Fitur | Prioritas |
|---|---|---|
| F8 | Percakapan suara dua arah realtime (STT, LLM, TTS) | P0 |
| F9 | Barge-in: user bisa memotong AI saat bicara | P0 |
| F10 | Deteksi akhir giliran bicara yang tidak memotong user saat berpikir | P0 |
| F11 | Follow-up dinamis berdasarkan jawaban (probing) | P0 |
| F12 | Indikator visual: AI sedang mendengar / berpikir / berbicara | P0 |
| F13 | Subtitle/transkrip live, default mati, bisa dinyalakan user | P1 |
| F14 | Tombol "minta ulangi pertanyaan" dan "akhiri sesi" | P0 |
| F15 | Analisis non-verbal dari kamera di browser (tanpa rekam) | P1 |
| F16 | Pemulihan koneksi: sesi bisa lanjut jika jaringan putus sebentar | P1 |

### 6.3 Laporan dan Feedback (di akhir sesi saja)
| ID | Fitur | Prioritas |
|---|---|---|
| F17 | Skor sesi 0-100, readiness level, simulated hiring signal | P0 |
| F18 | Skor per dimensi rubrik dengan kutipan bukti | P0 |
| F19 | Feedback per jawaban: apa yang bagus, apa yang kurang, contoh jawaban yang lebih baik | P0 |
| F20 | Metrik delivery: filler words, WPM, durasi jawaban, jeda | P0 |
| F21 | Recap summary sesi (pengganti rekaman) | P0 |
| F22 | Transkrip sesi (teks), disimpan selama akun aktif, bisa dihapus user | P0 |
| F23 | Rekomendasi latihan berikutnya | P1 |
| F24 | Grafik progres antar sesi per dimensi | P1 |
| F25 | Export laporan ke PDF | P2 |

### 6.4 Akun dan Monetisasi (Freemium + langganan)
| ID | Fitur | Prioritas |
|---|---|---|
| F26 | 1 sesi trial gratis per akun (seumur akun) | P0 |
| F27 | Langganan bulanan 2 paket: Basic dan Pro, via Midtrans | P1 |
| F28 | Riwayat sesi | P0 |
| F29 | Hapus akun dan semua data | P0 |

Harga dan isi paket Basic/Pro belum diputuskan (D-12 di 09-DECISIONS-AND-OPEN-QUESTIONS.md). Usulan pembeda awal: Basic = kuota sesi terbatas + laporan lengkap; Pro = kuota lebih besar + fitur P1 (grafik progres, rekomendasi latihan, analisis kamera). Perlu konfirmasi.

Karena gratis hanya 1 sesi, laporan sesi trial harus kuat menunjukkan nilai produk: prioritas perbaikan yang jelas dan ajakan berlatih lagi.

---

## 6.5 Arah Visual

Gaya muda dan playful (K-29): warna cerah, ilustrasi ramah, bahasa santai tapi tetap sopan, cocok untuk fresh graduate. Ruang interview tetap lebih tenang dan minim distraksi agar simulasi terasa serius. Detail design system dibahas di fase desain UI.

---

## 7. User Journey Utama

1. User daftar, mengisi profil singkat (bidang, level pengalaman).
2. User paste JD dan upload CV.
3. Sistem menampilkan ringkasan: "Role: X, requirement utama: A, B, C. Kami akan menguji: ...". User konfirmasi.
4. User pilih tipe interview, level, bahasa, persona. Cek perangkat.
5. Sesi dimulai: AI menyapa, memperkenalkan diri dan format sesi, lalu bertanya.
6. Percakapan berjalan sesuai durasi. AI memberi tanda saat mendekati akhir dan menawarkan sesi pertanyaan balik.
7. Sesi berakhir. Layar "laporan sedang disiapkan" (target kurang dari 2 menit).
8. User melihat laporan: skor, bukti, feedback per jawaban, recap, saran latihan.
9. User mengulang latihan (tipe sama atau tipe berikutnya) dan melihat progres.

---

## 8. User Stories dan Acceptance Criteria (P0 utama)

**US-01 Simulasi suara**
Sebagai kandidat, saya ingin berbicara langsung dengan AI interviewer agar latihan terasa seperti interview sungguhan.
- AC1: Jeda dari user selesai bicara sampai suara AI mulai terdengar: p50 di bawah 1,5 detik, p95 di bawah 2,5 detik.
- AC2: Jika user bicara saat AI sedang bicara, AI berhenti dalam 300 ms.
- AC3: AI tidak memotong user yang diam berpikir kurang dari 2 detik di tengah kalimat.
- AC4: Bahasa AI konsisten dengan bahasa yang dipilih sepanjang sesi.

**US-02 Pertanyaan sesuai JD**
Sebagai kandidat, saya ingin pertanyaan menyesuaikan JD dan CV saya.
- AC1: Minimal 70% pertanyaan inti bisa dipetakan ke requirement JD atau item CV (dicek oleh evaluasi offline).
- AC2: AI menanyakan minimal satu follow-up untuk setiap jawaban yang kurang spesifik.

**US-03 Laporan penilaian**
Sebagai kandidat, saya ingin tahu skor dan alasan konkretnya.
- AC1: Setiap skor dimensi menampilkan minimal satu kutipan dari jawaban user.
- AC2: Setiap kutipan benar-benar ada di transkrip (dicek otomatis).
- AC3: Laporan siap dalam waktu kurang dari 2 menit setelah sesi selesai (p90).

**US-04 Privasi**
Sebagai kandidat, saya ingin rekaman suara/video saya tidak disimpan.
- AC1: Tidak ada file audio/video tersimpan di storage mana pun setelah sesi.
- AC2: Data kamera diproses di browser, server hanya menerima metrik angka.
- AC3: User bisa menghapus sesi dan seluruh akun.

---

## 9. Metrik Keberhasilan

| Kategori | Metrik | Target awal (dikalibrasi setelah beta) |
|---|---|---|
| Aktivasi | % user baru yang menyelesaikan 1 sesi penuh | 50% |
| Kualitas pengalaman | Rating sesi "terasa seperti interview sungguhan" (1-5) | 4,0 atau lebih |
| Retensi | % user berbayar yang melakukan 3 sesi atau lebih dalam 30 hari | 50% |
| Konversi trial | % user yang selesai sesi trial lalu berlangganan | Diukur di beta, belum ada target |
| Efektivitas | Rata-rata kenaikan skor dari sesi 1 ke sesi 3 (tipe yang sama) | +10 poin |
| Kualitas penilaian | Kesepakatan evaluator AI vs HR (quadratic weighted kappa) | 0,6 atau lebih (setara antar-HR) |
| Outcome nyata | % user yang melaporkan lolos ke tahap berikutnya (survei) | Diukur, belum ada target |
| Bisnis | Konversi free ke berbayar | Ditentukan setelah harga diputuskan |
| Teknis | Latency p95, % sesi gagal/terputus | 2,5 dtk, kurang dari 3% |
| Biaya | Biaya per sesi (semua komponen) | Lihat 02-SYSTEM-DESIGN.md bagian 9 |

---

## 10. Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Latency tinggi membuat percakapan kaku | User churn | Pipeline streaming end-to-end, model interviewer kecil/cepat, monitoring p95 |
| Skor AI tidak konsisten atau bias | Kepercayaan hilang | Rubrik berbasis anchor, bukti wajib, uji konsistensi dan bias (03-AI-ARCHITECTURE.md bagian 8) |
| STT kurang akurat untuk Bahasa Indonesia campur Inggris (code-switching) dan logat daerah | Penilaian salah | Uji head-to-head provider STT dengan audio lokal, tidak menilai aksen |
| Budget di bawah USD 200 terlewati | Bisnis tidak jalan | Kuota gratis ketat, evaluasi async di serverless GPU, monitoring biaya per sesi |
| Data training kurang/kualitas rendah | Fine-tune tidak lebih baik dari API | Gate: fine-tune hanya di-deploy jika lolos eval vs baseline API |
| User menganggap skor = jaminan lolos | Ekspektasi salah | Disclaimer jelas di laporan |
| Prompt injection lewat JD/CV | AI keluar dari peran | JD/CV diperlakukan sebagai data, sanitasi, guardrail (07-PRIVACY-SECURITY.md) |

---

## 11. Dokumen Terkait

- 02-SYSTEM-DESIGN.md
- 03-AI-ARCHITECTURE.md
- 04-SCORING-RUBRIC.md
- 05-INTERVIEW-TYPES.md
- 06-DATA-MODEL-AND-API.md
- 07-PRIVACY-SECURITY.md
- 08-ROADMAP.md
- 09-DECISIONS-AND-OPEN-QUESTIONS.md
