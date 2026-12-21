# 05. Tipe Interview dan Alur Sesi

Status: Draft v0.1
Pemilik: Product + HR Advisor

Semua tipe memakai fase orchestrator yang sama: INTRO, WARMUP, CORE, CANDIDATE_QUESTIONS, CLOSING (lihat 02-SYSTEM-DESIGN.md bagian 3.4). Yang berbeda: durasi, fokus pertanyaan, dan bobot rubrik (04-SCORING-RUBRIC.md bagian 4).

---

## 1. HR / Screening

- **Durasi default**: 15 menit.
- **Peran interviewer**: rekruter / HR generalist.
- **Fokus dimensi**: A6 kecocokan JD, A7 motivasi, A1 relevansi, delivery.
- **Alokasi waktu**: intro 1, warmup 2, core 9, pertanyaan kandidat 2, closing 1 menit.

Bank pertanyaan seed (dipilih dan diadaptasi planner sesuai JD/CV):
1. Ceritakan tentang diri Anda secara singkat.
2. Mengapa Anda tertarik dengan posisi ini?
3. Apa yang Anda ketahui tentang perusahaan/industri ini?
4. Pengalaman apa yang paling relevan dengan posisi ini?
5. Mengapa Anda ingin meninggalkan pekerjaan sekarang? (P2: profesional) / Mengapa memilih bidang ini? (P1: fresh graduate)
6. Apa ekspektasi Anda terhadap peran ini dalam 1 tahun pertama?
7. Kapan Anda bisa mulai bekerja, dan berapa ekspektasi gaji Anda?

Catatan: pertanyaan gaji dilatih karena sering muncul di screening Indonesia. Feedback menilai cara menjawab (rentang berbasis riset, fleksibel), bukan angkanya.

---

## 2. Behavioral (STAR)

- **Durasi default**: 25 menit.
- **Peran interviewer**: HR atau hiring manager dengan format behavioral terstruktur.
- **Fokus dimensi**: A2 struktur STAR, A3 bukti & dampak, A9 kolaborasi, A8 self-awareness.
- **Alokasi waktu**: intro 1, warmup 2, core 18 (4 pertanyaan inti x sekitar 4,5 menit), pertanyaan kandidat 3, closing 1 menit.

Kategori pertanyaan seed:
- Konflik: "Ceritakan saat Anda tidak setuju dengan rekan kerja atau atasan."
- Kegagalan: "Ceritakan proyek yang tidak berjalan sesuai rencana."
- Inisiatif: "Ceritakan saat Anda mengambil inisiatif di luar tugas Anda."
- Tekanan/deadline: "Ceritakan saat Anda harus menyelesaikan banyak hal dengan waktu terbatas."
- Kepemimpinan/pengaruh: "Ceritakan saat Anda meyakinkan orang lain tanpa otoritas formal."
- Belajar cepat: "Ceritakan saat Anda harus mempelajari hal baru dengan cepat."

Pola follow-up standar (dipakai interviewer jika komponen STAR hilang):
- Situation kabur: "Konteksnya seperti apa, timnya berapa orang?"
- Peran pribadi kabur: "Apa yang Anda kerjakan sendiri?"
- Result hilang: "Hasil akhirnya apa? Ada angka yang bisa disebut?"
- Refleksi: "Kalau diulang, apa yang akan Anda lakukan berbeda?"

---

## 3. Technical (lisan)

- **Durasi default**: 30 atau 45 menit (user pilih).
- **Peran interviewer**: engineer/praktisi senior di bidang role.
- **Fokus dimensi**: T1-T4, ditambah delivery.
- **Tanpa live coding** di MVP.
- **Alokasi waktu (30 menit)**: intro 1, warmup 2 (proyek teknis terakhir), core 23, pertanyaan kandidat 3, closing 1 menit.

Format pertanyaan inti (planner memilih sesuai JD):
1. **Konsep**: "Jelaskan perbedaan X dan Y, kapan Anda memilih masing-masing?"
2. **Deep dive pengalaman**: menggali proyek di CV, keputusan teknis, trade-off.
3. **Studi kasus / desain lisan**: "Bagaimana Anda merancang/menyelesaikan ...?" (system design, analisis data, kampanye marketing, proses operasional, tergantung role).
4. **Debugging / troubleshooting lisan**: "Metrik X tiba-tiba turun 30%, apa langkah Anda?"

Karena role bebas dari JD, "technical" berarti **keahlian inti role**, tidak hanya software. Contoh: untuk role Akuntan, technical = konsep akuntansi dan studi kasus laporan keuangan.

Batasan: untuk role yang sangat spesifik, kualitas pertanyaan bergantung pada pengetahuan LLM. Planner wajib menandai "kepercayaan rendah" jika JD di luar domain yang dikenal (dicatat di laporan).

---

## 4. User / Final Interview

- **Durasi default**: 30 menit.
- **Peran interviewer**: calon atasan langsung (hiring manager) atau kepala departemen.
- **Fokus dimensi**: A3 bukti & dampak, A6 kecocokan JD, A4 pengetahuan role, A9 leadership, A2 struktur.
- **Alokasi waktu**: intro 1, warmup 2, core 21, pertanyaan kandidat 5, closing 1 menit.

Pertanyaan seed:
1. Ceritakan pencapaian terbesar Anda yang relevan dengan tim ini.
2. Bagaimana Anda akan menghabiskan 30/60/90 hari pertama di posisi ini?
3. Bagaimana Anda memprioritaskan pekerjaan saat semua terasa penting?
4. Gaya kerja dan gaya komunikasi seperti apa yang membuat Anda paling produktif?
5. Ceritakan keputusan sulit yang Anda ambil dan dampaknya.
6. Di mana Anda melihat diri Anda dalam 3-5 tahun?

Segmen pertanyaan kandidat lebih panjang karena di tahap ini kualitas pertanyaan balik sangat diperhatikan.

---

## 5. Level dan Penyesuaian

| Level | Penyesuaian |
|---|---|
| Junior / fresh graduate | Contoh boleh dari organisasi kampus, magang, proyek kuliah. Technical fokus konsep dasar |
| Mid | Contoh dari pekerjaan, ekspektasi dampak terukur dan ownership |
| Senior | Ekspektasi pengaruh lintas tim, trade-off strategis, mentoring |

---

## 6. Alur Akhir Sesi

1. Interviewer: "Itu tadi pertanyaan dari saya. Ada yang ingin Anda tanyakan?"
2. Interviewer menjawab pertanyaan kandidat secara umum dan realistis, tanpa mengarang fakta spesifik perusahaan nyata (jawab "itu akan dijelaskan lebih detail oleh tim" jika butuh data spesifik).

Identitas perusahaan (K-30): di semua tipe, interviewer menyebut "perusahaan yang Anda lamar" dan tidak mengaku sebagai karyawan perusahaan yang tertulis di JD. Nama perusahaan dari JD boleh dipakai planner untuk menyesuaikan konteks pertanyaan, tapi tidak diucapkan sebagai identitas interviewer.
3. Closing: terima kasih, penjelasan bahwa laporan sedang disiapkan.
4. Tidak ada feedback lisan di akhir (feedback hanya di laporan).

## 7. Suara per Tipe Interview (K-34, fase uji)

| Tipe | Suara |
|---|---|
| HR / Screening, Behavioral, Technical | Bella |
| User / Final | Brian |

Suara bawaan ElevenLabs berbahasa Inggris. Suara untuk Bahasa Indonesia dibahas di D-15.

Tampilan interviewer di UI adalah maskot Gembul berjas untuk semua tipe (K-38). Tabel di atas hanya menentukan suara TTS.
