"""Uji enam cara meramal harga tiga bulan ke depan.

Cara terbaik dipilih dari ramalan untuk 2022-2024, lalu diadu lagi dengan tebakan "sama dengan bulan lalu"
di data sejak 2025. Kalau kalah, tebakan sederhana itulah yang dipakai.
Jalankan setelah olah_data.py dan lebaran.py. Setiap ramalan hanya memakai harga sampai bulan ramalan itu dibuat.
"""
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from lebaran import DEKAT, LEBARAN, kenaikan
from olah_data import BAHAN

AKAR = Path(__file__).resolve().parent
JAUH = 3
PILIH = ("2022-01-01", "2024-12-01")     # memilih cara: bulan asal pertama, dan bulan terakhir yang diramal
NILAI = "2025-01-01"                     # menilai cara terpilih: bulan asal pertama, tidak dipakai saat memilih


def penuh(y):
    """Bulan yang surveinya kurang diisi garis lurus, untuk cara yang butuh deret tanpa celah."""
    return y.interpolate().to_numpy()


def sama_bulan_lalu(y):
    return np.repeat(y.iloc[-1], JAUH)


def ikut_tren_setahun(y):
    y = penuh(y)
    return y[-1] + (y[-1] - y[-13]) / 12 * np.arange(1, JAUH + 1)


def pola_tahun_lalu(y):
    y = penuh(y)
    return np.array([y[-1] * y[-12 + i] / y[-13] for i in range(JAUH)])


def halus_tren(y):
    return np.exp(ExponentialSmoothing(np.log(penuh(y)), trend="add", damped_trend=True, initialization_method="estimated").fit().forecast(JAUH))


def halus_musiman(y):
    return np.exp(ExponentialSmoothing(np.log(penuh(y)), seasonal="add", seasonal_periods=12, initialization_method="estimated").fit().forecast(JAUH))


def pola_lebaran(y):
    """Sama dengan bulan lalu, tapi harga di sekitar Lebaran dinaikkan sebesar rata-rata kenaikannya di tahun-tahun sebelumnya."""
    dulu = [kenaikan(y.to_frame(), b, min_pasar=1) for b in LEBARAN if b <= y.index[-1]]
    faktor = 1 + np.nan_to_num(np.nanmean(dulu) if np.isfinite(dulu).any() else 0) / 100
    dekat = {b + pd.DateOffset(months=k) for b in LEBARAN for k in DEKAT}
    ini = faktor if y.index[-1] in dekat else 1
    return np.array([y.iloc[-1] / ini * (faktor if y.index[-1] + pd.DateOffset(months=h) in dekat else 1) for h in range(1, JAUH + 1)])


POLOS = "sama dengan bulan lalu"
CARA = {POLOS: sama_bulan_lalu, "ikut tren setahun": ikut_tren_setahun, "pola tahun lalu": pola_tahun_lalu,
        "penghalusan dengan tren": halus_tren, "penghalusan musiman": halus_musiman, "pola Lebaran": pola_lebaran}


def uji(harga):
    """Ramal ulang dari setiap bulan sejak 2022 dan catat selisihnya dengan harga yang terjadi."""
    baris = []
    for b in harga:
        for t in range(harga.index.get_loc(pd.Timestamp(PILIH[0])), len(harga) - 1):
            if np.isnan(harga[b].iloc[t]):
                continue                       # bulan yang surveinya kurang tidak dipakai sebagai titik awal
            for nama, cara in CARA.items():
                ramal = cara(harga[b].iloc[: t + 1])
                for h in range(1, JAUH + 1):
                    if t + h < len(harga) and not np.isnan(harga[b].iloc[t + h]):
                        baris.append((b, nama, harga.index[t], harga.index[t + h], h, 100 * (ramal[h - 1] / harga[b].iloc[t + h] - 1)))
    return pd.DataFrame(baris, columns=["bahan", "cara", "dari", "untuk", "bulan_ke", "selisih"])


