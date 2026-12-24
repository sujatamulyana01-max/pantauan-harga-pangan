"""Ukur kenaikan harga di sekitar Lebaran, di pasar yang sama.

Harga di bulan Lebaran dan bulan sesudahnya dibandingkan dengan rata-rata bulan di kedua sisinya
(2-3 bulan sebelum dan 3-4 bulan sesudah), supaya kenaikan harga yang memang terjadi sepanjang tahun tidak ikut terhitung.
Hasilnya lalu diadu dengan bulan lain: apakah kenaikan sebesar itu juga muncul kalau bulannya bukan bulan Lebaran?
Jalankan setelah olah_data.py.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from olah_data import BAHAN, MIN_PASAR

AKAR = Path(__file__).resolve().parent
# Bulan jatuhnya 1 Syawal menurut pemerintah: 24 Mei 2020, 13 Mei 2021, 2 Mei 2022, 22 April 2023, 10 April 2024,
# 31 Maret 2025, 21 Maret 2026. Lebaran 2027 menurut SKB libur nasional: 10 Maret.
LEBARAN = pd.to_datetime(["2020-05-01", "2021-05-01", "2022-05-01", "2023-04-01", "2024-04-01", "2025-03-01", "2026-03-01", "2027-03-01"])
DEKAT = (0, 1)                           # bulan Lebaran dan bulan sesudahnya
SEBELUM, SESUDAH = (-3, -2), (3, 4)      # pembanding di kedua sisi
NAMA_BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]


def kenaikan(harga, bulan, min_pasar=MIN_PASAR):
    """harga: tabel bulan x pasar untuk satu bahan. Hasilnya persen, nilai tengah antar pasar, atau NaN kalau pasarnya kurang."""
    rata = [harga.reindex([bulan + pd.DateOffset(months=k) for k in jendela]).mean() for jendela in (DEKAT, SEBELUM, SESUDAH)]
    ubah = (100 * (rata[0] / ((rata[1] + rata[2]) / 2) - 1)).dropna()
    return ubah.median() if len(ubah) >= min_pasar else np.nan


def bulan_acak(tiap_bulan, lebaran):
    """Pilih satu bulan sembarang di setiap tahun. Dari semua kombinasinya, berapa persen yang kenaikannya minimal sebesar di sekitar Lebaran?"""
    jumlah = np.zeros(1)
    for t in lebaran:
        jumlah = np.add.outer(jumlah, tiap_bulan.loc[t.year].dropna().to_numpy()).ravel()
    asli = sum(tiap_bulan.at[t.year, NAMA_BULAN[t.month - 1]] for t in lebaran)
    return 100 * np.mean(jumlah >= asli - 1e-9), len(jumlah)


def main():
    survei = pd.read_csv(AKAR / "data" / "harga_survei.csv", parse_dates=["bulan"])
    tahun = range(survei["bulan"].min().year, survei["bulan"].max().year + 1)
    lebaran = [b for b in LEBARAN if b.year in tahun]
    baris = []
    for b, nama in BAHAN.items():
        harga = survei.pivot(index="bulan", columns="geo_id", values=b)
        # Kenaikan di sekitar setiap bulan, bukan hanya bulan Lebaran: baris = tahun, kolom = bulan.
        tiap_bulan = pd.DataFrame({m: [kenaikan(harga, pd.Timestamp(t, i, 1)) for t in tahun] for i, m in enumerate(NAMA_BULAN, start=1)}, index=tahun)
        nilai = pd.Series({t.year: tiap_bulan.at[t.year, NAMA_BULAN[t.month - 1]] for t in lebaran})
        acak, kombinasi = bulan_acak(tiap_bulan, [t for t in lebaran if pd.notna(nilai[t.year])])
        tetap = tiap_bulan.mean()                        # kalau bulannya sama setiap tahun
        baris.append({"bahan": nama, **nilai.round(1), "rata_rata": round(nilai.mean(), 1), "tahun_naik": int((nilai > 0).sum()),
                      "persen_bulan_acak": round(acak, 2), "bulan_tetap_tertinggi": tetap.idxmax(), "rata_rata_bulan_tetap": round(tetap.max(), 1)})
    tabel = pd.DataFrame(baris)
    tabel.to_csv(AKAR / "hasil" / "kenaikan_lebaran.csv", index=False)

    kolom = [t.year for t in lebaran]
    isi = {"years": kolom,
           "rises": {b: [None if pd.isna(n) else n for n in tabel.loc[i, kolom]] for i, b in enumerate(BAHAN)},
           "average": {b: float(tabel.at[i, "rata_rata"]) for i, b in enumerate(BAHAN)}}
    (AKAR / "web" / "lebaran.json").write_text(json.dumps(isi, separators=(",", ":")), encoding="utf-8")
    print("Kenaikan di bulan Lebaran dan bulan sesudahnya (persen)\n" + tabel.to_string(index=False))
    print(f"\npersen_bulan_acak: dari {kombinasi:,} kombinasi bulan sembarang".replace(",", "."))


if __name__ == "__main__":
    main()
