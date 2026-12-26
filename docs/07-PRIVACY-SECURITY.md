# 07. Privasi, Keamanan, dan Etika

Status: Draft v0.1
Pemilik: Engineering + Legal (perlu review konsultan hukum)

---

## 1. Kerangka Hukum

- **UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP)** Indonesia: dasar pemrosesan (consent), hak subjek data (akses, koreksi, hapus, tarik consent), notifikasi kebocoran, transfer data ke luar negeri.
- Data suara dan wajah bisa termasuk **data biometrik** (data pribadi yang bersifat spesifik) jika dipakai untuk identifikasi. Desain kita menghindarinya: audio tidak disimpan, video tidak keluar dari browser, dan tidak ada identifikasi biometrik.
- Vendor STT/TTS/LLM berada di luar negeri, artinya ada **transfer data lintas negara**. Wajib disebut di kebijakan privasi dan consent.

- **Usia minimum 18 tahun (K-28):** registrasi wajib konfirmasi usia, sehingga produk tidak memproses data pribadi anak. Jika ditemukan akun di bawah 18 tahun, akun dihapus beserta datanya.

Dokumen ini bukan nasihat hukum. Kebijakan privasi final perlu direview konsultan hukum.

---

## 2. Klasifikasi Data dan Perlakuan

| Data | Disimpan? | Di mana | Retensi | Catatan |
|---|---|---|---|---|
| Audio suara user | **Tidak** | Hanya di memori selama streaming ke STT | 0 | Dikirim browser langsung ke Deepgram, tidak lewat server kita, dengan `mip_opt_out=true` (K-44). Cadangan: layanan suara browser, di Chrome milik Google |
| Ucapan interviewer (teks) | Ya, bagian transkrip | Dikirim ke ElevenLabs untuk disuarakan | Ikut kebijakan ElevenLabs | Bisa mengutip sebagian jawaban user. Audionya hanya di memori server |
| Video kamera | **Tidak pernah dikirim** | Diproses di browser | 0 | Hanya metrik angka yang dikirim |
| Metrik non-verbal (angka) | Ya | Postgres | Sama seperti sesi | |
| Transkrip teks | Ya (K-20) | Postgres | Selama akun aktif, bisa dihapus user kapan pun | Dibutuhkan untuk laporan dan bukti |
| Recap summary + laporan | Ya | Postgres | Selama akun aktif | Pengganti rekaman |
| CV (PDF + hasil parsing) | Ya | Object storage terenkripsi + Postgres | Selama akun aktif atau sampai user hapus | |
| Transkrip untuk training | Hanya jika opt-in | Dataset terpisah, dianonimkan | Sesuai consent, bisa dicabut | Pencabutan menghapus dari dataset berikutnya |

---

## 3. Consent

Diminta terpisah dan bisa diubah kapan pun:
1. Syarat & kebijakan privasi (wajib).
2. Analisis kamera di perangkat (opsional, default mati).
3. Transkrip boleh dipakai untuk meningkatkan model (opsional, default mati, opt-in).

Setiap consent dicatat dengan versi teks dan timestamp.

---

## 4. Hak User

- Lihat dan unduh data (P1 untuk unduh).
- Hapus satu sesi.
- Hapus akun: soft delete langsung, hard delete semua data dalam 30 hari (termasuk CV di object storage dan backup sesuai siklus backup).
- Cabut consent training.

---

## 5. Keamanan Teknis

- TLS di semua koneksi, WebRTC terenkripsi (DTLS-SRTP).
- Enkripsi at-rest untuk database dan object storage.
- Token LiveKit berumur pendek, terikat ke satu room/sesi.
- Akses data berdasarkan `user_id` di setiap query (row-level authorization).
- Rate limiting di API dan pembuatan sesi (mencegah penyalahgunaan biaya).
- Upload CV: batasi ukuran (misal 5 MB), hanya PDF, scan malware, parsing di sandbox.
- Secrets tidak pernah di repo.
- Log tidak boleh berisi isi CV atau transkrip lengkap kecuali di sistem LLM tracing dengan akses terbatas dan retensi pendek.

---

## 6. Keamanan AI

- **Prompt injection** dari JD/CV/ucapan user: konten dibungkus sebagai data, system prompt menegaskan tidak mengikuti instruksi di dalamnya, output divalidasi.
- **Larangan pertanyaan diskriminatif**: daftar atribut terlindungi di 04-SCORING-RUBRIC.md bagian 7, diuji di eval interviewer.
- **Distress**: jika user menunjukkan tanda distress serius, simulasi dihentikan dan ditampilkan pesan dukungan.
- **Disclaimer**: skor adalah simulasi untuk latihan, bukan prediksi keputusan perusahaan.

---

## 7. Data Training dan Anotator HR

- Transkrip dari HR mitra: wajib consent tertulis dari kandidat asli dan perusahaan, dianonimkan sebelum masuk pipeline (nama, perusahaan, angka sensitif diganti).
- Anotator menandatangani perjanjian kerahasiaan.
- Dataset diberi versi, dan setiap item punya sumber + status consent agar bisa dihapus jika consent dicabut.

## 8. Catatan Penyedia LLM Tier Gratis

Penyedia LLM di tier gratis (misalnya Gemini API unpaid quota) dapat memakai input dan output untuk pengembangan produk mereka dan memberi akses ke reviewer manusia, menurut syarat layanan yang berlaku saat dokumen ini ditulis (perlu dicek ulang). Karena itu:
- Tier gratis hanya boleh dipakai untuk spike dan pengembangan dengan **data tiruan**, bukan transkrip, CV, atau JD milik user nyata.
- Sebelum user nyata masuk, penyedia LLM harus memakai tier berbayar dengan syarat yang tidak memakai data untuk training (D-14).