def main():
    warnings.filterwarnings("ignore")          # peringatan konvergensi dari statsmodels
    harga = pd.read_csv(AKAR / "hasil" / "harga_nasional.csv", parse_dates=["bulan"], index_col="bulan")[list(BAHAN)].asfreq("MS")
    selisih = uji(harga)
    selisih["mutlak"] = selisih["selisih"].abs()
    # Batasnya bulan yang diramal, bukan bulan asal, supaya tidak ada harga 2025 yang ikut menentukan pilihan.
    memilih = selisih[selisih["untuk"] <= PILIH[1]].pivot_table(index="bahan", columns="cara", values="mutlak")
    menilai = selisih[selisih["dari"] >= NILAI].pivot_table(index="bahan", columns="cara", values="mutlak")
    terpilih = memilih.idxmin(axis=1)
    dipakai = {b: terpilih[b] if menilai.loc[b, terpilih[b]] < menilai.loc[b, POLOS] else POLOS for b in BAHAN}

    depan = pd.date_range(harga.index[-1], periods=JAUH + 1, freq="MS")[1:]
    baris, web = [], {}
    for b, nama in BAHAN.items():
        titik = CARA[dipakai[b]](harga[b])
        s = selisih[(selisih["bahan"] == b) & (selisih["cara"] == dipakai[b])]
        web[b] = {"error": round(menilai.loc[b, dipakai[b]], 1), "points": []}
        for h, bulan in enumerate(depan, start=1):
            # Rentang: 80% selisih di masa uji jatuh di dalamnya.
            tinggi, rendah = np.percentile(s.loc[s["bulan_ke"] == h, "selisih"], [10, 90])
            atas, bawah = titik[h - 1] / (1 + tinggi / 100), titik[h - 1] / (1 + rendah / 100)
            baris.append((nama, bulan, dipakai[b], round(titik[h - 1]), round(bawah), round(atas)))
            web[b]["points"].append([bulan.strftime("%Y-%m"), round(titik[h - 1]), round(bawah), round(atas)])

    ringkas = pd.DataFrame({"bahan": [BAHAN[b] for b in BAHAN], "cara_terpilih": [terpilih[b] for b in BAHAN],
                            "selisih_2022_2024": [round(memilih.loc[b, terpilih[b]], 1) for b in BAHAN],
                            "selisih_sejak_2025": [round(menilai.loc[b, terpilih[b]], 1) for b in BAHAN],
                            "selisih_sejak_2025_sama_bulan_lalu": [round(menilai.loc[b, POLOS], 1) for b in BAHAN],
                            "cara_dipakai": [dipakai[b] for b in BAHAN]})
    ringkas.to_csv(AKAR / "hasil" / "uji_prakiraan.csv", index=False)
    pd.concat({"memilih 2022-2024": memilih, "menilai sejak 2025": menilai}, names=["periode"]).round(2).reset_index() \
        .assign(bahan=lambda d: d["bahan"].map(BAHAN)).to_csv(AKAR / "hasil" / "uji_prakiraan_semua_cara.csv", index=False)
    pd.DataFrame(baris, columns=["bahan", "bulan", "cara", "prakiraan", "bawah", "atas"]).to_csv(AKAR / "hasil" / "prakiraan.csv", index=False)
    (AKAR / "web" / "forecast.json").write_text(json.dumps(web, separators=(",", ":")), encoding="utf-8")
    galat = menilai.mean().sort_values()                                     # rata-rata delapan bahan, sejak 2025
    (AKAR / "web" / "methods.json").write_text(json.dumps([[c, round(g, 1)] for c, g in galat.items()], separators=(",", ":")), encoding="utf-8")
    print(ringkas.to_string(index=False))
    print("\nRata-rata galat delapan bahan sejak 2025, menurut cara (persen)\n" + galat.round(1).to_string())


if __name__ == "__main__":
    main()
