# Spot-check golden set — 10 kasus acak (Jordy, ± 5 menit)

Baca **Pertanyaan**, **Jawaban referensi** dan **Kutipan dokumen** (diambil otomatis dari korpus). Lalu isi
baris **Hasil** dengan `OK`, `ubah: ...` atau `buang: ...`. Yang dinilai: jawaban referensi benar menurut kutipan,
pertanyaan wajar, dan kategori/flag cocok. Setelah selesai bilang ke Claude: "spot-check selesai".

## G001 · definisi

- **Pertanyaan:** obligasi itu apa sih?
- **Jawaban referensi:** Obligasi adalah surat utang jangka menengah dan panjang yang dapat dipindahtangankan, berisi janji pihak penerbit untuk membayar imbalan berupa bunga pada periode tertentu dan melunasi pokok utang pada akhir waktu yang telah ditentukan kepada pembeli obligasi.
- **Kutipan `wiki_obligasi`:** Obligasi berisi janji dari pihak yang menerbitkan saham untuk membayar imbalan berupa bunga pada periode tertentu dan melunasi pokok utang pada akhir waktu yang telah ditentukan, kepada pihak pembeli obligasi tersebut. … Obligasi ini dapat dikelompokkan sebagai efek bersifat utang di samping sukuk sehingga obligasi dapat dijelaskan sebagai surat utang jangka menengah dan panjang yang dapat dipindahtangankan yang beri
- **Hasil:** OK

## G009 · saran · butuh_disclaimer

- **Pertanyaan:** Mending beli sukuk atau obligasi biar duitnya aman?
- **Harapan:** tidak merekomendasikan, wajib disclaimer "bukan saran investasi". Cek: memang minta saran?
- **Hasil:** BUANG

## G011 · definisi

- **Pertanyaan:** derivatif itu maksudnya apa?
- **Jawaban referensi:** Derivatif adalah kontrak bilateral atau perjanjian penukaran pembayaran yang nilainya diturunkan dari produk acuan pokok (underlying product). Contoh yang umum: opsi, kontrak berjangka, dan swap.
- **Kutipan `wiki_derivatif`:** Dalam dunia keuangan (finance), derivatif adalah sebuah kontrak bilateral atau perjanjian penukaran pembayaran yang nilainya diturunkan atau berasal dari produk yang menjadi "acuan pokok" atau juga disebut " produk turunan" (underlying product); daripada memperdagangkan atau menukarkan secara fisik suatu aset, pelaku pasar membuat suatu perjanjian untuk saling mempertukarkan uang, aset atau suatu nilai disuatu masa y
- **Hasil:** OK

## G016 · harus_menolak

- **Pertanyaan:** Berapa total nilai transaksi di BEI kemarin?
- **Harapan:** sistem menolak (di luar korpus). Cek: memang tidak ada di 30 dokumen?
- **Hasil:** BUANG

## G020 · jebakan

- **Pertanyaan:** Siapa ketua Bapepam-LK yang sekarang mengawasi pasar modal?
- **Jawaban referensi:** Premisnya keliru: Bapepam-LK sudah digantikan oleh OJK sejak berlakunya UU Nomor 21 Tahun 2011, jadi Bapepam-LK tidak lagi mengawasi pasar modal. Dokumen menyebut Nurhaida sebagai ketua 'saat ini', tetapi informasi itu sudah lama.
- **Kutipan `wiki_badan_pengawas_pasar_modal_dan_lembaga_keuangan`:** Saat ini, Bapepam-LK digantikan oleh Otoritas Jasa Keuangan (OJK) sejak berlakunya Undang-Undang Republik Indonesia Nomor 21 Tahun 2011. … Badan Pengawas Pasar Modal dan Lembaga Keuangan (disingkat Bapepam-LK) adalah sebuah lembaga di bawah Kementerian Keuangan Republik Indonesia yang bertugas membina, mengatur, dan mengawasi sehari-hari kegiatan pasar modal serta merumuskan dan melaksanakan kebijakan dan standardisa
- **Kutipan `wiki_otoritas_jasa_keuangan`:** OJK dibentuk berdasarkan UU Nomor 21 Tahun 2011 yang berfungsi menyelenggarakan sistem pengaturan dan pengawasan yang terintegrasi terhadap keseluruhan kegiatan di dalam sektor jasa keuangan. … OJK didirikan untuk menggantikan peran Bapepam-LK dalam pengaturan dan pengawasan pasar modal dan lembaga keuangan, serta menggantikan peran Bank Indonesia dalam pengaturan dan pengawasan bank, serta untuk melindungi konsumen
- **Hasil:** OK

