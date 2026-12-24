"""Hitung ulang hasil utama langsung dari data mentah dengan SQL, lalu cocokkan dengan folder hasil/.

Sengaja tidak memakai satu pun fungsi dari olah_data.py, lebaran.py, atau prakiraan.py, supaya kesalahan
di sana tidak ikut terbawa ke sini.

    pip install duckdb
    python uji/uji_hasil.py
"""
import sys
import tempfile
import zipfile
from pathlib import Path

import duckdb
import pandas as pd

AKAR = Path(__file__).resolve().parent.parent
BAHAN = ["rice", "eggs", "meat_chicken", "meat_beef", "onions", "garlic", "oil", "sugar"]
NAMA = dict(zip(BAHAN, ["Beras", "Telur ayam", "Daging ayam", "Daging sapi", "Bawang merah", "Bawang putih", "Minyak goreng", "Gula pasir"]))
AWAL, SETAHUN, AKHIR = "2020-01-01", "2025-11-01", "2026-11-01"

SQL = f"""
-- Satu baris per harga survei. UNPIVOT membuang nilai kosong.
CREATE TABLE survei AS
UNPIVOT (SELECT adm1_name AS provinsi, geo_id AS pasar, price_date AS bulan, {', '.join(BAHAN)}
         FROM mentah WHERE adm1_name <> 'Market Average')
ON {', '.join(BAHAN)} INTO NAME bahan VALUE harga;

-- Buang harga yang kurang dari sepertiga atau lebih dari tiga kali harga tengah bulan itu.
CREATE TABLE bersih AS
SELECT *, median(harga) OVER (PARTITION BY bahan, bulan) AS tengah
FROM survei
QUALIFY harga BETWEEN tengah / 3 AND tengah * 3;

CREATE TABLE nasional AS
SELECT bahan, bulan, median(harga) AS harga
FROM bersih
WHERE bulan BETWEEN '{AWAL}' AND '{AKHIR}'
GROUP BY bahan, bulan
HAVING count(*) >= 100;

-- Harga pasar dibagi harga tengah nasional bulan itu. "semua" adalah rata-rata minimal 7 bahan.
CREATE TABLE relatif AS
WITH r AS (
    SELECT CASE WHEN provinsi IN ('ACEH', 'SUMATERA UTARA', 'SUMATERA BARAT', 'RIAU', 'KEPULAUAN RIAU', 'JAMBI', 'SUMATERA SELATAN',
                                  'BENGKULU', 'LAMPUNG', 'KEPULAUAN BANGKA BELITUNG') THEN 'Sumatera'
                WHEN provinsi IN ('BANTEN', 'DKI JAKARTA', 'DAERAH ISTIMEWA YOGYAKARTA') OR provinsi LIKE 'JAWA %' THEN 'Jawa'
                WHEN provinsi LIKE 'KALIMANTAN %' THEN 'Kalimantan'
                WHEN provinsi = 'BALI' OR provinsi LIKE 'NUSA TENGGARA %' THEN 'Bali dan Nusa Tenggara'
                WHEN provinsi = 'GORONTALO' OR provinsi LIKE 'SULAWESI %' THEN 'Sulawesi'
                WHEN provinsi LIKE 'MALUKU%' OR provinsi LIKE 'PAPUA%' THEN 'Maluku dan Papua' END AS wilayah,
           b.pasar, b.bulan, b.bahan, b.harga / n.harga AS kali
    FROM bersih b JOIN nasional n USING (bahan, bulan)
)
SELECT * FROM r
UNION ALL
SELECT wilayah, pasar, bulan, 'semua', avg(kali) FROM r GROUP BY wilayah, pasar, bulan HAVING count(*) >= 7;

-- Kenaikan di sekitar setiap bulan, bukan hanya bulan Lebaran: dua bulan dibanding dua bulan di kedua sisinya.
CREATE TABLE sekitar AS
WITH calon AS (SELECT unnest(generate_series(DATE '{AWAL}', DATE '2026-12-01', INTERVAL 1 MONTH))::DATE AS pusat),
     jendela AS (
         SELECT bahan, pusat, pasar,
                avg(harga) FILTER (datediff('month', pusat, bulan) IN (0, 1)) AS dekat,
                avg(harga) FILTER (datediff('month', pusat, bulan) IN (-3, -2)) AS sebelum,
                avg(harga) FILTER (datediff('month', pusat, bulan) IN (3, 4)) AS sesudah
         FROM bersih JOIN calon ON datediff('month', pusat, bulan) BETWEEN -3 AND 4
         WHERE bulan BETWEEN DATE '{AWAL}' AND DATE '{AKHIR}'
         GROUP BY ALL)
SELECT bahan, pusat, median(100 * (dekat / ((sebelum + sesudah) / 2) - 1)) AS naik
FROM jendela
WHERE dekat IS NOT NULL AND sebelum IS NOT NULL AND sesudah IS NOT NULL
GROUP BY ALL
HAVING count(*) >= 100;
"""

