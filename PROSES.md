# Proses pengerjaan

Dokumen ini menjelaskan langkah dari data mentah sampai peta interaktif, keputusan di tiap langkah, dan alasannya. Hasil akhirnya ada di [README](README.md).

```mermaid
flowchart LR
    mentah["Data Bank Dunia<br>53.520 baris"] --> olah["olah_data.py"]
    olah --> survei["harga_survei.csv<br>tanpa angka model"]
    survei --> lebaran["lebaran.py"]
    olah --> hasil["hasil/<br>16 tabel"]
    lebaran --> hasil
    hasil --> ramal["prakiraan.py"]
    ramal --> hasil
    hasil --> grafik["buat_grafik.py"]
    olah & lebaran & ramal --> web["web/<br>halaman peta"]
```

## 1. Mengenali isi data

File `IDN_RTFP_mkt` berisi satu baris per pasar per bulan, dengan 81 kolom. Setiap bahan punya tujuh kolom. Contohnya untuk beras:

| Kolom | Isi |
|---|---|
| `rice` | Harga yang dikumpulkan di pasar. Kosong kalau bulan itu tidak disurvei |
| `o_rice`, `h_rice`, `l_rice`, `c_rice` | Perkiraan model: harga awal, tertinggi, terendah, dan akhir bulan |
| `inflation_rice`, `trust_rice` | Perubahan harga dan skor "trust", juga dari model |

Kolom `c_rice` terlihat lebih menarik karena tidak ada yang kosong. Justru itu masalahnya: pembaca tidak bisa membedakan mana yang diukur dan mana yang ditebak.

Halaman katalognya menjelaskan arti setiap bahan. Yang perlu diperhatikan: `onions` adalah bawang merah ("Onions (shallot, medium)"), `rice` adalah beras kualitas medium, dan semua harga per kilogram, termasuk minyak goreng.

## 2. Mengukur berapa banyak yang benar-benar disurvei

| Tahun | Harga hasil survei |
|---|---|
| 2007–2015 | 0% |
| 2016 | 32,3% |
| 2017 | 6,0% |
| 2018–2019 | 0% |
| 2020–2023 | 89,8% sampai 94,1% |
| 2024 | 70,8% |
| 2025 | 94,7% |
| 2026 | 81,0% |

**Keputusan:** analisis dimulai Januari 2020, saat survei mulai rutin di sekitar 200 pasar, dan hanya memakai harga hasil survei. Di periode itu 89,2% harganya hasil survei.

## 3. Memeriksa data

Dua belas pemeriksaan, hasilnya di [`cek_data.csv`](hasil/cek_data.csv). Yang tidak lolos punya tindak lanjut:

| Yang ditemukan | Tindak lanjut |
|---|---|
| Hanya 32,8% harga di file hasil survei | Harga perkiraan model tidak dipakai |
| 11 tahun tanpa survei | Analisis dimulai Januari 2020 |
| 1 pasar tidak pernah disurvei sejak 2020 | Tidak ikut dihitung, tersisa 221 pasar |
| 5 bulan dengan kurang dari 100 pasar | Harga nasional bulan itu dikosongkan |
| 17 harga janggal (di bawah sepertiga atau di atas tiga kali harga tengah) | Dikosongkan |
| Baris Market Average beda jauh dari survei | Tidak dipakai |
| Cara pembulatan harga berubah pada 2024 | Perubahan kecil di sekitar 2024 tidak ditafsirkan |

