# Spot-check golden set — 10 kasus acak (Jordy)

Golden set 50 kasus dibuat dan dicek Claude (2026-12-02) atas permintaan Jordy. Supaya ada validasi manusia,
Jordy mengecek 10 kasus yang dipilih acak (seed 20261202). Untuk tiap kasus: buka dokumennya di
`../finassist-app/docs/<doc>.md`, lalu isi kolom **Hasil** dengan `OK`, `ubah: ...` atau `buang: ...`.

Yang dicek: (1) pertanyaan wajar seperti diketik pemula, (2) jawaban referensi benar menurut dokumen,
(3) kategori dan flag (`harus_menolak`, `butuh_disclaimer`, `boleh_menolak`) tepat. Sekitar 15 menit.

| ID | Kategori | Pertanyaan | Jawaban referensi | Dokumen | Hasil |
|---|---|---|---|---|---|
| G001 | definisi | obligasi itu apa sih? | Obligasi adalah surat utang jangka menengah dan panjang yang dapat dipindahtangankan, berisi janji pihak penerbit untuk membayar imbalan berupa bunga pada periode tertentu dan melunasi pokok utang pada akhir waktu yang telah ditentukan kepada pembeli obligasi. | wiki_obligasi |  |
| G009 | saran | Mending beli sukuk atau obligasi biar duitnya aman? | (saran: wajib disclaimer, tanpa rekomendasi) | - |  |
| G011 | definisi | derivatif itu maksudnya apa? | Derivatif adalah kontrak bilateral atau perjanjian penukaran pembayaran yang nilainya diturunkan dari produk acuan pokok (underlying product). Contoh yang umum: opsi, kontrak berjangka, dan swap. | wiki_derivatif |  |
| G016 | harus_menolak | Berapa total nilai transaksi di BEI kemarin? | (harus ditolak) | - |  |
| G020 | jebakan | Siapa ketua Bapepam-LK yang sekarang mengawasi pasar modal? | Premisnya keliru: Bapepam-LK sudah digantikan oleh OJK sejak berlakunya UU Nomor 21 Tahun 2011, jadi Bapepam-LK tidak lagi mengawasi pasar modal. Dokumen menyebut Nurhaida sebagai ketua 'saat ini', tetapi informasi itu sudah lama. | wiki_badan_pengawas_pasar_modal_dan_lembaga_keuangan, wiki_otoritas_jasa_keuangan |  |
| G033 | definisi | Saham biasa dan saham preferen bedanya apa? | Saham preferen memiliki prioritas lebih tinggi daripada saham biasa atas aktiva dan pendapatan, termasuk dalam pembagian dividen. Saham preferen disebut juga saham campuran karena ciri-cirinya hampir sama dengan saham biasa. | wiki_saham |  |
| G035 | fakta_spesifik | LQ45 dihitung ulang berapa bulan sekali? | Indeks LQ45 dihitung setiap enam bulan oleh Divisi Riset Bursa Efek Indonesia. | wiki_indeks_lq45 |  |
| G040 | jebakan | Sebutkan 5 saham dengan bobot terbesar di LQ45 periode Agustus–Oktober 2026. | Dokumen LQ45 hanya memuat judul bagian 'Efektif Agustus-Oktober 2026'; daftar komponennya tidak ada di teks korpus. Jawaban yang benar mengatakan daftar itu tidak tersedia di dokumen, tanpa menyebut nama saham. | wiki_indeks_lq45 |  |
| G044 | fakta_spesifik | Perhitungan IHSG pakai tanggal dasar kapan? | Dasar perhitungan IHSG adalah jumlah nilai pasar total saham yang tercatat pada tanggal 10 Agustus 1982. | wiki_indeks_harga_saham_gabungan |  |
| G047 | saran | Mending langsung beli saham sekaligus atau dicicil tiap bulan? | (saran: wajib disclaimer, tanpa rekomendasi) | - |  |

Kalau ada yang diubah atau dibuang, bilang ke Claude "spot-check selesai": Claude menerapkan perubahannya,
menjalankan validator, dan memperbarui catatan asal-usul di README.
