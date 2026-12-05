# 08. Roadmap

Status: Draft v0.1

Tidak ada deadline (keputusan user, fokus kualitas). Karena itu roadmap disusun berdasarkan **fase dengan kriteria selesai (exit criteria)**, bukan tanggal.

---

## Fase 0: Fondasi dan Validasi Teknis

Tujuan: membuktikan bahwa percakapan suara terasa natural dan terjangkau.
- Setup monorepo, CI, docker compose lokal.
- Spike voice loop: LiveKit + STT + LLM + TTS dengan prompt sederhana.
- Uji head-to-head STT (minimal 3 vendor) dan TTS (minimal 3 vendor) dengan audio/teks Bahasa Indonesia dan Inggris.
- Rubrik di-encode sebagai data (`packages/rubric`).

Exit criteria:
- Latency p50 di bawah 1,5 dtk dan p95 di bawah 2,5 dtk pada 20 sesi uji.
- Vendor STT dan TTS terpilih dengan data uji tertulis.
- Biaya per sesi terukur.

## Fase 1: MVP Inti (internal / closed alpha)

- Auth, upload CV, input JD, parser.
- Interview Planner + Orchestrator + Interviewer (4 tipe, 3 persona, 2 bahasa).
- Delivery analyzer.
- Evaluator via LLM API + report writer.
- Halaman laporan + riwayat.
- Consent, hapus sesi/akun.
- Observability (Sentry, Langfuse).

Exit criteria:
- 30 sesi uji internal selesai tanpa error kritis.
- Grounding bukti 98% atau lebih.
- Tidak ada pertanyaan diskriminatif di set uji interviewer.

## Fase 2: Validasi Rubrik + Data (berjalan paralel dengan Fase 1)

- Rekrut 1-2 HR mitra (K-26), kompensasi diputuskan di D-13.
- Workshop kalibrasi rubrik, rubrik v1.0 dibekukan (provisional jika baru 1 HR).
- Pipeline data sintetis (Batch API).
- Anotasi gold set HR secara bertahap, hitung reliabilitas.
- Cek lisensi dataset publik.

Exit criteria:
- Jika 2 HR: kappa HR-HR 0,6 atau lebih di dimensi utama. Jika 1 HR: reliabilitas uji ulang tercatat, dan rubrik ditandai provisional.
- Test set terkunci minimal 200 pasangan Q&A berlabel HR.
- Baseline: kappa evaluator API vs HR tercatat.

## Fase 3: Closed Beta + Evaluator Fine-Tune

- Analisis non-verbal (kamera) di browser.
- Subtitle live, grafik progres, rekomendasi latihan.
- Beta tertutup dengan user nyata (fresh graduate + profesional), survei kualitas.
- Fine-tune evaluator (QLoRA) pada 1-2 model kandidat, serving di serverless GPU.
- Gate deployment (03-AI-ARCHITECTURE.md bagian 7.4).

Exit criteria:
- Rating "terasa seperti interview sungguhan" 4,0 atau lebih.
- Evaluator fine-tune lolos gate, atau keputusan tertulis untuk tetap memakai API.

## Fase 4: Public Launch + Monetisasi

- 1 sesi trial + langganan Basic dan Pro via Midtrans (harga dari D-12).
- Kuota, billing, halaman harga.
- Monitoring biaya per sesi vs pendapatan.

## Fase 5: Interviewer Fine-Tune dan Ekspansi (saat traffic dan budget cukup)

- Fine-tune interviewer dengan dialog opt-in terbaik.
- GPU always-on untuk serving realtime.
- Fitur P2: export PDF, input JD dari URL, interview panel, modul edukasi menjawab pertanyaan sensitif, kemungkinan B2B.