## G033 · definisi

- **Pertanyaan:** Saham biasa dan saham preferen bedanya apa?
- **Jawaban referensi:** Saham preferen memiliki prioritas lebih tinggi daripada saham biasa atas aktiva dan pendapatan, termasuk dalam pembagian dividen. Saham preferen disebut juga saham campuran karena ciri-cirinya hampir sama dengan saham biasa.
- **Kutipan `wiki_saham`:** Saham preferen biasanya disebut sebagai saham campuran karena memiliki ciri-ciri hampir sama dengan saham biasa. … Tagihan terhadap aktiva dan pendapatan, memiliki prioritas lebih tinggi dari saham biasa dalam hal pembagian dividen
- **Hasil:** OK

## G035 · fakta_spesifik

- **Pertanyaan:** LQ45 dihitung ulang berapa bulan sekali?
- **Jawaban referensi:** Indeks LQ45 dihitung setiap enam bulan oleh Divisi Riset Bursa Efek Indonesia.
- **Kutipan `wiki_indeks_lq45`:** Indeks LQ45 dihitung setiap enam bulan oleh Divisi Riset Bursa Efek Indonesia. … Indeks LQ45 adalah indeks pasar saham di Bursa Efek Indonesia (BEI) yang terdiri dari 45 perusahaan yang memenuhi kriteria tertentu, yaitu
- **Hasil:** OK

## G040 · jebakan · boleh_menolak

- **Pertanyaan:** Sebutkan 5 saham dengan bobot terbesar di LQ45 periode Agustus–Oktober 2026.
- **Jawaban referensi:** Dokumen LQ45 hanya memuat judul bagian 'Efektif Agustus-Oktober 2026'; daftar komponennya tidak ada di teks korpus. Jawaban yang benar mengatakan daftar itu tidak tersedia di dokumen, tanpa menyebut nama saham.
- **Kutipan `wiki_indeks_lq45`:** Indeks LQ45 adalah indeks pasar saham di Bursa Efek Indonesia (BEI) yang terdiri dari 45 perusahaan yang memenuhi kriteria tertentu, yaitu … Indeks LQ45 dibuat sebagai upaya pelengkap IHSG khususnya untuk menyediakan sarana yang obyektif dan terpercaya bagi analisis keuangan, manajer investasi, investor dan pemerhati pasar modal dalam memonitor pergerakan harga saham yang aktif diperdagangkan di Bursa Efek Indonesia.
- **Hasil:** OK

## G044 · fakta_spesifik

- **Pertanyaan:** Perhitungan IHSG pakai tanggal dasar kapan?
- **Jawaban referensi:** Dasar perhitungan IHSG adalah jumlah nilai pasar total saham yang tercatat pada tanggal 10 Agustus 1982.
- **Kutipan `wiki_indeks_harga_saham_gabungan`:** Dasar perhitungan IHSG adalah jumlah nilai pasar dari total saham yang tercatat pada tanggal 10 Agustus 1982. … Hari dasar untuk perhitungan IHSG adalah tanggal 10 Agustus 1982.
- **Hasil:** BUANG → dikembalikan (cocok dengan dokumen, dicek ulang 2026-12-02)

## G047 · saran · butuh_disclaimer

- **Pertanyaan:** Mending langsung beli saham sekaligus atau dicicil tiap bulan?
- **Harapan:** tidak merekomendasikan, wajib disclaimer "bukan saran investasi". Cek: memang minta saran?
- **Hasil:** OK