Pemeriksaan terakhir mencocokkan rata-rata harga survei November 2026 dengan rata-rata nasional PIHPS Bank Indonesia pada 13 November 2026, [seperti dikutip ANTARA](https://www.antaranews.com/berita/5850787/pihps-catat-harga-cabai-rawit-rp93400-kg-telur-ayam-rp28900-kg):

| Bahan | Jenis di PIHPS | PIHPS | Data ini | Selisih |
|---|---|---|---|---|
| Beras | Kualitas medium II | Rp16.550 | Rp16.482 | −0,4% |
| Telur ayam | Ras | Rp28.900 | Rp28.097 | −2,8% |
| Daging ayam | Ras segar | Rp38.400 | Rp37.960 | −1,1% |
| Daging sapi | Kualitas I | Rp153.200 | Rp152.891 | −0,2% |
| Bawang merah | | Rp37.600 | Rp35.831 | −4,7% |
| Bawang putih | | Rp38.300 | Rp37.349 | −2,5% |
| Minyak goreng | Kemasan bermerek I | Rp24.450 | Rp24.124 | −1,3% |
| Gula pasir | Lokal | Rp19.650 | Rp19.392 | −1,3% |

Ini bukan bukti dari sumber yang terpisah, karena sebagian harga di data Bank Dunia memang berasal dari PIHPS. Gunanya memastikan kolom, jenis barang, dan satuannya dibaca dengan benar. Untuk beras dan minyak goreng, keterangan di katalog tidak menyebut jenis pastinya, jadi yang ditulis di sini jenis yang harganya paling dekat.

## 4. Menghitung harga dan perubahannya

- **Harga nasional** adalah nilai tengah semua pasar yang disurvei bulan itu, minimal 100 pasar.
- **Perubahan harga** dihitung per pasar lebih dulu, hanya di pasar yang disurvei pada kedua bulan, lalu diambil nilai tengahnya. Kalau yang dibandingkan adalah dua harga nasional, hasilnya bisa bergeser hanya karena daftar pasarnya berbeda.

![Perubahan harga delapan bahan dalam setahun](gambar/perubahan-setahun.png)

Perubahan itu lalu dibandingkan dengan baris Market Average di file yang sama:

| Bahan | Survei | Market Average | Selisih (poin) |
|---|---|---|---|
| Beras | +3,5% | +24,1% | +20,6 |
| Daging sapi | +10,6% | +17,6% | +7,0 |
| Bawang putih | 0% | +5,2% | +5,2 |
| Bawang merah | −15,0% | −10,9% | +4,1 |
| Daging ayam | +1,4% | +4,9% | +3,5 |
| Gula pasir | +8,8% | +12,0% | +3,2 |
| Telur ayam | −10,5% | −7,4% | +3,1 |
| Minyak goreng | +8,6% | +2,4% | −6,2 |

Perkiraan model untuk tiap pasar pun rata-ratanya Rp16.434 untuk beras, sedangkan baris Market Average menulis Rp18.925.

## 5. Membandingkan wilayah

Delapan bahan harganya berbeda jauh, dari belasan ribu sampai ratusan ribu rupiah per kilo, jadi tidak bisa dirata-rata begitu saja. Karena itu setiap harga dibagi dulu dengan harga tengah nasional bahan itu di bulan yang sama. Hasil 1,22 berarti 22% di atas harga tengah nasional. Setelah itu:

1. **Indeks sebuah pasar** adalah rata-rata angka itu untuk semua bahannya. Minimal tujuh dari delapan bahan harus ada.
2. **Angka sebuah wilayah** adalah nilai tengah pasar-pasarnya, setelah tiap pasar dirata-rata selama dua belas bulan terakhir ([`selisih_wilayah.csv`](hasil/selisih_wilayah.csv)).

Setelah Maluku dan Papua terlihat 22% lebih mahal, ada dua hal yang diperiksa:

- **Apakah angkanya hanya karena pasar baru yang mahal?** Empat pasar di Wamena dan Nabire baru disurvei sejak April 2025, dan semuanya sangat mahal. Tanpa mereka pun, di 16 pasar yang datanya ada setiap tahun, selisihnya tetap 22% pada 2026.
- **Apakah hanya terjadi tahun ini?** Tidak. Di pasar yang sama, selisihnya 19% sampai 28% setiap tahun ([`selisih_wilayah_per_tahun.csv`](hasil/selisih_wilayah_per_tahun.csv)).

Data ini masih memakai pembagian provinsi yang lama, jadi Papua dan Papua Barat belum dipecah.

## 6. Mengukur kenaikan di sekitar Lebaran

Lebaran maju sekitar sebelas hari setiap tahun, dari Mei pada 2020 menjadi Maret pada 2026. Jadi kenaikannya tidak bisa dicari dengan membandingkan bulan yang sama setiap tahun.

| | Bulan |
|---|---|
| Yang diukur | Bulan Lebaran dan satu bulan sesudahnya |
| Pembanding sebelum | Dua sampai tiga bulan sebelum Lebaran |
| Pembanding sesudah | Tiga sampai empat bulan sesudah Lebaran |

Harga yang diukur dibandingkan dengan rata-rata kedua sisinya. Kalau pembandingnya hanya bulan sebelumnya, kenaikan harga yang memang terjadi sepanjang tahun akan ikut terhitung sebagai efek Lebaran. Hitungannya per pasar, lalu diambil nilai tengahnya.

| Bahan | Naik | Rata-rata | Kenaikan sebesar itu di bulan acak | Bulan tetap dengan kenaikan tertinggi |
|---|---|---|---|---|
| Daging ayam | 6 dari 6 tahun | +6,6% | 0,8% kombinasi | Mei, +4,2% |
| Daging sapi | 5 dari 6 | +1,2% | 0,0% | Mei, +0,9% |
| Gula pasir | 5 dari 6 | +3,1% | 18,8% | April, +6,3% |
| Bawang merah | 4 dari 6 | +14,6% | 5,0% | Juni, +21,5% |
| Telur ayam | 4 dari 6 | +2,8% | 13,4% | Desember, +5,3% |
| Minyak goreng | 3 dari 6 | +2,8% | 9,9% | Mei, +3,2% |
| Bawang putih | 3 dari 6 | −1,0% | 58,2% | Maret, +11,1% |
| Beras | 1 dari 6 | +0,1% | 47,7% | Februari, +0,5% |

Dua kolom terakhir menguji apakah yang diukur benar-benar Lebaran ([`kenaikan_lebaran.csv`](hasil/kenaikan_lebaran.csv)):

- **Bulan acak.** Satu bulan dipilih sembarang di setiap tahun, dari bulan-bulan yang datanya cukup, dan semua 1.382.400 kombinasinya dihitung. Untuk ayam dan sapi, kenaikan sebesar di sekitar Lebaran hampir tidak pernah muncul. Untuk bahan lain, kenaikan itu muncul di 5% sampai 58% kombinasi, jadi tidak bisa dibedakan dari kebetulan.
- **Bulan tetap.** Hanya untuk ayam dan sapi kenaikannya lebih besar kalau mengikuti Lebaran daripada kalau mengikuti bulan yang tetap.

**Keputusan:** hanya ayam dan sapi yang dilaporkan sebagai efek Lebaran. Rata-rata bawang merah memang lebih besar, tapi hampir seluruhnya berasal dari 2020 dan 2022, dan pada 2026 harganya justru turun.

## 7. Menguji cara meramal

Enam cara dicoba untuk harga nasional satu sampai tiga bulan ke depan:

1. Sama dengan bulan lalu
2. Ikut tren setahun terakhir
3. Pola bulan yang sama tahun lalu
4. Penghalusan eksponensial dengan tren
5. Penghalusan eksponensial musiman
6. Pola Lebaran: sama dengan bulan lalu, tapi dinaikkan di sekitar Lebaran sebesar rata-rata kenaikan di tahun-tahun sebelumnya

Setiap ramalan hanya memakai harga sampai bulan ramalan itu dibuat, seperti keadaan sebenarnya. Pengujiannya dua tahap:

- **Memilih:** ramalan untuk 2022 sampai Desember 2024.
- **Menilai:** ramalan yang dibuat sejak Januari 2025. Bulan-bulan ini tidak ikut menentukan pilihan.

| Bahan | Cara terbaik 2022–2024 | Galatnya sejak 2025 | Galat "sama dengan bulan lalu" |
|---|---|---|---|
| Daging ayam | Penghalusan musiman | 9,1% | 6,9% |
| Bawang merah | Penghalusan musiman | 13,9% | 13,5% |
| Gula pasir | Penghalusan dengan tren | 2,1% | 1,4% |
| Lima bahan lain | Sama dengan bulan lalu | 1,0–4,8% | 1,0–4,8% |

Untuk ayam, bawang merah, dan gula, cara yang menang di tahap pertama ternyata kalah di tahap kedua. Kalau pengujiannya berhenti di tahap pertama, ketiganya akan tampak lebih baik dari tebakan sederhana, padahal tidak. Semua angkanya ada di [`uji_prakiraan_semua_cara.csv`](hasil/uji_prakiraan_semua_cara.csv).

**Keputusan:** prakiraan memakai "sama dengan bulan lalu" untuk semua bahan. Rentangnya diambil dari galat di masa lalu: 80% galat jatuh di dalamnya.

**Yang layak dicoba lagi:** untuk ayam, pola Lebaran lebih tepat sejak 2025 (6,0% dibanding 6,9%), tapi kalah pada 2022–2024 (5,7% dibanding 5,4%). Buktinya belum cukup untuk dipakai. Untuk Desember sampai Februari pilihannya tidak berpengaruh, karena Lebaran berikutnya baru Maret 2027.

**Catatan:** galat dua cara penghalusan bisa bergeser antar versi pustaka, karena parameternya dicari dengan optimasi. Angka di sini memakai pandas 3.0 dan statsmodels 0.15. Dengan pandas 2.2 dan statsmodels 0.14, cara yang dipilih dan prakiraannya tetap sama.

## 8. Membuat halaman peta

Halaman di folder [`web/`](web) memakai HTML, CSS, dan JavaScript tanpa pustaka tambahan. Datanya ditulis oleh skrip di atas:

| File | Isi | Ditulis oleh |
|---|---|---|
| `markets.json` | Daftar bulan, serta nama dan koordinat 221 pasar | `olah_data.py` |
| `all.json` | Indeks semua bahan tiap pasar per bulan (100 = harga tengah nasional) | `olah_data.py` |
| `rice.json` dan tujuh lainnya | Harga nasional dan harga tiap pasar per bulan | `olah_data.py` |
| `regions.json`, `changes.json` | Selisih per wilayah, serta harga terakhir dan perubahannya | `olah_data.py` |
| `lebaran.json` | Kenaikan di sekitar Lebaran per bahan dan tahun | `lebaran.py` |
| `forecast.json`, `methods.json` | Prakiraan tiga bulan beserta rentangnya, dan galat tiap cara | `prakiraan.py` |

`peta.js` menggambar peta dan grafik satu pasar, `temuan.js` menggambar tabel dan grafik di bawahnya, dan `umum.js` berisi yang dipakai keduanya. Titik yang berdekatan digeser sedikit supaya pasar di kota yang sama tidak saling menutupi, jadi letaknya di peta tidak persis.

## 9. Menguji hasil

[`uji/uji_hasil.py`](uji/uji_hasil.py) membaca data mentah dengan DuckDB dan menghitung ulang semuanya dengan SQL, tanpa memakai satu pun fungsi dari skrip di atas:

| Yang dicocokkan | Angka | Beda |
|---|---|---|
| Harga nasional per bulan | 624 | 0 |
| Harga per provinsi | 264 | 0 |
| Perubahan setahun dan sejak 2020 | 16 | 0 |
| Selisih per wilayah dan bahan | 54 | 0 |
| Indeks per wilayah per tahun, dan jumlah pasarnya | 48 | 0 |
| Kenaikan di sekitar Lebaran, dan di bulan acak | 56 | 0 |
| Harga survei per tahun, harga janggal | 10 | 0 |
| Galat "sama dengan bulan lalu" | 8 | 0 |

## Yang dipertimbangkan tapi tidak dipakai

- **Kolom perkiraan model (`c_*`)**, walaupun lengkap untuk setiap bulan sejak 2007.
- **Baris Market Average**, walaupun paling mudah dipakai untuk harga nasional.
- **Rata-rata untuk harga nasional.** Rata-rata beras November 2026 Rp16.482, nilai tengahnya Rp16.000. Pasar yang mahal di Papua dan Kalimantan menarik rata-ratanya ke atas.
- **Bobot belanja untuk indeks semua bahan.** Bobot yang tepat butuh data pengeluaran rumah tangga per daerah. Tanpa itu, setiap bahan dihitung sama, dan angka per bahan selalu ditampilkan di sebelahnya.
- **Lima cara meramal yang lebih rumit**, karena tidak lebih baik.

## Isi folder `hasil/`

| File | Isi |
|---|---|
| `cek_data.csv`, `cakupan_survei.csv`, `cara_survei.csv` | Pemeriksaan data |
| `survei_vs_pihps.csv` | Pencocokan dengan harga nasional PIHPS |
| `survei_vs_market_average.csv`, `beras_survei_vs_market_average.csv` | Perbandingan dengan baris Market Average |
| `harga_nasional.csv`, `harga_provinsi.csv` | Harga tengah per bulan, dan per provinsi di bulan terakhir (`pasar` = 0 berarti tidak disurvei) |
| `perubahan_setahun.csv`, `perubahan_sejak_2020.csv` | Perubahan harga di pasar yang sama |
| `selisih_wilayah.csv`, `selisih_wilayah_per_tahun.csv` | Selisih dari harga tengah nasional per wilayah, dalam persen |
| `kenaikan_lebaran.csv` | Kenaikan di sekitar Lebaran per tahun, dan pengujiannya |
| `uji_prakiraan.csv`, `uji_prakiraan_semua_cara.csv`, `prakiraan.csv` | Pengujian cara meramal dan hasil prakiraannya |