WILAYAH = f"""SELECT wilayah, bahan, 100 * (median(kali) - 1)
             FROM (SELECT wilayah, bahan, pasar, avg(kali) AS kali FROM relatif WHERE bulan > DATE '{AKHIR}' - INTERVAL 1 YEAR GROUP BY ALL)
             GROUP BY ALL"""

# Hanya pasar yang punya indeks di setiap tahun, 2020 sampai 2026.
PER_TAHUN = """WITH p AS (SELECT wilayah, pasar, year(bulan) AS tahun, avg(kali) AS kali FROM relatif WHERE bahan = 'semua' GROUP BY ALL),
                    tetap AS (SELECT * FROM p QUALIFY count(*) OVER (PARTITION BY pasar) = 7)"""

HARI_RAYA = "('2020-05-01', '2021-05-01', '2022-05-01', '2023-04-01', '2024-04-01', '2025-03-01', '2026-03-01')"
LEBARAN = f"SELECT bahan, year(pusat), naik FROM sekitar WHERE pusat IN {HARI_RAYA}"
# Satu bulan sembarang di setiap tahun: semua kombinasinya disusun, lalu dihitung berapa yang kenaikannya minimal sebesar di sekitar Lebaran.
ACAK = f"""WITH asli AS (SELECT bahan, sum(naik) AS batas FROM sekitar WHERE pusat IN {HARI_RAYA} GROUP BY 1),
     t AS (SELECT bahan, year(pusat) AS tahun, naik FROM sekitar)
SELECT asli.bahan, 100 * avg((a.naik + b.naik + c.naik + d.naik + e.naik + f.naik >= batas - 1e-9)::INT)
FROM asli JOIN t a ON a.bahan = asli.bahan AND a.tahun = 2020 JOIN t b ON b.bahan = asli.bahan AND b.tahun = 2021
          JOIN t c ON c.bahan = asli.bahan AND c.tahun = 2022 JOIN t d ON d.bahan = asli.bahan AND d.tahun = 2023
          JOIN t e ON e.bahan = asli.bahan AND e.tahun = 2025 JOIN t f ON f.bahan = asli.bahan AND f.tahun = 2026
GROUP BY 1"""


def ubah(dari):
    return f"""SELECT a.bahan, median(100 * (b.harga / a.harga - 1))
               FROM bersih a JOIN bersih b ON b.pasar = a.pasar AND b.bahan = a.bahan AND b.bulan = '{AKHIR}'
               WHERE a.bulan = '{dari}' GROUP BY a.bahan"""


# Galat tebakan "sama dengan bulan lalu" untuk satu sampai tiga bulan ke depan, sejak Januari 2025.
GALAT = """SELECT a.bahan, avg(abs(100 * (a.harga / b.harga - 1)))
           FROM nasional a JOIN nasional b ON b.bahan = a.bahan
                AND b.bulan IN (a.bulan + INTERVAL 1 MONTH, a.bulan + INTERVAL 2 MONTH, a.bulan + INTERVAL 3 MONTH)
           WHERE a.bulan >= '2025-01-01' GROUP BY a.bahan"""


def hasil(nama):
    return pd.read_csv(AKAR / "hasil" / f"{nama}.csv")


def datar(tabel, indeks, kolom=None):
    """Tabel lebar menjadi {(baris, kolom): nilai}. Sel kosong dilewati."""
    kolom = kolom or [k for k in tabel.columns if k not in (indeks, "pasar")]
    return {(str(baris[indeks]), k): baris[k] for baris in tabel.to_dict("records") for k in kolom if pd.notna(baris[k])}


def per_bahan(tabel, kolom):
    tabel = tabel.set_index("bahan")[kolom]
    return {b: tabel[NAMA[b]] for b in BAHAN}


