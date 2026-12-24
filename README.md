# Pantauan Harga Pangan Indonesia

Di Maluku dan Papua, delapan bahan pokok rata-rata 22% di atas harga tengah nasional, dan polanya hampir tidak berubah sejak 2020. Proyek ini memetakan harga di 221 pasar, mengukur kenaikannya di sekitar Lebaran, dan menguji enam cara meramal harga. Datanya dari Bank Dunia, disaring sampai tersisa harga yang benar-benar dikumpulkan di pasar. Proyek portofolio data analysis.

**In English:** an interactive map of food prices in 221 Indonesian markets since 2020. Eight staples cost 22% more than the national median in Maluku and Papua, and that gap has barely moved in seven years. Chicken gets more expensive every Eid, by 6.6% on average, while rice does not move. Two thirds of the prices in the World Bank file are model estimates, so this project keeps only the ones collected at a market. The page and this write-up are in Indonesian.

[![Peta Indonesia dengan satu titik per pasar: titik hitam besar di Maluku dan Papua, titik putih di Jawa](gambar/halaman-peta.png)](https://sujatamulyana01-max.github.io/pantauan-harga-pangan/web/)

**[Buka peta interaktifnya](https://sujatamulyana01-max.github.io/pantauan-harga-pangan/web/)** | **[Baca proses pengerjaannya](PROSES.md)**

## Temuan utama

### 1. Harga di timur lebih tinggi, dan itu bukan hal baru

![Tabel warna selisih harga delapan bahan di enam wilayah: Maluku dan Papua 22% di atas harga nasional, bawang merah 51%, daging sapi 3%](gambar/wilayah.png)

- **Selisihnya hampir tetap.** Di pasar yang sama, Maluku dan Papua berada 19% sampai 28% di atas harga tengah nasional setiap tahun sejak 2020. Urutan 196 pasar dari yang termahal pada 2020 dan 2026 hampir sama (korelasi 0,90).
- **Beras punya peta sendiri.** Yang termahal ada di Kalimantan Selatan (Rp20.200 per kilo), yang termurah di Nusa Tenggara Barat (Rp14.000).

### 2. Lebaran menaikkan harga ayam, bukan beras

![Kenaikan harga di sekitar enam Lebaran untuk delapan bahan: daging ayam selalu naik, rata-rata 6,6%](gambar/lebaran.png)

- **Daging ayam naik di enam dari enam Lebaran, rata-rata 6,6%.** Daging sapi ikut naik, tapi hanya 1,2%.
- **Kecil kemungkinannya ini kebetulan.** Kalau bulannya dipilih acak, kenaikan ayam sebesar itu hanya muncul di 0,8% dari 1,4 juta kombinasi.

### 3. Daging sapi, gula, dan minyak goreng naik paling tinggi dalam setahun

| Bahan | Harga November 2026 | Setahun | Sejak Januari 2020 | Prakiraan meleset (rata-rata) |
|---|---|---|---|---|
| Daging sapi | Rp150.000 | +10,6% | +25,0% | 1,1% |
| Gula pasir | Rp19.000 | +8,8% | +39,0% | 1,4% |
| Minyak goreng | Rp24.000 | +8,6% | +78,3% | 1,0% |
| Beras | Rp16.000 | +3,5% | +43,0% | 1,2% |
| Daging ayam | Rp37.000 | +1,4% | +14,6% | 6,9% |
| Bawang putih | Rp36.000 | 0% | +7,4% | 4,8% |
| Telur ayam | Rp27.200 | −10,5% | +9,9% | 3,1% |
| Bawang merah | Rp34.500 | −15,0% | −2,7% | 13,5% |

Harga per kilo, nilai tengah dari pasar yang disurvei. Perubahan dihitung di pasar yang sama, lalu diambil nilai tengahnya.

### 4. Tebakan paling sederhana sulit dikalahkan

Enam cara meramal harga satu sampai tiga bulan ke depan diuji sejak Januari 2025. "Sama dengan bulan lalu" meleset rata-rata 4,1%, paling kecil dari semuanya. Cara yang memperhitungkan tanggal Lebaran meleset 4,5%.

## Rekomendasi

1. **Kalau belanja di banyak daerah, jangan pakai satu harga nasional.** Untuk Maluku dan Papua, tambahkan sekitar 22% di atasnya, dan sekitar 51% untuk bawang merah.
2. **Siapkan tambahan sekitar 7% untuk daging ayam pada Maret dan April 2027.** Lebaran 2027 jatuh sekitar 10 Maret. Untuk beras tidak perlu tambahan.
3. **Untuk beras, daging sapi, minyak goreng, dan gula, harga bulan ini cukup dipakai untuk rencana tiga bulan ke depan.** Rata-rata melesetnya di bawah 1,5%.
4. **Untuk bawang merah, siapkan rentang, bukan satu angka.** Untuk Februari 2027, rentangnya Rp23.889 sampai Rp48.701 per kilo.

## Dua jebakan di datanya

- **Baris Market Average tidak cocok dengan isi filenya sendiri.** Menurut baris itu, beras naik 24,1% dalam setahun. Di 202 pasar yang disurvei pada kedua bulan, kenaikannya hanya 3,5%. Perbandingan untuk semua bahan ada di [`survei_vs_market_average.csv`](hasil/survei_vs_market_average.csv).
- **Sebelas dari dua puluh tahunnya tidak punya survei sama sekali.** Harga 2007–2015 dan 2018–2019 seluruhnya buatan model ([`cakupan_survei.csv`](hasil/cakupan_survei.csv)). Grafik harga sejak 2007 dari file ini sebagian besar menggambarkan modelnya, bukan pasarnya.

![Baris Market Average dibanding harga hasil survei](gambar/market-average.png)

Untuk memastikan kolom yang dipakai benar, harga surveinya dicocokkan dengan [harga nasional PIHPS Bank Indonesia](https://www.antaranews.com/berita/5850787/pihps-catat-harga-cabai-rawit-rp93400-kg-telur-ayam-rp28900-kg) pada November 2026. Kedelapan bahannya cocok, dengan selisih 0,2% sampai 4,7% ([`survei_vs_pihps.csv`](hasil/survei_vs_pihps.csv)).

## Metode

| File | Isi |
|---|---|
| [`olah_data.py`](olah_data.py) | Mengambil harga hasil survei, memeriksa data, lalu menghitung harga nasional, per provinsi, per wilayah, dan perubahannya |
| [`lebaran.py`](lebaran.py) | Mengukur kenaikan di sekitar Lebaran dan mengadunya dengan bulan lain |
| [`prakiraan.py`](prakiraan.py) | Menguji enam cara meramal, memilih yang terbaik, dan menghitung rentang tiga bulan ke depan |
| [`buat_grafik.py`](buat_grafik.py) | Grafik di halaman ini |
| [`web/`](web) | Halaman peta interaktif beserta datanya |

Keputusan yang paling memengaruhi hasil:

1. **Hanya harga hasil survei.** Kolom `rice` berisi harga yang dikumpulkan di pasar, sedangkan `c_rice` berisi angka dari model yang juga mengisi bulan kosong. Yang dipakai hanya yang pertama.
2. **Nilai tengah, bukan rata-rata**, supaya beberapa pasar yang sangat mahal tidak menarik angka nasional.
3. **Yang dibandingkan selalu pasar yang sama**, baik antar tahun maupun di sekitar Lebaran, supaya angkanya tidak bergeser karena daftar pasarnya berganti.
4. **Harga nasional hanya dihitung kalau minimal 100 pasar disurvei.** Lima bulan tidak memenuhi syarat itu dan dibiarkan kosong.
5. **Cara meramal dipilih dan dinilai di periode yang berbeda.** Cara yang terbaik pada 2022 sampai 2024 baru dipakai kalau masih menang sejak 2025.

## Cara menjalankan

1. Buka [World Bank Microdata Library, katalog 6166](https://microdata.worldbank.org/index.php/catalog/6166/get-microdata), setujui syarat pemakaiannya, lalu unduh `IDN_RTFP_mkt_2007_2026-12-14.zip` (9 MB). Simpan di `data/mentah/` tanpa perlu diekstrak.
2. Jalankan dengan Python 3.11 atau lebih baru:

```
pip install -r requirements.txt
python olah_data.py       # periksa dan ringkas, simpan ke hasil/ dan web/
python lebaran.py         # ukur kenaikan di sekitar Lebaran
python prakiraan.py       # uji cara meramal dan buat prakiraan
python buat_grafik.py     # grafik untuk halaman ini
```

3. Untuk membuka petanya di komputer sendiri, jalankan `python -m http.server -d web` lalu buka `http://localhost:8000`.

Di Windows, jika `python` tidak dikenali, gunakan `py` (dan `py -m pip install -r requirements.txt`). Angka di sini memakai versi 14 Desember 2026. Bank Dunia memperbarui datanya berkala, jadi file yang lebih baru bisa menghasilkan angka yang berbeda.

**Pengujian:** `uji/uji_hasil.py` menghitung ulang harga nasional, harga per provinsi dan wilayah, perubahan harga, kenaikan di sekitar Lebaran, dan galat prakiraan dengan SQL langsung dari data mentah, tanpa memakai kode proyek ini. 1.080 angka dicocokkan, 0 beda.

## Struktur repositori

```
.
├── olah_data.py         # langkah 1: periksa dan ringkas
├── lebaran.py           # langkah 2: ukur kenaikan di sekitar Lebaran
├── prakiraan.py         # langkah 3: uji cara meramal
├── buat_grafik.py       # langkah 4: grafik README
├── web/                 # halaman peta interaktif, dipasang di GitHub Pages
├── uji/                 # pencocokan dengan hitungan SQL terpisah
├── hasil/               # tabel hasil dalam CSV
├── gambar/
├── PROSES.md            # langkah, keputusan, dan alasannya
└── data/                # unduh sendiri, tidak ikut diunggah
```

## Keterbatasan

- **Data ini tidak menjelaskan kenapa harga di timur lebih mahal.** Ongkos kirim adalah dugaan yang masuk akal, tapi tidak bisa dibuktikan dari sini.
- **Semua bahan dan semua pasar dihitung sama besar.** Belanja beras sebenarnya jauh lebih banyak daripada bawang putih, dan pasar besar melayani lebih banyak orang.
- **Beberapa daerah hanya diwakili sedikit pasar**, misalnya 22 pasar untuk Maluku dan Papua dan tiga pasar untuk Nusa Tenggara Barat.
- **Efek Lebaran diukur dari enam tahun saja**, dan besarnya berubah-ubah. Untuk ayam, yang terkecil 0,7% dan yang terbesar 11,7%. Lebaran 2024 tidak bisa dihitung karena surveinya terputus.
- **Cara survei berubah di paruh pertama 2024.** Sebelumnya 15% harga minyak goreng berupa kelipatan Rp250, sejak Juni 2024 menjadi 98%. Harganya juga lebih jarang bergerak, dan ini ikut membuat tebakan "sama dengan bulan lalu" terlihat bagus. Rinciannya di [`cara_survei.csv`](hasil/cara_survei.csv).
- **Harga berasnya tidak bisa dibandingkan langsung dengan harga eceran tertinggi.** Beras medium di sini mengikuti penggolongan Bank Indonesia (bawah, medium, super), sedangkan harga eceran tertinggi memakai medium dan premium.
- **Prakiraan tidak tahu soal kebijakan atau cuaca.** Rentangnya mencakup 80% galat di masa lalu.

## Sumber data dan atribusi

- **Data:** Andrée, B. P. J. (2021). *Monthly food price estimates by product and market* (Version 2026-12-14). IDN_2021_RTFP_v02_M. Washington, DC: World Bank Microdata Library. DOI: [10.48529/2ZH0-JF55](https://doi.org/10.48529/2ZH0-JF55)
- **Lisensi:** [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), menurut [World Bank Data Catalog](https://datacatalog.worldbank.org/search/dataset/0065637/Indonesia---Monthly-food-price-estimates-by-product-and-market)
- **Asal harga survei:** World Food Programme, dari BPS dan PIHPS Bank Indonesia, menurut [halaman datanya di HDX](https://data.humdata.org/dataset/wfp-food-prices-for-indonesia)
- **Garis pantai di peta:** [Natural Earth](https://www.naturalearthdata.com/), domain publik
- **Huruf:** Archivo, [SIL Open Font License](web/huruf-archivo-OFL.txt)

**Perubahan yang dilakukan:** hanya harga hasil survei yang dipakai, 17 harga janggal dikosongkan, lalu data diringkas per bulan, pasar, provinsi, dan wilayah. Tidak ada klaim bahwa Bank Dunia atau pengumpul datanya menyetujui atau mendukung proyek ini.
