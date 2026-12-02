# CLAUDE.md — llm-eval-harness (P2, proyek inti)

## KONTEKS
Repo ini bagian dari portofolio AI Quality Engineer milik Jordy (sementara di akun GitHub `Jordy1406`; target org
`finassist-quality`). Sistem target bernama **FinAssist ID** (repo `finassist-app`): chatbot RAG atas 30 dokumen publik
pasar modal (Bahasa Indonesia) + agent dengan tools ke MOCK broker (data fiktif).

- **Repo ini:** P2 — LLM Eval Harness.
- **Tujuan:** merancang metrik dan sistem evaluasi, bukan sekadar menjalankan library.
- **MINIMUM:** 100 kasus golden set per kategori & kesulitan (termasuk yang harus ditolak); rubrik 1–5; metrik RAG
  (faithfulness, relevancy, context precision/recall); judge dikalibrasi vs 50 label manual Jordy (Cohen's kappa);
  bandingkan 2 konfigurasi; analisis error.
- **STRETCH:** 200 kasus, 3 konfigurasi, confidence interval/bootstrap, taksonomi error, laporan HTML.
- **Selesai jika:** satu perintah → laporan perbandingan + rekomendasi; artikel teknis.
- **Input:** `finassist-app/docs/KNOWN_RISKS.md`, `ai-app-tests/docs/bugs/` (BUG-001..003), `ai-app-tests/tests/judge.py`.

## STACK
Python 3.12, pytest, Pydantic, httpx, promptfoo (Node 26), Ragas atau DeepEval (dipilih di P2-06). **Judge = model lokal via Ollama**
(keputusan Jordy 2026-11-14, budget Rp0; Claude API tidak dipakai). Model judge dipilih di P2-08 dari kandidat lokal
berdasarkan Cohen's kappa vs label manual Jordy.

## CARA RUN
```bash
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
python -m harness.validate data/golden.jsonl   # cek format + progres distribusi
python -m harness.run data/golden.jsonl --label baseline   # butuh finassist-app jalan di :8000
pytest
```

## ATURAN
- Jelaskan rencana dulu, tunggu persetujuan, baru tulis kode.
- 1 sesi = 1 fitur = 1 commit/PR kecil. Pesan commit format Conventional Commits.
- Kerjakan MINIMUM dulu; STRETCH hanya jika diminta.
- Jangan tambah dependency tanpa alasan; catat di README jika menambah.
- Data hanya publik atau fiktif. Rahasia hanya di `.env` (dan `.env` di `.gitignore`).
- **Perubahan 2026-12-02 (keputusan Jordy):** 50 kasus golden set pertama dibuat dan dicek Claude atas permintaan Jordy,
  dengan spot-check Jordy pada 10 kasus acak (`docs/SPOTCHECK.md`); asal-usul ini wajib ditulis jujur di README.
  **Label manual (P2-05) tetap hanya oleh Jordy**: kalibrasi judge terhadap label buatan AI tidak bermakna.
- **Dataset, rubrik, label manual, dan analisis error dikerjakan/diputuskan Jordy.** Claude boleh mengusulkan draf
  yang ditandai jelas sebagai draf, tapi tidak menulis golden set atau label atas nama Jordy (P2-03, P2-05).
- Angka di README dan laporan harus berasal dari output run nyata dan menyebut sumbernya.
- Setelah tiap fitur: jalankan test, laporkan hasil (termasuk yang gagal), usulkan pesan commit.
