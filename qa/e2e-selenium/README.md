# InterviewBantu E2E: Selenium + JUnit

Proyek tes otomatis untuk web InterviewBantu. Tes ditulis dari sudut pandang **pengguna awam**: orang yang baru pertama kali membuka aplikasi, tidak membaca petunjuk, menekan tombol berkali-kali, memakai tombol Back browser, dan mengetik isian aneh.

## Stack

| Komponen | Versi | Fungsi |
|---|---|---|
| Java | 21 (dikompilasi dengan `release 21`, jalan di JDK 21 ke atas) | Bahasa tes |
| Selenium WebDriver | 4.55.0 | Mengendalikan browser |
| JUnit Jupiter | 6.1.3 | Runner, `@DisplayName`, tes berparameter |
| AssertJ | 3.27.7 | Assertion yang mudah dibaca |
| Jackson | 2.23.1 | Membaca state app dan menulis laporan JSON |
| Maven Surefire | 3.7.0 | Menjalankan tes dan laporan XML/HTML |

Driver browser (geckodriver atau chromedriver) diunduh otomatis oleh Selenium Manager.

## Struktur

```
src/test/java/id/interviewbantu/qa/
  support/    konfigurasi, pembuat browser, penangkap error JS, akses localStorage, screenshot saat gagal
  pages/      Page Object: LandingPage, SetupPage, RoomPage, ReportPage
  explorer/   NaiveUserExplorer (klik acak semua tombol) dan penulis laporan eksplorasi
  tests/      kelas tes
```

| Kelas tes | Isi |
|---|---|
| `LandingPageTest` | Hero, CTA, menu, kartu tipe, FAQ, ganti bahasa, menu HP |
| `SetupWizardTest` | Validasi tiap langkah, tombol kembali, tombol Ubah, radio, tes perangkat |
| `InterviewRoomTest` | Alur menghubungkan, jawaban kosong, follow-up, Ctrl+Enter, tombol kontrol, akhiri sesi, interview penuh sampai laporan |
| `ReportPageTest` | Laporan contoh, cetak, hapus sesi, laporan yang tidak ada |
| `NaiveUserJourneyTest` | Cerita pengguna awam: spam tombol, input aneh, ganti bahasa di tengah jalan, double click, refresh, Back/Forward, Escape, klik di luar dialog, URL acak, keyboard saja |
| `ExploratoryClickAllTest` | Penjelajah mengklik semua tombol di setiap halaman dalam urutan acak |

## Cara menjalankan

1. Jalankan web app di terminal lain:

```bash
pnpm dev:web
```

2. Jalankan semua tes (Firefox headless):

```bash
cd qa/e2e-selenium && mvn test
```

Pilihan lain:

```bash
mvn test -Dtest=NaiveUserJourneyTest
```

```bash
mvn test -Dbrowser=chrome -Dheadless=false
```

```bash
mvn test -DbaseUrl=https://staging.contoh.id -Dseed=42
```

| Property | Default | Keterangan |
|---|---|---|
| `baseUrl` | `http://localhost:5173` | Alamat web yang dites |
| `browser` | `firefox` | `firefox` atau `chrome` |
| `headless` | `true` | `false` untuk melihat browser bergerak |
| `voiceRate` | `6` | Pengali kecepatan suara interviewer, supaya sesi tidak lama |
| `seed` | `20260208` | Seed urutan klik penjelajah. Seed sama, urutan sama |

## Hasil

| Lokasi | Isi |
|---|---|
| `target/surefire-reports/` | Hasil JUnit (XML dan TXT) |
| `target/qa-report/exploration.html` | Laporan klik-semua-tombol: elemen, hasil, tingkat temuan |
| `target/qa-report/exploration.json` | Data yang sama dalam JSON |
| `target/screenshots/` | Screenshot otomatis untuk setiap tes yang gagal |

Laporan HTML JUnit:

```bash
mvn surefire-report:report-only
```

## Cara kerja penjelajah pengguna awam

`NaiveUserExplorer` di setiap halaman:

1. Mencari semua yang terlihat bisa diklik: tombol, link, radio, checkbox, label.
2. Memilih satu secara acak (seed tetap), mengklik, lalu menunggu animasi.
3. Membandingkan keadaan sebelum dan sesudah klik: URL, teks halaman, status `aria-expanded`/`aria-pressed`/`aria-checked`, posisi gulir, dialog.
4. Jika dialog terbuka, menekan Escape seperti user yang bingung, dan mencatat apakah dialog tertutup.
5. Jika pindah halaman, kembali ke keadaan awal lalu lanjut ke elemen berikutnya.

| Tingkat | Arti | Membuat tes gagal? |
|---|---|---|
| BUG | Error JavaScript, halaman kosong, link ke 404 | Ya |
| WARNING | Tombol tertutup elemen lain, tombol tanpa nama, Escape tidak menutup dialog | Tidak, ditinjau manual |
| INFO | Klik tanpa perubahan terlihat (mungkin tombol mati), link ke luar aplikasi | Tidak |
| OK | Klik menghasilkan perubahan yang wajar | Tidak |

## Catatan teknis

- Mikrofon dan kamera memakai perangkat palsu dari browser. Suara sintesis dimatikan, jadi gerak mulut avatar memakai jadwal waktu. Tes tidak mengeluarkan suara.
- Firefox tidak memberi akses log browser lewat WebDriver, jadi error JavaScript ditangkap dengan skrip kecil yang dipasang setelah halaman dimuat. Error yang terjadi sebelum skrip terpasang tidak tercatat.
- Selector memakai atribut `data-testid` agar tes tidak patah saat desain berubah.
- Data sesi dibaca dari `localStorage` hanya untuk memeriksa hasil. Aksi tetap dilakukan lewat klik dan ketik seperti user.