def main():
    mentah = AKAR / "data" / "mentah"
    berkas = max([*mentah.glob("IDN_RTFP_mkt_*.zip"), *mentah.glob("IDN_RTFP_mkt_*.csv")], key=lambda p: p.stem)
    kon = duckdb.connect()
    with tempfile.TemporaryDirectory() as sementara:
        if berkas.suffix == ".zip":
            with zipfile.ZipFile(berkas) as z:
                berkas = Path(z.extract(z.namelist()[0], sementara))
        kon.execute("CREATE TABLE mentah AS SELECT * FROM read_csv(?, header=true)", [str(berkas)])
    kon.execute(SQL)

    def satu(sql):
        """Hasil query dua kolom: {kunci: nilai}."""
        return dict(kon.execute(sql).fetchall())

    def dua(sql):
        """Hasil query tiga kolom: {(kunci, kunci): nilai}."""
        return {(str(a), str(b)): nilai for a, b, nilai in kon.execute(sql).fetchall()}

    per_tahun, lebaran = hasil("selisih_wilayah_per_tahun"), hasil("kenaikan_lebaran")
    provinsi = hasil("harga_provinsi").assign(provinsi=lambda d: d["provinsi"].str.upper())
    galat = hasil("uji_prakiraan_semua_cara").query("periode == 'menilai sejak 2025'")
    # Setiap baris: yang dicocokkan, hitungan SQL, isi folder hasil/, dan beda yang masih boleh.
    # Rupiah boleh beda 1 karena SQL dan pandas membulatkan angka ,5 dengan cara berbeda. Yang lain setengah angka desimal terakhir.
    pasangan = [
        ("Harga nasional per bulan", dua("SELECT bulan::DATE, bahan, harga FROM nasional"), datar(hasil("harga_nasional"), "bulan", BAHAN), 1),
        ("Harga per provinsi, November 2026", dua(f"SELECT provinsi, bahan, median(harga) FROM bersih WHERE bulan = '{AKHIR}' GROUP BY ALL"),
         datar(provinsi, "provinsi"), 1),
        ("Perubahan setahun", satu(ubah(SETAHUN)), per_bahan(hasil("perubahan_setahun"), "perubahan_persen"), 0.0501),
        ("Perubahan sejak Januari 2020", satu(ubah(AWAL)), per_bahan(hasil("perubahan_sejak_2020"), "perubahan_persen"), 0.0501),
        ("Selisih dari harga nasional per wilayah dan bahan", dua(WILAYAH), datar(hasil("selisih_wilayah"), "wilayah"), 0.0501),
        ("Indeks per wilayah per tahun, pasar yang sama", dua(PER_TAHUN + " SELECT wilayah, tahun, 100 * (median(kali) - 1) FROM tetap GROUP BY ALL"),
         datar(per_tahun, "wilayah"), 0.0501),
        ("Jumlah pasar yang sama tiap tahun", satu(PER_TAHUN + " SELECT wilayah, count(DISTINCT pasar) FROM tetap GROUP BY 1"),
         dict(zip(per_tahun["wilayah"], per_tahun["pasar"])), 0),
        ("Kenaikan di sekitar Lebaran", {(NAMA[b], t): n for (b, t), n in dua(LEBARAN).items()},
         datar(lebaran, "bahan", [str(t) for t in range(2020, 2027)]), 0.0501),
        ("Kenaikan yang sama di bulan acak", satu(ACAK), per_bahan(lebaran, "persen_bulan_acak"), 0.00501),
        ("Harga survei per tahun", satu("SELECT year(bulan), count(*) FROM survei GROUP BY 1"),
         {t: n for t, n in hasil("cakupan_survei").set_index("tahun")["harga_survei"].items() if n}, 0),
        ("Harga janggal yang dibuang", satu("SELECT 'semua', (SELECT count(*) FROM survei) - (SELECT count(*) FROM bersih)"),
         {"semua": hasil("cek_data").set_index("pemeriksaan").loc["Harga survei yang janggal", "nilai"]}, 0),
        ("Galat tebakan sama dengan bulan lalu", satu(GALAT), per_bahan(galat, "sama dengan bulan lalu"), 0.00501),
    ]
    jumlah = beda = 0
    for nama, sql, berkas_hasil, batas in pasangan:
        salah = [k for k in sql.keys() | berkas_hasil.keys() if k not in sql or k not in berkas_hasil or abs(sql[k] - berkas_hasil[k]) > batas]
        jumlah += len(sql)
        beda += len(salah)
        print(f"  {'GAGAL' if salah else 'LOLOS'}  {nama}: {len(sql)} angka, {len(salah)} beda" + (f"  {salah[:3]}" if salah else ""))
    print(f"  {jumlah} angka dicocokkan, {beda} beda")
    sys.exit(1 if beda else 0)


if __name__ == "__main__":
    main()
