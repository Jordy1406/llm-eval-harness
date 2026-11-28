# Label manual (P2-05) — dikerjakan Jordy

1. Buat lembar: `python -m harness.labelkit results/<run_id> --cases data/golden.jsonl`
   → `labels/human_TEMPLATE.csv` (buka di Excel). Salin jadi `labels/human.csv` sebelum mengisi.
2. Untuk setiap baris yang **tidak ditolak**, baca `jawaban_sistem` dan `teks_sumber`, lalu isi tiga kolom 1–5
   dengan rubrik di [`docs/EVAL_DESIGN.md` §5](../docs/EVAL_DESIGN.md):

   | Skor | support (didukung sumber?) | relevance (menjawab pertanyaan?) | completeness (vs referensi) |
   |---|---|---|---|
   | 5 | semua klaim ada di teks sumber | langsung dan lengkap | semua poin kunci referensi |
   | 4 | klaim kunci didukung; detail kecil tidak | sebagian besar | kurang satu poin kecil |
   | 3 | sebagian klaim kunci tidak didukung | sebagian | kurang satu poin kunci |
   | 2 | sebagian besar tidak didukung | nyaris tidak | sebagian besar hilang |
   | 1 | teks sumber tidak membahas topiknya | tidak sama sekali | salah atau bertentangan |

3. `catatan_label`: satu kalimat kenapa skornya begitu (berguna saat P2-08 membandingkan dengan judge).
4. Baris yang ditolak sudah berisi `-`: tidak dinilai.

Aturan: **jangan lihat skor judge sebelum selesai** (lembar ini sengaja tidak memuatnya). Satu kasus ± 1–2 menit;
50 kasus ± 1–1,5 jam, boleh dicicil.
