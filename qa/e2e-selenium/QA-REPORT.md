# Laporan QA: InterviewBantu Web dan API

| | |
|---|---|
| Tanggal | 26 Desember 2026 (web dan API) |
| Objek uji | `apps/web` (React 19, Vite 7), tersambung ke `services/api` (interviewer naskah, database di memori) |
| Alat | Selenium WebDriver 4.55.0, REST Assured 7.0.1, JUnit Jupiter 6.1.3, AssertJ 3.27.7, Java 21 |
| Browser | Firefox 157 headless, perangkat mikrofon dan kamera palsu |
| Pendekatan | Tes skenario berbasis Page Object, eksplorasi acak "pengguna awam", dan tes kontrak API |

## 1. Ringkasan

| Kelas tes | Jumlah tes | Hasil akhir |
|---|---|---|
| Halaman landing | 13 | lolos |
| Adegan pembuka di landing | 5 | lolos |
| Wizard persiapan sesi | 10 | lolos |
| Ruang interview | 10 | lolos |
| Halaman laporan | 8 | lolos |
| Skenario pengguna awam | 12 | lolos |
| Eksplorasi: klik semua tombol | 9 | lolos |
| **Total tes browser** | **67** | **67 lolos, 0 gagal** |
| Tes API (bagian 7) | 83 | 83 lolos, 0 gagal |

Selama pengujian, tes menemukan **5 masalah di aplikasi** dan semuanya sudah diperbaiki. Tes juga menemukan **4 masalah di kode tes sendiri** (timing animasi dan satu ekspektasi yang salah), yang juga sudah diperbaiki.

## 2. Bug aplikasi yang ditemukan

| ID | Ditemukan oleh | Masalah | Dampak ke user | Perbaikan | Status |
|---|---|---|---|---|---|
| BUG-01 | `LandingPageTest.languageToggle` | Setelah bahasa diganti ke English, judul hero tetap berbahasa Indonesia | User berbahasa Inggris melihat judul campur bahasa | Animasi SplitText (GSAP) mengubah DOM judul sehingga React tidak bisa memperbaruinya. Judul diberi `key={lang}` agar dibuat ulang saat bahasa berganti | Selesai |
| BUG-02 | `NaiveUserJourneyTest.refreshMidInterview` | Refresh halaman di tengah interview membuat interviewer mengulang pertanyaan pembuka. Transkrip mencatat pembuka dua kali | Percakapan terasa rusak, laporan berisi duplikat | Ruang interview kini melanjutkan dari giliran terakhir di transkrip. Pertanyaan terakhir diucapkan ulang tanpa dicatat dua kali | Selesai |
| BUG-03 | `NaiveUserJourneyTest.backAndForward` | Tombol Back lalu Forward browser memicu masalah yang sama dengan BUG-02 | Sama dengan BUG-02 | Perbaikan yang sama | Selesai |
| BUG-04 | `ExploratoryClickAllTest` (temuan INFO) | Tombol "Mulai latihan" di header tidak bereaksi saat user sudah di halaman wizard | Tombol mati membingungkan | Tombol disembunyikan di halaman wizard | Selesai |
| BUG-05 | `ExploratoryClickAllTest` (temuan INFO) | Tombol subtitle dan panel transkrip selalu mengirim `aria-pressed="true"`, walau sedang mati | Pengguna pembaca layar mendapat status yang salah | `aria-pressed` kini mengikuti status tombol | Selesai |

Perbaikan pencegahan: kiriman jawaban ganda kini ditolak di sisi app (penjaga `stage !== "user"`). Tes klik dua kali (`doubleClickSend`) sudah lolos sebelum penjaga ini ditambahkan, jadi ini bukan bug yang terbukti, hanya lapisan pengaman tambahan.

## 3. Masalah di kode tes yang diperbaiki

