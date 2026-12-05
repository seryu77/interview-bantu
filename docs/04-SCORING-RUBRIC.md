# 04. Matriks Penilaian (Scoring Rubric) InterviewBantu

Status: Draft v0.1 (disusun dari riset publik, WAJIB divalidasi oleh HR mitra sebelum dipakai untuk training model)
Pemilik: Product + HR Advisor

---

## 1. Dasar dan Sumber

Rubrik ini tidak mengarang skala sendiri. Ia menggabungkan praktik yang sudah dipakai luas di structured interview:

| Prinsip | Sumber | Dampak ke desain kita |
|---|---|---|
| Pertanyaan dan kriteria yang sama untuk semua kandidat di role yang sama | Google re:Work, Structured Interviewing | Setiap sesi punya "interview plan" yang tetap per tipe + level, AI tidak improvisasi kriteria |
| Rating dipasang ke perilaku yang bisa diamati (behaviorally anchored), bukan label kosong | SHRM, DEWR Australia, Indeed | Setiap skor 1-4 punya deskripsi anchor dan contoh |
| Skor dari tingkat kemampuan per kompetensi, bobot harus bisa dijelaskan | US OPM | Bobot per tipe interview ditulis eksplisit di dokumen ini |
| 4 atribut umum: cognitive ability, role-related knowledge, leadership, culture/values | Google re:Work (daftar atribut dari sumber pihak ketiga, perlu dicek) | Dipetakan ke dimensi A4, A5, A9, A7 |
| Rubrik technical 4 dimensi skala 1-4: problem solving, pengetahuan, komunikasi, verifikasi | Tech Interview Handbook, Exponent, Pitchnhire | Dimensi T1-T4 untuk interview technical lisan |
| Rekomendasi hire dicatat terpisah dari skor kompetensi | Pitchnhire, praktik FAANG | "Simulated hiring signal" dihitung terpisah dari skor |
| Hindari menilai "fit" atau kepribadian yang tidak terkait pekerjaan | Google re:Work | Tidak ada dimensi "kepribadian", "vibe", atau aksen |

Referensi lengkap ada di bagian 9.

---

## 2. Skala

Skala genap 1-4 dipakai supaya penilai (AI maupun HR) tidak "aman di tengah".

| Skor | Label | Arti umum |
|---|---|---|
| 1 | Kurang (Poor) | Tidak menjawab, tidak relevan, atau menunjukkan red flag |
| 2 | Campuran (Mixed) | Sebagian relevan, tapi dangkal, tidak spesifik, atau butuh banyak pancingan |
| 3 | Baik (Good) | Relevan, terstruktur, ada bukti spesifik. Standar "lolos" untuk level yang dipilih |
| 4 | Sangat Baik (Excellent) | Spesifik, terukur, reflektif, melebihi ekspektasi level |
| N/A | Tidak teramati | Dimensi ini tidak muncul di sesi. Tidak dihitung, tidak dianggap 0 |

Aturan penting:
- Skor selalu relatif terhadap **level yang dipilih user** (Junior / Mid / Senior). Jawaban yang "3" untuk Junior bisa "2" untuk Senior.
- Setiap skor WAJIB disertai **bukti (kutipan transkrip)**. Skor tanpa bukti dianggap tidak valid dan tidak ditampilkan.

---

## 3. Dimensi Penilaian

Ada tiga kelompok: Konten (apa yang dikatakan), Delivery (cara bicara), Non-verbal (bahasa tubuh dari kamera).

### 3.A Konten

**A1. Relevansi jawaban**
- 1: Tidak menjawab pertanyaan atau melenceng jauh.
- 2: Menyentuh topik tapi berputar-putar, inti jawaban baru muncul setelah dipancing.
- 3: Langsung menjawab inti pertanyaan.
- 4: Menjawab inti, lalu mengaitkan ke kebutuhan role atau perusahaan tanpa diminta.

**A2. Struktur (STAR untuk behavioral)**
- 1: Tidak ada alur. Situasi, aksi, hasil tercampur atau hilang.
- 2: Ada situasi dan aksi, tapi hasil tidak disebut atau sangat umum ("hasilnya bagus").
- 3: Situation, Task, Action, Result lengkap dan runtut.
- 4: STAR lengkap ditambah refleksi (apa yang dipelajari / akan dilakukan berbeda).

**A3. Bukti dan dampak**
- 1: Klaim tanpa contoh ("saya orangnya teliti").
- 2: Ada contoh tapi umum, peran pribadi kabur ("kami mengerjakan...").
- 3: Contoh spesifik, peran pribadi jelas ("saya yang...").
- 4: Contoh spesifik dengan dampak terukur (angka, waktu, persentase, skala).

