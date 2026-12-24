"""Gambar grafik README dari file di folder hasil/. Jalankan setelah olah_data.py dan lebaran.py.

Judul, bulan, dan angka di grafik dibaca dari datanya, jadi tetap benar kalau datanya diperbarui.
"""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colors, font_manager
from matplotlib.patches import Rectangle

AKAR = Path(__file__).resolve().parent
LATAR, HITAM, PUTIH = "#86c8ff", "#000000", "#ffffff"     # hitam = yang perlu dilihat, putih = pembanding
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]

terpasang = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update({
    "font.family": next((f for f in ("Archivo", "Arial") if f in terpasang), "DejaVu Sans"),
    "text.color": HITAM, "axes.edgecolor": HITAM, "xtick.color": HITAM, "ytick.color": HITAM,
})


def baca(nama):
    with open(AKAR / "hasil" / f"{nama}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def persen(x, tanda=True):
    if x == 0:
        return "0%"
    awalan = ("+" if x > 0 else "−") if tanda else ""
    return f"{awalan}{abs(x):.1f}%".replace(".", ",")


def persen_bulat(x):
    """Tanpa angka di belakang koma. Setengah dibulatkan menjauhi nol, sama seperti di halaman web."""
    return persen(math.copysign(math.floor(abs(x) + 0.5), x)).replace(",0", "")


def arah(x):
    return f"{'naik' if x >= 0 else 'turun'} {persen(x, tanda=False)}"


def rupiah(x):
    return f"Rp{x:,.0f}".replace(",", ".")


def nama_bulan(teks):
    """2026-11-01 menjadi November 2026."""
    tahun, bulan = teks.split("-")[:2]
    return f"{BULAN[int(bulan) - 1]} {tahun}"


def pas(gambar, teks, lebar):
    """Kecilkan teks kalau lebih lebar dari ruangnya. Perlu karena huruf pengganti Archivo bisa lebih lebar."""
    kini = teks.get_window_extent(gambar.canvas.get_renderer()).width / gambar.bbox.width
    if kini > lebar:
        teks.set_fontsize(teks.get_fontsize() * lebar / kini)


def bidang(judul, keterangan, tinggi=5, **tepi):
    gambar, ax = plt.subplots(figsize=(8, tinggi), dpi=200)
    gambar.subplots_adjust(**{"left": 0.05, "right": 0.95, "top": 0.68, "bottom": 0.1, **tepi})
    pas(gambar, gambar.text(0.05, 1 - 0.4 / tinggi, judul, fontsize=19, fontweight="bold", va="center"), 0.9)
    pas(gambar, gambar.text(0.05, 1 - 0.7 / tinggi, keterangan, fontsize=10.5, va="top", linespacing=1.5), 0.9)
    ax.set_facecolor("none")
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(length=0, labelsize=10.5, pad=7)
    return gambar, ax


def grafik_market_average():
    data = baca("beras_survei_vs_market_average")
    beras = next(b for b in baca("survei_vs_market_average") if b["bahan"] == "Beras")
    pasar = next(b["pasar"] for b in baca("perubahan_setahun") if b["bahan"] == "Beras")
    baris = [float(b["baris_market_average"]) for b in data]
    # Bulan dengan kurang dari 100 pasar dilewati, sama seperti di harga nasional.
    survei = [(i, float(b["tengah_survei"])) for i, b in enumerate(data) if int(b["pasar"]) >= 100]
    ujung = len(data) - 1

    gambar, ax = bidang(f"Baris Market Average {arah(float(beras['market_average_persen']))}, surveinya {arah(float(beras['survei_persen']))}",
                        f"Harga beras per kilo, {nama_bulan(data[0]['bulan'])} sampai {nama_bulan(data[-1]['bulan'])}.\n"
                        f"Perubahan menurut survei dihitung di {pasar} pasar yang sama.", left=0.15, right=0.74, top=0.72)
    ax.plot(*zip(*survei), color=PUTIH, linewidth=5, solid_capstyle="round", solid_joinstyle="round")
    ax.plot(range(len(baris)), baris, color=HITAM, linewidth=5, solid_capstyle="round", solid_joinstyle="round")
    semua = baris + [n for _, n in survei]
    garis = range(int(min(semua) // 1000 * 1000), int(max(semua) // 1000 * 1000) + 1001, 1000)
    ax.set_ylim(garis[0] - 100, garis[-1] + 100)
    ax.set_yticks(garis, [rupiah(v) for v in garis])
    ax.yaxis.grid(True, color=HITAM, alpha=0.16, linewidth=1)
    titik = [0, 3, 6, 9, ujung]
    nama = [nama_bulan(data[i]["bulan"]).split() for i in titik]
    ax.set_xticks(titik, [f"{b[:3]} {t}" if i in (0, ujung) else b[:3] for i, (b, t) in zip(titik, nama)])
    for nilai, keterangan in ((baris[-1], "baris Market Average"), (survei[-1][1], "harga tengah survei")):
        ax.text(ujung + 0.4, nilai, rupiah(nilai), fontsize=17, fontweight="bold", va="bottom")
        ax.text(ujung + 0.4, nilai - 60, keterangan, fontsize=11, va="top")
    gambar.savefig(AKAR / "gambar" / "market-average.png", facecolor=LATAR)


def campur(dasar, tujuan, bagian):
    """Warna di antara dasar (bagian = 0) dan tujuan (bagian = 1)."""
    a, b = colors.to_rgb(dasar), colors.to_rgb(tujuan)
    return tuple(x + (y - x) * bagian for x, y in zip(a, b))


def grafik_wilayah():
    """Satu kotak per bahan dan wilayah. Warnanya sama dengan peta: hitam lebih mahal dari harga tengah nasional, putih lebih murah."""
    data = {b.pop("wilayah"): b for b in baca("selisih_wilayah")}
    bahan = {"rice": "Beras", "eggs": "Telur ayam", "meat_chicken": "Daging ayam", "meat_beef": "Daging sapi", "onions": "Bawang merah",
             "garlic": "Bawang putih", "oil": "Minyak goreng", "sugar": "Gula pasir"}
    timur = data["Maluku dan Papua"]
    urutan = ["semua", *sorted(bahan, key=lambda b: -float(timur[b]))]
    termahal = max(data, key=lambda w: float(data[w]["semua"]))
    gambar, ax = bidang(f"{termahal} paling mahal, terutama {bahan[urutan[1]].lower()}",
                        "Selisih dari harga tengah nasional dalam setahun terakhir. Hitam lebih mahal, putih lebih murah.",
                        tinggi=5.8, left=0.2, right=0.96, top=0.755, bottom=0.03)
    for i, b in enumerate(urutan):
        for j, wilayah in enumerate(data):
            nilai = float(data[wilayah][b])
            warna = campur(LATAR, HITAM, min(nilai / 45, 1) ** 0.8) if nilai > 0 else campur(LATAR, PUTIH, min(-nilai / 14, 1) ** 0.8)
            ax.add_patch(Rectangle((j + 0.02, -i - 0.96), 0.96, 0.92, color=warna, linewidth=0))
            ax.text(j + 0.5, -i - 0.5, persen_bulat(nilai), ha="center", va="center", fontsize=12,
                    fontweight="bold" if abs(nilai) >= 10 else "normal", color=PUTIH if nilai > 14 else HITAM)
        ax.text(-0.12, -i - 0.5, "Semua bahan" if b == "semua" else bahan[b], ha="right", va="center", fontsize=12, fontweight="bold" if b == "semua" else "normal")
    for j, wilayah in enumerate(data):
        pas(gambar, ax.text(j + 0.5, 0.12, wilayah.replace(" dan ", " dan\n"), ha="center", va="bottom", fontsize=10.5, fontweight="bold", linespacing=1.15), 0.122)
    ax.axhline(-1, color=LATAR, linewidth=5)
    ax.set_xlim(0, len(data))
    ax.set_ylim(-len(urutan), 0)
    ax.set_xticks([])
    ax.set_yticks([])
    gambar.savefig(AKAR / "gambar" / "wilayah.png", facecolor=LATAR)


def grafik_lebaran():
    """Satu titik per tahun. Hitam untuk bahan yang tidak pernah turun di sekitar Lebaran, putih untuk yang tidak konsisten."""
    tabel = {b["bahan"]: b for b in baca("kenaikan_lebaran")}
    data = {b: {t: float(n) for t, n in baris.items() if t.isdigit() and n} for b, baris in tabel.items()}
    rata = {b: float(baris["rata_rata"]) for b, baris in tabel.items()}
    ikut = sorted((b for b in data if min(data[b].values()) >= 0), key=lambda b: -rata[b])
    urutan = ikut + sorted((b for b in data if b not in ikut), key=lambda b: max(data[b].values()) - min(data[b].values()))
    kiri, kanan = -20, 34                      # titik di luar batas digambar di tepi dan diberi angkanya
    gambar, ax = bidang(f"Harga {ikut[0].lower()} naik di setiap Lebaran, beras tidak bergerak",
                        "Satu titik adalah satu Lebaran sejak 2020, kecuali 2024 yang tidak disurvei. Harga di bulan Lebaran\n"
                        "dan bulan sesudahnya dibanding bulan-bulan di kedua sisinya, di pasar yang sama.", tinggi=5.4, left=0.2, right=0.95, top=0.76, bottom=0.09)
    ax.axvline(0, color=HITAM, linewidth=1.5)
    for i, b in enumerate(urutan):
        ax.plot([kiri, kanan], [-i, -i], color=HITAM, alpha=0.16, linewidth=1, zorder=0)
        ax.text(kiri - 1, -i, b, ha="right", va="center", fontsize=12, fontweight="bold" if b in ikut else "normal")
        for t, n in data[b].items():
            ax.scatter(min(n, kanan), -i, s=105, color=HITAM if b in ikut else PUTIH, edgecolor=LATAR, linewidth=1.2, zorder=2, clip_on=False)
            if n > kanan:
                ax.text(kanan + 0.6, -i + 0.42, f"{persen_bulat(n)} pada {t}", ha="right", va="center", fontsize=10.5)
    ax.text(max(data[ikut[0]].values()) + 1.6, 0, f"rata-rata {persen(rata[ikut[0]])}", va="center", fontsize=12, fontweight="bold")
    ax.set_xlim(kiri, kanan)
    ax.set_ylim(-len(urutan) + 0.4, 0.6)
    ax.set_xticks(range(kiri, kanan, 10), [persen_bulat(x) for x in range(kiri, kanan, 10)])
    ax.set_yticks([])
    gambar.savefig(AKAR / "gambar" / "lebaran.png", facecolor=LATAR)


def grafik_setahun():
    data = baca("perubahan_setahun")
    bulan = baca("beras_survei_vs_market_average")
    gambar, ax = bidang(f"{data[0]['bahan']} paling naik, {data[-1]['bahan'].lower()} paling turun",
                        f"Perubahan harga dari {nama_bulan(bulan[0]['bulan'])} ke {nama_bulan(bulan[-1]['bulan'])}, dibandingkan di pasar yang sama.",
                        left=0.05, right=0.95, top=0.78, bottom=0.05)
    for i, b in enumerate(data):
        ubah = float(b["perubahan_persen"])
        ax.barh(-i, ubah, height=0.78, color=HITAM if ubah > 0 else PUTIH)
        ax.text(-0.4 if ubah >= 0 else 0.4, -i, b["bahan"], ha="right" if ubah >= 0 else "left", va="center", fontsize=12)
        ax.text(ubah + (0.35 if ubah >= 0 else -0.35), -i, persen(ubah), ha="left" if ubah >= 0 else "right", va="center", fontsize=14, fontweight="bold")
    ax.axvline(0, color=HITAM, linewidth=1.5)
    nilai = [float(b["perubahan_persen"]) for b in data]
    ax.set_xlim(min(nilai) - 4, max(nilai) + 4.4)
    ax.set_xticks([])
    ax.set_yticks([])
    gambar.savefig(AKAR / "gambar" / "perubahan-setahun.png", facecolor=LATAR)


if __name__ == "__main__":
    (AKAR / "gambar").mkdir(exist_ok=True)
    grafik_wilayah()
    grafik_lebaran()
    grafik_setahun()
    grafik_market_average()
    print("Grafik disimpan di gambar/")
