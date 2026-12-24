"""Ambil harga hasil survei dari data Bank Dunia, periksa, lalu ringkas per bulan, pasar, provinsi, dan wilayah.

Pemakaian:
    python olah_data.py                      # file terbaru di data/mentah/ (.zip atau .csv)
    python olah_data.py --data lokasi/file.zip
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

AKAR = Path(__file__).resolve().parent
BAHAN = {"rice": "Beras", "eggs": "Telur ayam", "meat_chicken": "Daging ayam", "meat_beef": "Daging sapi",
         "onions": "Bawang merah", "garlic": "Bawang putih", "oil": "Minyak goreng", "sugar": "Gula pasir"}
MULAI = pd.Timestamp("2020-01-01")   # sejak bulan ini survei berjalan rutin di sekitar 200 pasar
MIN_PASAR = 100                      # bulan dengan pasar lebih sedikit tidak dipakai untuk harga nasional
MIN_BAHAN = 7                        # indeks sebuah pasar butuh paling sedikit 7 dari 8 bahan

# Data ini masih memakai provinsi lama: Papua dan Papua Barat belum dipecah.
WILAYAH = {
    "Sumatera": ["Aceh", "Sumatera Utara", "Sumatera Barat", "Riau", "Kepulauan Riau", "Jambi", "Sumatera Selatan", "Bengkulu",
                 "Lampung", "Kepulauan Bangka Belitung"],
    "Jawa": ["Banten", "DKI Jakarta", "Jawa Barat", "Jawa Tengah", "Daerah Istimewa Yogyakarta", "Jawa Timur"],
    "Kalimantan": ["Kalimantan Barat", "Kalimantan Tengah", "Kalimantan Selatan", "Kalimantan Timur", "Kalimantan Utara"],
    "Bali dan Nusa Tenggara": ["Bali", "Nusa Tenggara Barat", "Nusa Tenggara Timur"],
    "Sulawesi": ["Sulawesi Utara", "Gorontalo", "Sulawesi Tengah", "Sulawesi Barat", "Sulawesi Selatan", "Sulawesi Tenggara"],
    "Maluku dan Papua": ["Maluku", "Maluku Utara", "Papua", "Papua Barat"],
}
KE_WILAYAH = {provinsi: wilayah for wilayah, anggota in WILAYAH.items() for provinsi in anggota}

# Untuk memastikan kolom yang dipakai benar: rata-rata eceran nasional PIHPS Bank Indonesia, 13 November 2026, dikutip ANTARA
# (https://www.antaranews.com/berita/5850787/pihps-catat-harga-cabai-rawit-rp93400-kg-telur-ayam-rp28900-kg)
BULAN_PIHPS = pd.Timestamp("2026-11-01")
PIHPS = {"rice": ("Beras kualitas medium II", 16550), "eggs": ("Telur ayam ras", 28900), "meat_chicken": ("Daging ayam ras segar", 38400),
         "meat_beef": ("Daging sapi kualitas I", 153200), "onions": ("Bawang merah", 37600), "garlic": ("Bawang putih", 38300),
         "oil": ("Minyak goreng kemasan bermerek I", 24450), "sugar": ("Gula pasir lokal", 19650)}


def muat(berkas):
    if berkas is None:
        folder = AKAR / "data" / "mentah"
        pilihan = sorted([*folder.glob("IDN_RTFP_mkt_*.zip"), *folder.glob("IDN_RTFP_mkt_*.csv")], key=lambda p: p.stem)
        if not pilihan:
            sys.exit("File IDN_RTFP_mkt_*.zip tidak ada di data/mentah/. Cara mengunduhnya ada di README.md.")
        berkas = pilihan[-1]
    print(f"Membaca {berkas.name}")
    kolom = ["adm1_name", "adm2_name", "mkt_name", "lat", "lon", "geo_id", "price_date", *BAHAN, *(f"c_{b}" for b in BAHAN)]
    semua = pd.read_csv(berkas, usecols=kolom, parse_dates=["price_date"]).rename(columns={"price_date": "bulan"})
    # Baris "Market Average" dipisah: isinya hasil model, bukan rata-rata survei.
    jadi = semua["adm1_name"] == "Market Average"
    return semua[~jadi].copy(), semua[jadi].set_index("bulan")


def rapi(nama):
    """KOTA TANGERANG menjadi Kota Tangerang, DKI JAKARTA menjadi DKI Jakarta."""
    return nama.title().replace("Dki ", "DKI ").replace("Di ", "di ")


def buang_janggal(pasar):
    """Kosongkan harga survei yang kurang dari sepertiga atau lebih dari tiga kali harga tengah bulan itu."""
    bersih, dibuang = pasar.copy(), 0
    for b in BAHAN:
        tengah = pasar.groupby("bulan")[b].transform("median")
        janggal = pasar[b].notna() & ((pasar[b] < tengah / 3) | (pasar[b] > tengah * 3))
        bersih.loc[janggal, b] = float("nan")
        dibuang += int(janggal.sum())
    return bersih, dibuang


def harga_nasional(pasar):
    survei = pasar[pasar["bulan"] >= MULAI]
    jumlah = survei.groupby("bulan")[list(BAHAN)].count()
    tengah = survei.groupby("bulan")[list(BAHAN)].median().where(jumlah >= MIN_PASAR)
    terakhir = jumlah.index[(jumlah >= MIN_PASAR).all(axis=1)].max()
    return tengah.loc[:terakhir], jumlah.loc[:terakhir], terakhir


def perubahan(pasar, awal, akhir):
    """Bandingkan pasar yang sama di dua bulan, supaya perubahan bukan karena pasarnya berganti."""
    baris = []
    for b, nama in BAHAN.items():
        p = pasar[pasar["bulan"].isin([awal, akhir])].pivot(index="geo_id", columns="bulan", values=b).dropna()
        ubah = 100 * (p[akhir] / p[awal] - 1)
        baris.append((nama, len(p), p[awal].median(), p[akhir].median(), round(ubah.median(), 1), round(100 * (ubah > 0).mean(), 1)))
    return pd.DataFrame(baris, columns=["bahan", "pasar", "harga_awal", "harga_akhir", "perubahan_persen", "persen_pasar_naik"]) \
             .sort_values("perubahan_persen", ascending=False)


def harga_relatif(pasar, nasional):
    """Harga tiap pasar dibagi harga tengah nasional bulan itu. Kolom "semua" adalah rata-ratanya, setiap bahan dihitung sama."""
    survei = pasar[pasar["bulan"].isin(nasional.index)]
    relatif = survei[list(BAHAN)] / nasional.loc[survei["bulan"], list(BAHAN)].to_numpy()
    semua = relatif.mean(axis=1).where(relatif.notna().sum(axis=1) >= MIN_BAHAN)
    return relatif.assign(semua=semua, bulan=survei["bulan"], geo_id=survei["geo_id"], wilayah=survei["adm1_name"].map(rapi).map(KE_WILAYAH))


def selisih(relatif):
    """1,22 kali harga tengah nasional menjadi 22,0 persen di atasnya."""
    return (100 * (relatif - 1)).round(1)


def per_wilayah(relatif, akhir):
    """Selisih dari harga tengah nasional dalam 12 bulan terakhir: rata-rata per pasar dulu, lalu nilai tengah per wilayah."""
    setahun = relatif[relatif["bulan"] > akhir - pd.DateOffset(years=1)]
    pasar = setahun.groupby(["wilayah", "geo_id"])[["semua", *BAHAN]].mean()
    tabel = selisih(pasar.groupby(level="wilayah").median()).loc[list(WILAYAH)]
    tabel.insert(0, "pasar", pasar["semua"].groupby(level="wilayah").count())
    return tabel.reset_index()


def per_wilayah_per_tahun(relatif):
    """Indeks semua bahan per tahun, hanya dari pasar yang punya indeks di setiap tahun. Juga korelasi urutan tahun pertama dan terakhir."""
    pasar = relatif.groupby(["wilayah", "geo_id", relatif["bulan"].dt.year.rename("tahun")])["semua"].mean().unstack().dropna()
    tabel = selisih(pasar.groupby(level="wilayah").median()).loc[list(WILAYAH)]
    tabel.insert(0, "pasar", pasar.groupby(level="wilayah").size())
    korelasi = pasar.rank()[[pasar.columns[0], pasar.columns[-1]]].corr().iloc[0, 1]
    return tabel.reset_index(), round(korelasi, 2), len(pasar)


def bandingkan_pihps(pasar, akhir):
    """Rata-rata di data ini dibanding rata-rata nasional PIHPS di bulan yang sama. Rata-rata, bukan nilai tengah, karena PIHPS begitu."""
    rata = pasar[pasar["bulan"] == akhir][list(BAHAN)].mean()
    return pd.DataFrame([(nama, PIHPS[b][0], PIHPS[b][1], round(rata[b]), round(100 * (rata[b] / PIHPS[b][1] - 1), 1)) for b, nama in BAHAN.items()],
                        columns=["bahan", "jenis_di_pihps", "harga_pihps", "rata_rata_di_data_ini", "selisih_persen"])


def cakupan_survei(mentah):
    """Berapa bagian harga di file yang benar-benar dikumpulkan di pasar, per tahun."""
    per_tahun = mentah.groupby(mentah["bulan"].dt.year.rename("tahun"))
    harga = per_tahun[list(BAHAN)].count().sum(axis=1)
    return pd.DataFrame({"harga_survei": harga, "semua_harga": per_tahun.size() * len(BAHAN)}) \
             .assign(persen_survei=lambda d: (100 * d["harga_survei"] / d["semua_harga"]).round(1)).reset_index()


def cara_survei(mentah):
    """Apakah harga dicatat dengan cara yang sama sebelum dan sesudah survei terputus di awal 2024?"""
    baris = []
    for b, nama in BAHAN.items():
        harga = mentah.pivot(index="bulan", columns="geo_id", values=b)
        lalu = harga.shift(1)
        isi = [nama]
        for awal, akhir in (("2020-01-01", "2024-01-01"), ("2024-06-01", None)):
            kini, sebelumnya = harga.loc[awal:akhir].stack().dropna(), lalu.loc[awal:akhir].stack().dropna()
            pasangan = kini.index.intersection(sebelumnya.index)      # pasar yang disurvei di dua bulan berurutan
            isi += [round(100 * (kini % 250 == 0).mean(), 1), round(100 * (kini[pasangan] == sebelumnya[pasangan]).mean(), 1)]
        baris.append(isi)
    return pd.DataFrame(baris, columns=["bahan", "kelipatan_250_sampai_jan_2024", "tidak_berubah_sampai_jan_2024",
                                        "kelipatan_250_sejak_jun_2024", "tidak_berubah_sejak_jun_2024"])


def bandingkan_market_average(survei, rata_model, setahun, akhir):
    """Perubahan setahun menurut survei di pasar yang sama, dan menurut baris Market Average."""
    baris = [(nama, survei.loc[nama, "perubahan_persen"],
              round(100 * (rata_model.loc[akhir, f"c_{b}"] / rata_model.loc[setahun, f"c_{b}"] - 1), 1))
             for b, nama in BAHAN.items()]
    return pd.DataFrame(baris, columns=["bahan", "survei_persen", "market_average_persen"]) \
             .assign(selisih_poin=lambda d: (d["market_average_persen"] - d["survei_persen"]).round(1)) \
             .sort_values("selisih_poin", ascending=False)


def cek(mentah, dibuang, jumlah, cakupan, cara, banding, pihps):
    """Setiap baris: apa yang diperiksa, nilainya, apakah aman, dan apa yang dilakukan kalau tidak aman."""
    nilai = mentah[list(BAHAN)]
    dipakai = mentah[(mentah["bulan"] >= MULAI) & (mentah["bulan"] <= jumlah.index.max())]
    kosong = int((dipakai.groupby("geo_id")[list(BAHAN)].count().sum(axis=1) == 0).sum())
    di_luar = ~(mentah["lat"].between(-11.1, 6.1) & mentah["lon"].between(95, 141.1))
    tanpa_survei = int((cakupan["harga_survei"] == 0).sum())
    sedikit = int((jumlah["rice"] < MIN_PASAR).sum())
    minyak = cara.set_index("bahan").loc["Minyak goreng"]
    sebelum, sesudah = minyak["kelipatan_250_sampai_jan_2024"], minyak["kelipatan_250_sejak_jun_2024"]
    terjauh = banding.loc[banding["selisih_poin"].abs().idxmax()]
    if pihps is not None:
        jauh = pihps.loc[pihps["selisih_persen"].abs().idxmax()]
    baris = [
        ("Pasar dan bulan ganda", int(mentah.duplicated(["geo_id", "bulan"]).sum()), lambda n: n == 0, ""),
        ("Harga survei nol atau negatif", int((nilai <= 0).sum().sum()), lambda n: n == 0, ""),
        ("Pasar dengan koordinat di luar Indonesia", int(mentah.loc[di_luar, "geo_id"].nunique()), lambda n: n == 0, ""),
        ("Harga hasil survei, persen dari semua harga di file", round(100 * nilai.notna().mean().mean(), 1), lambda n: n > 90,
         "Harga perkiraan model tidak dipakai"),
        ("Tahun tanpa satu pun harga survei", tanpa_survei, lambda n: n == 0, "Analisis dimulai Januari 2020"),
        ("Harga hasil survei sejak Januari 2020, persen", round(100 * dipakai[list(BAHAN)].notna().mean().mean(), 1), lambda n: n > 80, ""),
        ("Pasar tanpa satu pun harga survei sejak 2020", kosong, lambda n: n == 0, "Pasar itu tidak ikut dihitung"),
        (f"Bulan dengan survei di kurang dari {MIN_PASAR} pasar", sedikit, lambda n: n == 0, "Harga nasional bulan itu dikosongkan"),
        ("Harga survei yang janggal", dibuang, lambda n: n == 0, "Harga itu dikosongkan"),
        (f"Selisih terbesar baris Market Average dengan survei ({terjauh['bahan']}), poin persen", terjauh["selisih_poin"], lambda n: abs(n) <= 2,
         "Baris Market Average tidak dipakai"),
        ("Harga minyak kelipatan Rp250, naik berapa poin persen sejak Juni 2024", round(sesudah - sebelum, 1), lambda n: abs(n) <= 10,
         f"Cara survei berubah ({sebelum}% menjadi {sesudah}%), jadi perubahan kecil di sekitar 2024 tidak ditafsirkan"),
        *([] if pihps is None else [(f"Selisih terbesar dari PIHPS Bank Indonesia ({jauh['bahan']}), persen", jauh["selisih_persen"], lambda n: abs(n) <= 5, "")]),
    ]
    return pd.DataFrame([(nama, n, "LOLOS" if aman(n) else "PERLU DICEK", "" if aman(n) else tindakan) for nama, n, aman, tindakan in baris],
                        columns=["pemeriksaan", "nilai", "status", "tindak_lanjut"])


def tulis_json(pasar, nasional, relatif, setahun, sejak_2020, wilayah, tahunan, tujuan):
    """Data untuk halaman web: daftar pasar, harga per bahan, indeks semua bahan, dan ringkasannya."""
    tujuan.mkdir(parents=True, exist_ok=True)

    def simpan(nama, isi):
        (tujuan / f"{nama}.json").write_text(json.dumps(isi, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    survei = pasar[(pasar["bulan"] >= MULAI) & (pasar["bulan"] <= nasional.index.max())]
    ada = survei.groupby("geo_id")[list(BAHAN)].count().sum(axis=1)
    daftar = survei[survei["geo_id"].isin(ada.index[ada > 0])].drop_duplicates("geo_id").sort_values(["adm1_name", "mkt_name"])
    simpan("markets", {
        "months": [b.strftime("%Y-%m") for b in nasional.index],
        "markets": [[m.mkt_name.split(" (")[0], rapi(m.adm2_name), rapi(m.adm1_name), round(m.lat, 2), round(m.lon, 2)] for m in daftar.itertuples()],
    })
    angka = lambda x: None if pd.isna(x) else int(round(x))

    def tabel(data, kolom, nasional_kolom):
        isi = data.pivot(index="geo_id", columns="bulan", values=kolom).reindex(index=daftar["geo_id"], columns=nasional.index)
        return {"national": [angka(x) for x in nasional_kolom], "prices": [[angka(x) for x in baris] for baris in isi.to_numpy()]}

    for b in BAHAN:
        simpan(b, tabel(survei, b, nasional[b]))
    # Indeks semua bahan memakai bentuk yang sama: 100 berarti sama dengan harga tengah nasional.
    simpan("all", tabel(relatif.assign(semua=100 * relatif["semua"]), "semua", nasional["rice"].where(nasional["rice"].isna(), 100)))
    ubah = {nama: t.set_index("bahan")["perubahan_persen"] for nama, t in (("year", setahun), ("since_2020", sejak_2020))}
    simpan("changes", {b: {"price": angka(nasional[b].iloc[-1]), **{k: float(v[nama]) for k, v in ubah.items()}} for b, nama in BAHAN.items()})
    tahun = [k for k in tahunan.columns if k not in ("wilayah", "pasar")]
    simpan("regions", {"names": list(WILAYAH), "differences": {k: wilayah[k].tolist() for k in ("semua", *BAHAN)},
                       "years": [int(k) for k in tahun], "index": tahunan[tahun].values.tolist()})
    return len(daftar)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path)
    parser.add_argument("--web", type=Path, default=AKAR / "web", help="folder tujuan file JSON untuk halaman web")
    pilihan = parser.parse_args()

    mentah, rata_model = muat(pilihan.data)
    pasar, dibuang = buang_janggal(mentah)
    nasional, jumlah, akhir = harga_nasional(pasar)
    pasar[(pasar["bulan"] >= MULAI) & (pasar["bulan"] <= akhir)][["bulan", "geo_id", *BAHAN]] \
        .to_csv(AKAR / "data" / "harga_survei.csv", index=False)          # dibaca oleh lebaran.py
    setahun = akhir - pd.DateOffset(years=1)
    ubah_setahun, ubah_2020 = perubahan(pasar, setahun, akhir), perubahan(pasar, MULAI, akhir)
    cakupan, cara = cakupan_survei(mentah), cara_survei(mentah)
    banding = bandingkan_market_average(ubah_setahun.set_index("bahan"), rata_model, setahun, akhir)
    relatif = harga_relatif(pasar, nasional)
    wilayah = per_wilayah(relatif, akhir)
    tahunan, korelasi, tetap = per_wilayah_per_tahun(relatif)
    pihps = bandingkan_pihps(pasar, akhir) if akhir == BULAN_PIHPS else None

    di_akhir = pasar[pasar["bulan"] == akhir].assign(provinsi=lambda d: d["adm1_name"].map(rapi)).groupby("provinsi")
    provinsi = di_akhir[list(BAHAN)].median().round(0)
    provinsi.insert(0, "pasar", di_akhir["rice"].count())          # 0 = provinsi itu tidak disurvei di bulan terakhir
    beras = pasar.groupby("bulan")["rice"].agg(["count", "mean", "median"]).loc[setahun:akhir].round(0)
    beras["rata_model_per_pasar"] = pasar.groupby("bulan")["c_rice"].mean().round(0)
    beras["baris_market_average"] = rata_model["c_rice"].round(0)

    hasil = {
        "cek_data": cek(mentah, dibuang, jumlah, cakupan, cara, banding, pihps),
        "cakupan_survei": cakupan,
        "cara_survei": cara,
        "harga_nasional": nasional.round(0).join(jumlah["rice"].rename("pasar_beras")).reset_index(),
        "perubahan_setahun": ubah_setahun,
        "perubahan_sejak_2020": ubah_2020,
        "harga_provinsi": provinsi.sort_values("rice").reset_index(),
        "selisih_wilayah": wilayah,
        "selisih_wilayah_per_tahun": tahunan,
        "survei_vs_market_average": banding,
        "beras_survei_vs_market_average": beras.rename(columns={"count": "pasar", "mean": "rata_survei", "median": "tengah_survei"}).reset_index(),
        **({} if pihps is None else {"survei_vs_pihps": pihps}),
    }
    (AKAR / "hasil").mkdir(exist_ok=True)
    for nama, tabel in hasil.items():
        tabel.to_csv(AKAR / "hasil" / f"{nama}.csv", index=False)
    n = tulis_json(pasar, nasional, relatif, ubah_setahun, ubah_2020, wilayah, tahunan, pilihan.web)

    print(f"Survei terakhir: {akhir:%Y-%m}, {n} pasar punya harga survei\n")
    for b in hasil["cek_data"].itertuples():
        print(f"  {b.status:<12} {b.pemeriksaan}: {b.nilai:g}")
        if b.tindak_lanjut:
            print(f"{'':15}Tindak lanjut: {b.tindak_lanjut}")
    print("\nSelisih dari harga tengah nasional per wilayah, 12 bulan terakhir (persen)\n" + wilayah.to_string(index=False))
    print(f"\nIndeks semua bahan per tahun, pasar yang sama (persen)\n{tahunan.to_string(index=False)}")
    print(f"Korelasi urutan {tetap} pasar, {tahunan.columns[2]} dan {tahunan.columns[-1]}: {korelasi}")
    print("\nPerubahan harga setahun, pasar yang sama\n" + ubah_setahun.to_string(index=False))


if __name__ == "__main__":
    main()
