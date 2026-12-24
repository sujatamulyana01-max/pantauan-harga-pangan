/* Tabel dan grafik di bawah peta. File .json ditulis oleh olah_data.py, lebaran.py, dan prakiraan.py. */
(() => {
  const sel = (nama, teks, lingkup) => {
    const e = document.createElement(nama);
    e.textContent = teks;
    if (lingkup) e.scope = lingkup;
    return e;
  };
  const baris = (...isi) => {
    const tr = document.createElement('tr');
    tr.append(...isi);
    return tr;
  };

  /** Gambar ulang setiap kali lebarnya berubah, supaya tulisan di grafik tidak ikut mengecil. */
  function ikutiLebar(svg, lukis) {
    let lebar = 0;
    const cek = () => {
      const kini = svg.parentElement.clientWidth;
      if (!kini || kini === lebar) return;
      lebar = kini;
      const tinggi = lukis(lebar);
      svg.setAttribute('viewBox', `0 0 ${lebar} ${tinggi}`);
      svg.style.height = `${tinggi}px`;
    };
    cek();
    new ResizeObserver(cek).observe(svg.parentElement);
  }

  /** Warna yang sama dengan peta: biru sama dengan nasional, makin hitam makin mahal, makin putih makin murah. */
  function warna(nilai) {
    const biru = [134, 200, 255];
    const [tujuan, bagian] = nilai > 0 ? [0, Math.min(nilai / 45, 1) ** 0.8] : [255, Math.min(-nilai / 14, 1) ** 0.8];
    return `rgb(${biru.map(w => Math.round(w + (tujuan - w) * bagian)).join(' ')})`;
  }

  function tabelWilayah({ names, differences }) {
    const PENGGAL = { Kalimantan: 'Kali\u00admantan', Sumatera: 'Suma\u00adtera', Sulawesi: 'Sula\u00adwesi', 'Bali dan Nusa Tenggara': 'Bali dan Nusa Teng\u00adgara' };
    const timur = names.length - 1;
    const urutan = Object.keys(NAMA).sort((a, b) => differences[b][timur] - differences[a][timur]);
    cari('.panas thead').append(baris(sel('td', ''), ...names.map(nama => sel('th', PENGGAL[nama] ?? nama, 'col'))));
    ['semua', ...urutan].forEach(bahan => {
      cari('.panas tbody').append(baris(sel('th', NAMA[bahan] ?? 'Semua bahan', 'row'), ...differences[bahan].map(nilai => {
        const kotak = sel('td', persenBulat(nilai));
        kotak.style.background = warna(nilai);
        if (nilai > 14) kotak.style.color = '#fff';
        if (Math.abs(nilai) >= 10) kotak.style.fontWeight = 700;
        return kotak;
      })));
    });
  }

  /** Enam garis, satu per wilayah. Yang menonjol diberi nama sendiri, empat yang berimpit diberi satu nama. */
  function grafikTahunan({ names, years, index }) {
    const svg = cari('.tahunan');
    ikutiLebar(svg, lebar => {
      const [kiri, kanan, atas, dasar] = [48, lebar - 52, 30, 300];
      const x = i => kiri + i / (years.length - 1) * (kanan - kiri);
      const y = nilai => dasar - (nilai + 10) / 40 * (dasar - atas);
      svg.replaceChildren();
      [-10, 0, 10, 20, 30].forEach(n => svg.append(buat('line', { class: n ? 'bantu' : 'nol', x1: kiri, x2: kanan, y1: y(n), y2: y(n) }), buat('text', { x: 0, y: y(n) + 5 }, persenBulat(n))));
      years.forEach((tahun, i) => {
        if (lebar < 560 && i % 2) return;                    // di layar kecil cukup dua tahun sekali
        svg.append(buat('text', { x: x(i), y: dasar + 28, 'text-anchor': i === 0 ? 'start' : i === years.length - 1 ? 'end' : 'middle' }, tahun));
      });
      names.forEach((nama, k) => {
        const utama = nama === 'Maluku dan Papua';
        const kelas = utama ? 'utama' : nama === 'Kalimantan' ? 'kedua' : 'lain';
        svg.append(buat('polyline', { class: kelas, points: index[k].map((n, i) => `${x(i).toFixed(1)},${y(n).toFixed(1)}`).join(' ') }));
        if (kelas === 'lain') return;
        svg.append(buat('text', { class: kelas, x: kiri + 8, y: y(Math.max(index[k][0], index[k][1])) - 12 }, nama),
          buat('text', { class: kelas, x: kanan + 8, y: y(index[k].at(-1)) + 5 }, persenBulat(index[k].at(-1))));
      });
      const terendah = Math.min(...names.flatMap((nama, k) => (nama === 'Maluku dan Papua' || nama === 'Kalimantan' ? [] : index[k].slice(0, 3))));
      svg.append(buat('text', { class: 'lain', x: kiri + 8, y: y(terendah) + 22 }, 'Empat wilayah lain'));
      return dasar + 36;
    });
  }

  function grafikLebaran({ years, rises, average }) {
    const svg = cari('.lebaran');
    const ada = bahan => rises[bahan].filter(n => n !== null);
    const lebarSebaran = bahan => Math.max(...ada(bahan)) - Math.min(...ada(bahan));
    // Yang tidak pernah turun di sekitar Lebaran di atas, sisanya dari yang paling tenang.
    const ikut = Object.keys(NAMA).filter(bahan => Math.min(...ada(bahan)) >= 0).sort((a, b) => average[b] - average[a]);
    const lain = Object.keys(NAMA).filter(bahan => !ikut.includes(bahan)).sort((a, b) => lebarSebaran(a) - lebarSebaran(b));
    ikutiLebar(svg, lebar => {
      const kecil = lebar < 560;
      const [kiri, kanan, terendah, tertinggi, jarak] = [kecil ? 108 : 140, lebar - 14, -20, 34, 40];
      const x = nilai => kiri + (Math.min(nilai, tertinggi) - terendah) / (tertinggi - terendah) * (kanan - kiri);
      const dasar = 24 + 8 * jarak;
      svg.replaceChildren(buat('line', { class: 'nol', x1: x(0), x2: x(0), y1: 6, y2: dasar }));
      [...ikut, ...lain].forEach((bahan, k) => {
        const y = 26 + k * jarak;
        const utama = ikut.includes(bahan);
        svg.append(buat('line', { class: 'bantu', x1: kiri, x2: kanan, y1: y, y2: y }), buat('text', { class: utama ? 'utama' : '', x: 0, y: y + 5 }, NAMA[bahan]));
        rises[bahan].forEach((n, i) => {
          if (n === null) return;
          svg.append(buat('circle', { class: utama ? 'utama' : '', cx: x(n).toFixed(1), cy: y, r: kecil ? 6 : 7.5 }));
          if (n > tertinggi) svg.append(buat('text', { x: kanan + 7, y: y - 14, 'text-anchor': 'end' }, `${persenBulat(n)} pada ${years[i]}`));
        });
        if (!k) svg.append(buat('text', { class: 'utama', x: x(Math.max(...ada(bahan))) + 16, y: y + 5 }, (kecil ? '' : 'rata-rata ') + persen(average[bahan])));
      });
      const angka = lebar < 340 ? [-20, 0, 20] : [-20, -10, 0, 10, 20, 30];
      angka.forEach(n => svg.append(buat('text', { x: x(n), y: dasar + 16, 'text-anchor': 'middle' }, persenBulat(n))));
      return dasar + 24;
    });
  }

  function tabelPerubahan(ubah, prakiraan, akhir) {
    cari('[data-isi="bulan-harga"]').textContent = 'Harga ' + namaBulan(akhir);
    Object.keys(NAMA).sort((a, b) => ubah[b].year - ubah[a].year).forEach(bahan => {
      const { price, year, since_2020: sejak } = ubah[bahan];
      cari('.perubahan tbody').append(baris(sel('th', NAMA[bahan], 'row'),
        ...[rupiah(price), persen(year), persen(sejak), persen(prakiraan[bahan].error).replace('+', '')].map(teks => sel('td', teks))));
    });
    cari('.perubahan').hidden = false;
  }

  function tabelCara(cara) {
    const terbesar = Math.max(...cara.map(([, galat]) => galat));
    cara.forEach(([nama, galat], i) => {
      const batang = document.createElement('span');
      batang.className = 'batang';
      batang.style.width = `${100 * galat / terbesar}%`;
      const kepala = sel('th', nama[0].toUpperCase() + nama.slice(1), 'row');
      kepala.append(batang);
      const tr = baris(kepala, sel('td', persen(galat).replace('+', '')));
      if (!i) tr.className = 'dipakai';
      cari('.cara tbody').append(tr);
    });
  }

  Promise.all(['regions', 'lebaran', 'changes', 'forecast', 'methods', 'markets'].map(muat)).then(([wilayah, lebaran, ubah, prakiraan, cara, pasar]) => {
    tabelWilayah(wilayah);
    grafikTahunan(wilayah);
    grafikLebaran(lebaran);
    tabelPerubahan(ubah, prakiraan, pasar.months.at(-1));
    tabelCara(cara);
  }).catch(() => {
    document.querySelectorAll('.isi svg, .isi table').forEach(e => e.setAttribute('hidden', ''));       // pesan galatnya sudah ada di bagian peta
  });
})();
