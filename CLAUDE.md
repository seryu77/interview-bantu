# InterviewBantu: Project Instructions

- Baca `docs/` sebelum mengubah fitur. Keputusan produk ada di `docs/09-DECISIONS-AND-OPEN-QUESTIONS.md`; jangan mengasumsikan jawaban untuk item di bagian "Pertanyaan Terbuka", tanyakan ke user.
- Rubrik penilaian adalah sumber kebenaran tunggal: `docs/04-SCORING-RUBRIC.md` (nanti di-encode di `packages/rubric`). Evaluator, frontend, dan pipeline anotasi harus memakai versi rubrik yang sama.
- Audio dan video user tidak boleh disimpan di mana pun.
- Bahasa UI dan dokumen: Bahasa Indonesia, dengan dukungan Bahasa Inggris di produk.
- Jangan gunakan karakter em dash di UI, copy, maupun dokumen.
- Tooling: pnpm workspaces (frontend), uv workspace (Python), Supabase CLI (Postgres + Auth lokal). Command harian ada di `package.json` root dan README.
- LLM: Gemini untuk semua peran (K-33), tanpa Claude. Tier gratis hanya untuk data tiruan; user nyata butuh tier berbayar (D-14). Vendor STT/TTS belum diputuskan (D-03).