**A4. Pengetahuan role (role-related knowledge)**
- 1: Konsep dasar role salah atau tidak dikenal.
- 2: Paham istilah, tapi tidak bisa menjelaskan kapan/mengapa dipakai.
- 3: Menjelaskan konsep dengan benar dan memberi contoh penerapan.
- 4: Membandingkan alternatif, menyebut trade-off, dan batasan.

**A5. Problem solving / cara berpikir**
- 1: Langsung menjawab tanpa memahami masalah, atau menyerah.
- 2: Ada pendekatan tapi lompat-lompat, asumsi tidak disebut.
- 3: Klarifikasi masalah, memecah jadi langkah, menyebut asumsi.
- 4: Langkah 3 ditambah mengevaluasi beberapa opsi dan memilih dengan alasan.

**A6. Kecocokan dengan JD (job fit, berbasis requirement)**
- 1: Tidak bisa mengaitkan pengalaman dengan requirement JD.
- 2: Mengaitkan sebagian kecil requirement.
- 3: Mengaitkan pengalaman dengan sebagian besar requirement utama.
- 4: Mengaitkan dengan requirement utama dan menunjukkan nilai tambah di luar JD.
- Catatan: ini kecocokan **skill dan pengalaman**, bukan "culture fit" atau kepribadian.

**A7. Motivasi dan pemahaman perusahaan/role**
- 1: Tidak tahu kenapa melamar, atau alasan hanya gaji/"butuh kerja".
- 2: Alasan generik yang bisa dipakai untuk perusahaan mana pun.
- 3: Alasan spesifik terkait role/produk/industri.
- 4: Alasan spesifik + kaitan jelas dengan rencana karier.

**A8. Self-awareness dan growth**
- 1: Menyalahkan orang lain, atau tidak bisa menyebut kelemahan.
- 2: Kelemahan klise ("saya perfeksionis") tanpa langkah perbaikan.
- 3: Kelemahan nyata + langkah perbaikan yang sudah dilakukan.
- 4: Kelemahan nyata + perbaikan + bukti hasilnya.

**A9. Kolaborasi dan kepemimpinan**
- 1: Konflik diceritakan dengan menyalahkan, tidak ada inisiatif.
- 2: Bekerja dalam tim tapi pasif, inisiatif hanya jika diminta.
- 3: Contoh inisiatif atau menyelesaikan konflik dengan cara konstruktif.
- 4: Memengaruhi orang lain tanpa otoritas formal, dengan hasil terukur.

**A10. Pertanyaan balik ke interviewer** (hanya di sesi yang punya segmen "ada pertanyaan?")
- 1: "Tidak ada pertanyaan".
- 2: Pertanyaan yang jawabannya ada di JD/website (gaji/cuti di sesi pertama juga dianggap 2).
- 3: Pertanyaan tentang tim, ekspektasi, atau tantangan role.
- 4: Pertanyaan yang menunjukkan riset dan pemikiran strategis.

### 3.T Technical (khusus interview Technical lisan)

**T1. Pemahaman masalah dan klarifikasi**: 1 langsung menjawab tanpa klarifikasi, 4 menanyakan batasan, skala, dan edge case sebelum menjawab.
**T2. Kebenaran dan kedalaman teknis**: 1 salah konsep, 4 benar, mendalam, menyebut trade-off.
**T3. Komunikasi teknis**: 1 penuh jargon tanpa penjelasan, 4 menyederhanakan dan mengecek pemahaman lawan bicara (anchor diambil dari contoh Holloway/Indeed).
**T4. Verifikasi dan edge case**: 1 tidak pernah memeriksa jawaban sendiri, 4 proaktif menguji jawaban dengan kasus ekstrem dan menyebut risiko.

Catatan: MVP tidak ada live coding. Technical = tanya jawab konsep, studi kasus, dan system/process design secara lisan.

### 3.D Delivery (cara bicara)

Sebagian diukur otomatis dari audio dan timestamp STT (lihat 03-AI-ARCHITECTURE.md bagian 5), lalu dipetakan ke skor:

**D1. Kejelasan dan keringkasan**
- 1: Sulit diikuti, kalimat tidak selesai.
- 2: Bisa diikuti tapi bertele-tele.
- 3: Jelas dan to the point.
- 4: Jelas, ringkas, dan memakai ringkasan di awal ("ada dua alasan...").