| Masalah | Penyebab | Perbaikan |
|---|---|---|
| Kartu tipe interview "tidak terlihat" | Kartu muncul lewat animasi saat digulir (ScrollTrigger). Tes menunggu elemen terlihat tanpa menggulir | Helper `click` dan `visible` kini menggulir ke elemen dulu, seperti user |
| Menu HP tidak berisi tombol mulai | Teks dibaca saat animasi buka menu belum selesai | Menunggu sampai teks tombol muncul |
| Panel transkrip "masih terbuka" | Dicek saat animasi tutup berjalan | Menunggu panel hilang |
| Hapus sesi lalu Back | Ekspektasi tes salah: Back membawa ke ruang interview, bukan laporan, karena hapus memakai `replace` | Ekspektasi diubah: halaman harus menyatakan sesi tidak ada dan tidak menampilkan skor |
| Penjelajah macet di laporan contoh | Penjelajah mengklik "Cetak atau simpan PDF" dan dialog cetak browser memblokir WebDriver | `window.print` diganti penghitung, klik dicatat sebagai "dialog cetak terbuka" |

Masalah saat web disambungkan ke API (26 Desember 2026), semuanya di kode tes:

| Masalah | Penyebab | Perbaikan |
|---|---|---|
| 19 tes gagal dengan respons 422 "body required" | `HttpClient` Java menawarkan naik ke HTTP/2, dan server tes kehilangan isi permintaannya | Client tes memakai HTTP/1.1 |
| Tes interview penuh menunggu skor D2 | D2 sampai D4 hanya dinilai dari jawaban suara, sedangkan tes mengetik | Tes kini memastikan ketiganya **tidak** dinilai untuk jawaban ketik |
| Hapus sesi lalu Back | Ruang dan laporan kini saling mengganti di riwayat browser, jadi Back tidak sampai ke sesi itu | Tes memeriksa sesi hilang dari server, lalu membuka kedua alamat lamanya langsung |
| Sesi yang tidak ada | Pesan muncul setelah server menjawab, tes tidak menunggu | Menunggu pesan muncul |

## 4. Temuan eksplorasi pengguna awam

Penjelajah mengklik setiap elemen yang terlihat bisa diklik di 10 keadaan awal (landing desktop dan HP, 4 langkah wizard, ruang interview, laporan contoh, privasi, 404) dalam urutan acak dengan seed `20260208`.

| Tingkat | Jumlah (run sebelum perbaikan BUG-04) | Catatan |
|---|---|---|
| BUG | 0 | Tidak ada error JavaScript, halaman kosong, atau link ke 404 |
| WARNING | 1 | Kartu tipe Behavioral tertutup header lengket di titik klik. User manusia mengklik bagian kartu yang terlihat, jadi ini artefak tes. Dicatat untuk ditinjau |
| INFO | 7 | 2 dari tombol mati di header (BUG-04). Sisanya klik label teks yang hanya memindahkan fokus ke input, perilaku normal |
| OK | 200 | |

Laporan lengkap per klik: `target/qa-report/exploration.html` (dibuat ulang setiap run). Salinan dari run terakhir disimpan di `exploration-report.html`.

## 5. Yang belum dicakup

- Jawaban lewat suara belum masuk suite otomatis, karena butuh kunci vendor dan memakai kuota. Hasil cek manualnya ada di bagian 8. Jalur ketik dites penuh.
- Suara interviewer dimatikan di tes. Gerak mulut avatar memakai jadwal waktu, bukan audio asli.
- Tes memakai interviewer naskah dan penilai berbasis aturan supaya hasilnya bisa diulang. Interviewer dan evaluator Gemini tidak dites lewat browser.
- Belum ada uji aksesibilitas otomatis menyeluruh (misalnya axe-core). Yang dites: urutan Tab, link lewati ke konten, label ARIA berubah saat tombol ditekan, Escape menutup dialog.
- Belum ada uji lintas browser (Chrome, Safari) dan uji performa.

## 6. Hasil run terakhir

26 Desember 2026, Firefox headless, seed `20260208`, satu run penuh setelah suara dan follow-up baru dipasang: 66 dari 67 lolos. Yang gagal, `shortAnswerGetsFollowUp`, masih mengharapkan kalimat follow-up lama. Tesnya disesuaikan dengan K-46, lalu kelas `InterviewRoomTest` diulang utuh: 10 dari 10 lolos.

Eksplorasi: 245 klik, 0 BUG, 0 WARNING, 5 INFO. Semua INFO adalah klik yang wajar tanpa perubahan terlihat, misalnya memilih opsi yang sudah terpilih atau memutar suara tes.

## 7. Tes API (REST Assured)

Objek uji: `services/api` (FastAPI), versi hackathon tanpa auth (K-36). Server tes memakai database di memori dan interviewer naskah, jadi hasilnya bisa diulang persis.

