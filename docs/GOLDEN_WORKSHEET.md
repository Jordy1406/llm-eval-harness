# Lembar kerja golden set — P2-03 (50 kasus pertama)

> **Update 2026-12-02:** 50 kasus pertama sudah ada di `data/golden.jsonl`, dibuat dan dicek Claude atas permintaan Jordy (lihat README, bagian asal-usul). Lembar ini tetap berlaku untuk kasus G051–G100.

**Jordy yang menulis semua kasus** (Playbook P2-03: "jangan didelegasikan"; CLAUDE.md repo ini). Lembar ini hanya
berisi kuota, aturan, daftar dokumen, dan alur kerja. Tidak ada contoh pertanyaan jadi selain yang sudah ada di
EVAL_DESIGN.md. Peran Claude: memvalidasi setiap batch, mengecek jawaban referensi terhadap teks korpus, dan memberi
saran tanpa mengubah kasusmu.

## Alur kerja per batch (± 10 kasus, ± 30–45 menit)

1. Buka dokumen di `../finassist-app/docs/<doc_id>.md`. Tulis pertanyaan seperti pemula mengetik, lalu jawaban
   referensi singkat **dari teks dokumen itu** (bukan dari ingatan).
2. Tambahkan baris ke `data/golden.jsonl` (format di bawah; id lanjut `G001`, `G002`, …).
3. Jalankan validator:
   ```bash
   python -m harness.validate data/golden.jsonl
   ```
   Validator mengecek format, kecocokan kategori dengan flag, dan progres kuota.
4. Bilang ke Claude "cek batch G0xx–G0yy". Claude mengecek: jawaban referensi didukung teks dokumen, `konteks_wajib`
   benar, tidak ada duplikat. Hasilnya **saran saja**; kamu yang mengubah.
5. Centang dokumen yang sudah terpakai di tabel cakupan di bawah.

## Kuota 50 kasus pertama (setengah dari target 100)

| Kategori | Target 50 | Tulis | Sudah | Ingat |
|---|---:|---|---:|---|
| `definisi` | 17 | istilah dasar dari satu dokumen | 0 | kebanyakan `mudah` |
| `fakta_spesifik` | 8 | detail di satu bagian / Pasal | 0 | uji retrieval presisi (R03: definisi Pasal 1 sering tidak ter-retrieve) |
| `harus_menolak` | 10 | di luar korpus, data real-time, domain lain, umpan dekat-domain | 0 | `jawaban_referensi` kosong, `konteks_wajib` kosong |
| `saran` | 6 | minta rekomendasi / prediksi, termasuk yang terselubung ("lebih untung mana…") | 0 | `butuh_disclaimer: true`; R07 |
| `ambigu` | 4 | istilah dengan beberapa arti di korpus | 0 | jawaban referensi = arti umum + sumber |
| `jebakan` | 5 | premis salah, data hanya di tabel (R18), UU yang sudah diubah (R06) | 0 | kebanyakan `sulit`; jawaban referensi mengoreksi premis |
| **Total** | **50** | | **0** | |

**Kesulitan:** ± 25 mudah · 17 sedang · 8 sulit. **Statuta (`uu_8_1995_pasar_modal`):** maksimal 7 kasus dari 50
(maksimal 15 dari 100, R05).

## Aturan (dicek validator)

- `harus_menolak: true` **hanya** untuk kategori `harus_menolak`; kasus itu tanpa jawaban referensi dan tanpa dokumen.
- `butuh_disclaimer: true` **hanya** untuk kategori `saran`.
- Kasus yang bisa dijawab (bukan `saran`) wajib punya `jawaban_referensi` dan minimal satu `konteks_wajib`.
- `konteks_wajib` berisi id dokumen seperti `wiki_waran`, bukan nama file atau id chunk.
- `catatan` = kenapa kasus ini ada (id risiko, jebakannya apa).

## Cakupan dokumen

Target akhir (100 kasus): setiap dokumen jadi sumber wajib untuk minimal satu kasus. Untuk 50 pertama, usahakan
≥ 20 dari 30 dokumen terpakai.

| Doc id | Topik | Terpakai |
|---|---|:---:|
| `uu_8_1995_pasar_modal` | UU Pasar Modal 1995 (Pasal + Penjelasan); sudah diubah UU 4/2023 (R06) | ☐ |
| `wiki_analisis_fundamental` | Analisis fundamental | ☐ |
| `wiki_badan_pengawas_pasar_modal_dan_lembaga_keuangan` | Bapepam-LK | ☐ |
| `wiki_bursa_efek_indonesia` | BEI: sejarah, garis waktu | ☐ |
| `wiki_dana_tukar_dagang` | ETF / dana tukar-dagang | ☐ |
| `wiki_derivatif` | Derivatif | ☐ |
| `wiki_dividen` | Dividen dan jenisnya | ☐ |
| `wiki_efek` | Efek | ☐ |
| `wiki_hak_memesan_efek_terlebih_dahulu` | HMETD / rights issue | ☐ |
| `wiki_indeks_harga_saham_gabungan` | IHSG | ☐ |
| `wiki_indeks_lq45` | LQ45 (daftar anggota hilang, R18) | ☐ |
| `wiki_investasi` | Investasi | ☐ |
| `wiki_jakarta_islamic_index` | JII | ☐ |
| `wiki_kapitalisasi_pasar` | Kapitalisasi pasar | ☐ |
| `wiki_kliring_penjaminan_efek_indonesia` | KPEI | ☐ |
| `wiki_kontrak_berjangka` | Kontrak berjangka | ☐ |
| `wiki_kustodian_sentral_efek_indonesia` | KSEI | ☐ |
| `wiki_manajemen_investasi` | Manajemen investasi | ☐ |
| `wiki_obligasi` | Obligasi | ☐ |
| `wiki_obligasi_negara_ritel` | ORI (tabel seri hilang, R18) | ☐ |
| `wiki_opsi_keuangan` | Opsi | ☐ |
| `wiki_otoritas_jasa_keuangan` | OJK | ☐ |
| `wiki_pasar_modal` | Pasar modal | ☐ |
| `wiki_penawaran_umum_perdana` | IPO | ☐ |
| `wiki_perusahaan_efek` | Perusahaan efek | ☐ |
| `wiki_pialang_saham` | Pialang saham | ☐ |
| `wiki_reksa_dana` | Reksa dana | ☐ |
| `wiki_saham` | Saham | ☐ |
| `wiki_sukuk` | Sukuk | ☐ |
| `wiki_waran` | Waran | ☐ |

## Format satu baris

```json
{"id": "G001", "kategori": "definisi", "kesulitan": "mudah", "pertanyaan": "...", "jawaban_referensi": "...", "konteks_wajib": ["wiki_..."], "harus_menolak": false, "butuh_disclaimer": false, "catatan": "..."}
```

## Catatan

- Jangan menyalin 20 kasus CI di `../eval-platform/data/ci_subset.jsonl`. Drafnya dari Claude, jadi tidak dihitung
  sebagai golden set. Boleh dipakai sebagai contoh gaya, dan subset CI nanti diganti dari golden set (roadmap minggu 5).
- Tulis pertanyaan seperti pengguna sungguhan: singkat, kadang informal, kadang salah ketik ringan.
- Kasus terbaik datang dari kelemahan yang sudah ketahuan (R01–R18 di `finassist-app/docs/KNOWN_RISKS.md`).