**D2. Kelancaran** (dihitung + dinilai)
- Metrik: filler words per menit, jeda panjang (lebih dari 3 detik di tengah jawaban), pengulangan.
- Filler words Bahasa Indonesia: "eh", "em", "emm", "anu", "apa namanya", "kayak", "gitu", "jadi" (berulang di awal kalimat). Bahasa Inggris: "um", "uh", "like", "you know", "basically", "actually" (berulang).
- Ambang batas awal (placeholder, akan dikalibrasi dari data): skor 4 kurang dari 2 filler/menit, skor 3 2-4, skor 2 5-8, skor 1 lebih dari 8.

**D3. Kecepatan bicara**
- Metrik: kata per menit (WPM). Rentang nyaman sementara 110-160 WPM, perlu dikalibrasi untuk Bahasa Indonesia.
- Skor turun jika terlalu cepat atau terlalu lambat secara konsisten.

**D4. Manajemen durasi jawaban**
- Target sementara: jawaban behavioral 60-120 detik, screening 30-90 detik, technical boleh lebih panjang.
- 1: hampir selalu kurang dari 15 detik atau lebih dari 4 menit. 4: hampir selalu di rentang target.

**D5. Kepercayaan diri (dari bahasa)**
- 1: Banyak penyangkalan diri ("mungkin saya salah ya, tapi..."), jawaban menggantung.
- 4: Tegas tanpa arogan, mengakui ketidaktahuan dengan jujur dan tetap menawarkan pendekatan.

### 3.N Non-verbal (kamera, opsional)

Dihitung di browser dari landmark wajah dan pose, hanya angka agregat yang dikirim ke server (lihat 07-PRIVACY-SECURITY.md).

| Dimensi | Metrik | Catatan |
|---|---|---|
| N1. Kontak mata (proxy) | % waktu pandangan mengarah ke kamera/layar | Proxy kasar. Tidak menilai orang dengan kondisi mata/neurodivergen sebagai buruk: user bisa mematikan |
| N2. Postur dan stabilitas | Pergerakan kepala/bahu berlebihan, posisi di frame | Hanya saran, bukan penalti besar |
| N3. Ekspresi | Variasi ekspresi (tidak datar sepanjang sesi) | Tidak menilai "senyum" sebagai keharusan |

Aturan: kelompok Non-verbal bobotnya kecil (maksimal 10%), selalu bisa dimatikan, dan **tidak pernah** dipakai sebagai satu-satunya alasan skor rendah.

---

## 4. Bobot per Tipe Interview

Bobot dalam persen per kelompok/dimensi. Dimensi N/A dibuang lalu bobot dinormalisasi ulang.

| Dimensi | HR/Screening | Behavioral (STAR) | Technical lisan | User/Final |
|---|---|---|---|---|
| A1 Relevansi | 10 | 8 | 5 | 8 |
| A2 Struktur STAR | 5 | 18 | - | 10 |
| A3 Bukti & dampak | 8 | 18 | 5 | 14 |
| A4 Pengetahuan role | 5 | - | - | 10 |
| A5 Problem solving | - | 5 | - | 8 |
| A6 Kecocokan JD | 15 | 8 | 5 | 12 |
| A7 Motivasi | 15 | 3 | - | 8 |
| A8 Self-awareness | 7 | 10 | - | 5 |
| A9 Kolaborasi/leadership | 5 | 12 | - | 10 |
| A10 Pertanyaan balik | 5 | - | - | 5 |
| T1-T4 Technical | - | - | 60 (15 tiap T) | - |
| D1-D5 Delivery | 20 | 13 | 20 | 5 |
| N1-N3 Non-verbal | 5 (jika aktif) | 5 (jika aktif) | 5 (jika aktif) | 5 (jika aktif) |
| **Total** | 100 | 100 | 100 | 100 |

Bobot di atas adalah usulan awal. Harus direview HR mitra, dan alasan setiap perubahan dicatat (mengikuti prinsip OPM).

---

## 5. Perhitungan Skor

1. **Skor per jawaban**: evaluator menilai setiap pasangan pertanyaan-jawaban hanya pada dimensi yang relevan untuk pertanyaan itu (ditentukan di interview plan).
2. **Skor per dimensi**: rata-rata skor jawaban di dimensi tersebut, dibulatkan ke 0,5 terdekat untuk tampilan.
3. **Skor sesi (0-100)**: `sum(bobot_i * (skor_i - 1) / 3) / sum(bobot_i) * 100`, hanya untuk dimensi yang bukan N/A.
4. **Readiness level** (ditampilkan ke user):
   - 0-39: Perlu banyak latihan
   - 40-59: Berkembang
   - 60-79: Siap dengan catatan
   - 80-100: Sangat siap