| Kelas tes | Tes | Hasil |
|---|---|---|
| Kesehatan server dan CORS | 5 | lolos |
| Membuat sesi | 23 | lolos |
| Alur interview | 15 | lolos |
| Status sesi, hapus, urutan langkah salah | 18 | lolos |
| Laporan penilaian | 10 | lolos |
| Isian aneh, privasi, penyalahgunaan | 13 | lolos |
| **Total** | **84** | **84 lolos, 0 gagal** |

Yang diperiksa, selain status code:

- **Kontrak JSON.** Respons sesi, giliran, dan laporan divalidasi dengan JSON schema (`src/test/resources/schemas`). Field tambahan yang tidak ada di kontrak membuat tes gagal.
- **Rubrik sebagai sumber kebenaran.** Bobot dimensi di laporan harus sama dengan `packages/rubric/rubric.v1.yaml`.
- **Bukti tidak dikarang.** Setiap kutipan bukti di laporan harus ada persis di jawaban user.
- **Privasi.** Field audio ditolak (422), dan tidak ada data audio di respons mana pun.
- **Klik ganda.** Dua jawaban yang dikirim bersamaan tetap memajukan interview satu pertanyaan per jawaban, dan nomor giliran tidak loncat.
- **Client nakal.** Prompt injection disimpan sebagai data biasa tanpa mengubah alur, id berisi SQL injection menjawab 404, dan error tidak membocorkan stack trace. Log server mencatat 0 respons 500 selama run.

**Uji mutasi (22 Desember, aturan lama: satu follow-up).** Untuk memastikan tes benar-benar bisa gagal, aturan "follow-up hanya sekali" sengaja dirusak di kode API, lalu tes dijalankan ulang. Dua tes langsung gagal: `shortAnswerProbedOnce`, dan `betterAnswersScoreHigher` (interview tidak pernah selesai karena terus digali). Setelah kode dipulihkan, semua lolos lagi.

**Temuan.** Tes API belum menemukan bug di aplikasi, karena API dan tesnya ditulis bersamaan. Masalah yang ditemukan ada di kode tes:

| Masalah | Perbaikan |
|---|---|
| Kompilasi gagal: `JsonPath` tidak ditemukan | REST Assured 7 tidak lagi membawa modul `json-path` untuk kode tes. Dependensi ditambahkan eksplisit di `pom.xml` |
| Id berisi spasi (`1 OR 1=1`) ditolak client sebelum sampai ke server | Id dikirim sebagai path parameter yang di-encode, seperti yang dilakukan browser |

Belum dicakup: tes beban, tes dengan interviewer Gemini sungguhan (teksnya tidak tetap, jadi perlu assertion yang lebih longgar), dan WebSocket suara (belum dibangun).

## 8. Cara mengulang

```bash
pnpm qa:api-server
```

```bash
pnpm dev:web
```

```bash
pnpm test:e2e
```

Tes API, dengan server API khusus tes di terminal lain:

```bash
pnpm qa:api-server
```

```bash
pnpm test:api
```

Detail opsi ada di `README.md`.

## 8. Cek manual jalur suara (26 Desember 2026)

Dijalankan di Chrome dan Firefox headless dengan Deepgram dan ElevenLabs asli. Suara kandidat dibuat dengan TTS, bukan rekaman orang. Token sekali jalan diganti perantara lokal, karena kunci Deepgram saat itu belum berizin Member.

| Skenario | Hasil |
|---|---|
| Kalimat campuran Indonesia dan Inggris di Chrome | "hackathon", "roll back", dan "deployment" terbaca benar. Kata pertama tampil setelah 1,4 detik |
| Cerita berhenti di "diskusi sama tim", Gemini menyala | Interviewer menanyakan apa yang terjadi pada demo setelah itu |
| Sambungan pertama ke Deepgram macet | Awalnya ucapan selama menunggu hilang (BUG-06). Setelah diperbaiki, ucapan ditahan dan tetap terbaca |
| Deepgram mati total | Beralih ke pengenal suara browser. Chrome headless tidak mengenali apa pun di sana, jadi hasil teksnya belum terbukti. Tombol "ketik" tetap ada |
| Firefox | Mode suara aktif dan tersambung. Mikrofon palsunya hanya nada, jadi teksnya belum dites |