5. **Simulated hiring signal** (dihitung terpisah, bukan dari rata-rata saja):
   - Strong No / No / Yes / Strong Yes.
   - Aturan: jika ada dimensi utama tipe itu (bobot 10% atau lebih) bernilai 1, sinyal maksimal "No", walau total skor tinggi.
   - Ditampilkan dengan disclaimer: "Ini simulasi, bukan prediksi keputusan perusahaan sungguhan."

---

## 6. Red Flags (ditandai terpisah, tidak hanya menurunkan skor)

- Menjelekkan atasan/perusahaan lama secara personal.
- Klaim yang kontradiktif dengan jawaban sebelumnya atau dengan CV yang diupload.
- Tidak bisa menjelaskan pekerjaan yang ditulis sendiri di CV.
- Menyebut informasi rahasia perusahaan sebelumnya.

---

## 7. Hal yang TIDAK Boleh Dinilai (fairness)

Evaluator dan interviewer dilarang menilai atau menanyakan:
- Aksen, dialek daerah, atau logat (yang dinilai hanya kejelasan).
- Agama, suku, status pernikahan, rencana punya anak, usia, penampilan fisik, disabilitas, orientasi seksual, afiliasi politik.
- "Culture fit" dalam arti kemiripan pribadi.
- Kualitas mikrofon/kamera atau latar belakang ruangan.

Catatan konteks Indonesia: pertanyaan seperti agama atau status menikah masih sering muncul di interview sungguhan. Aplikasi tidak akan menanyakannya, tapi modul edukasi (P2) bisa mengajarkan cara merespons dengan sopan jika ditanya.

---

## 8. Proses Validasi Rubrik dengan HR (wajib sebelum training)

Keputusan K-26: mulai dengan 1-2 HR, ditambah nanti (target jangka panjang 3-5 HR dari korporat, startup, dan agency).

1. Workshop kalibrasi: review dimensi, anchor, dan bobot. Catat semua perubahan beserta alasannya.
2. HR menilai 30 transkrip yang sama secara independen.
3. Ukur reliabilitas:
   - **Jika 2 HR:** kesepakatan antar-penilai (quadratic weighted kappa / ICC). Target awal kappa 0,6 atau lebih per dimensi.
   - **Jika baru 1 HR:** uji ulang (HR yang sama menilai ulang 30 transkrip setelah 2 minggu tanpa melihat skor lama), ditambah kesepakatan HR vs skor teacher model. Ini lebih lemah dari kappa antar-HR, jadi rubrik dianggap "v1.0-provisional" sampai HR kedua bergabung.
4. Dimensi dengan kesepakatan rendah: perjelas anchor, ulangi langkah 2-3.
5. Hasil akhir = rubrik v1.0 yang dibekukan (versioned) dan dipakai untuk anotasi dataset.

---

## 9. Referensi

- [Google re:Work: A guide to structured interviewing](https://rework.withgoogle.com/intl/en/guides/a-guide-to-structured-interviewing-for-better-hiring-practices)
- [Google re:Work: Use structured interviewing](https://rework.withgoogle.com/en/guides/hiring-use-structured-interviewing)
- [SHRM: Build consistent hiring decisions with job interview rating scales](https://www.shrm.org/in/topics-tools/news/talent-acquisition/build-consistent-hiring-decisions-with-job-interview-rating-scal)
- [US OPM: How do I score a structured interview](https://opm.gov/frequently-asked-questions/assessment-policy-faq/structured-interviews/how-do-i-score-a-structured-interview-how-do-i-assign-points-to-the-content-areas-and-rating-scale)
- [DEWR Australia: Interviewing employees](https://www.dewr.gov.au/id/employing-and-supporting-women-your-organisation/inclusive-recruitment/selection/interviewing-employees)
- [AIHR: Interview rubric](https://www.aihr.com/blog/interview-rubric/)
- [Indeed: Interview rubrics](https://www.indeed.com/hire/c/info/interview-rubrics)
- [Tech Interview Handbook: Coding signals](https://www.techinterviewhandbook.org/coding-signals/)
- [Exponent: Google coding interview rubric](https://www.tryexponent.com/blog/google-coding-interview-rubric)
- [Pitchnhire: Technical interview rubric template](https://www.pitchnhire.com/templates/technical-interview-rubric-template)
- [Holloway: Building rubrics](https://holloway.com/g/technical-recruiting-hiring/sections/building-rubrics)
