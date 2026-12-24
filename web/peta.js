/* Peta pasar, penggeser bulan, dan satu pasar dibanding harga nasional.
   File .json di folder ini ditulis oleh olah_data.py dan prakiraan.py.
   "all" berisi indeks semua bahan, dengan bentuk yang sama: 100 berarti sama dengan harga tengah nasional. */
(() => {
  const peta = cari('.peta');
  const tip = cari('.tip');
  const penggeser = cari('input[type="range"]');
  const keluaran = cari('.baris-bulan output');
  const tombol = cari('.baris-bulan button');
  const pilihan = cari('#pasar');
  const kalimat = cari('.satu-pasar p');
  const grafik = cari('.garis');
  const simpanan = {};
  let bulanan, pasar, prakiraan, data;
  let bahan = 'all';
  let bulan = 0;
  let dipilih = 0;
  let titik = [];
  let cincin;
  let pemutar = 0;

  Object.entries({ all: 'Semua bahan', ...NAMA }).forEach(([kunci, nama]) => {
    const label = document.createElement('label');
    const radio = Object.assign(document.createElement('input'), { type: 'radio', name: 'bahan', value: kunci, checked: kunci === bahan });
    const teks = document.createElement('span');
    teks.textContent = nama;
    label.append(radio, teks);
    cari('.bahan').append(label);
  });

  async function mulai() {
    const [daftar, ramalan, semua] = await Promise.all(['markets', 'forecast', 'all'].map(muat));
    ({ months: bulanan, markets: pasar } = daftar);
    prakiraan = ramalan;
    simpanan.all = data = semua;
    bulan = bulanan.length - 1;
    penggeser.max = penggeser.value = bulan;
    dipilih = Math.max(0, pasar.findIndex(p => p[0] === 'Pasar Lama Sentani'));   // jauh di atas nasional, dan datanya lengkap sejak 2020

    peta.append(buat('path', { class: 'daratan', d: MAP.indonesia }));
    titik = renggangkan(pasar.map(p => [(p[4] - MAP.west) * MAP.scale, (MAP.north - p[3]) * MAP.scale])).map(([x, y]) => {
      const lingkaran = buat('circle', { cx: x.toFixed(1), cy: y.toFixed(1) });
      peta.append(lingkaran);
      return lingkaran;
    });
    cincin = buat('circle', { class: 'dipilih' });
    peta.append(cincin);

    const kelompok = {};
    pasar.forEach(([nama, kota, provinsi], urutan) => {
      if (!kelompok[provinsi]) {
        kelompok[provinsi] = Object.assign(document.createElement('optgroup'), { label: provinsi });
        pilihan.append(kelompok[provinsi]);
      }
      kelompok[provinsi].append(new Option(nama + ', ' + kota, urutan));
    });
    pilihan.value = dipilih;
    gambarBulan();
    gambarGrafik();
    new ResizeObserver(gambarGrafik).observe(grafik.parentElement);
    jangkauKeyboard();
    addEventListener('resize', jangkauKeyboard);
    tampakkan();
  }

  /* Di layar kecil hanya sebagian peta yang terlihat, jadi peta digeser sampai pasar pilihan berada di tengah. */
  function tampakkan() {
    const kotak = cari('.kotak-peta');
    kotak.scrollLeft = titik[dipilih].getAttribute('cx') / 1200 * peta.getBoundingClientRect().width - kotak.clientWidth / 2;
  }

  /* Di layar kecil peta dan tabel bisa digeser ke samping, jadi harus bisa dijangkau dengan keyboard juga. */
  function jangkauKeyboard() {
    document.querySelectorAll('.kotak-peta, .gulir').forEach(kotak => {
      if (kotak.scrollWidth > kotak.clientWidth + 1) kotak.tabIndex = 0;
      else kotak.removeAttribute('tabindex');
    });
  }

  /* Pasar di kota yang sama akan saling menutupi, jadi titik yang jaraknya kurang dari 11 digeser sedikit. */
  function renggangkan(tempat) {
    const hasil = tempat.map(t => t.slice());
    for (let putaran = 0; putaran < 120; putaran += 1) {
      for (let i = 0; i < hasil.length; i += 1) {
        for (let j = i + 1; j < hasil.length; j += 1) {
          let dx = hasil[j][0] - hasil[i][0];
          let dy = hasil[j][1] - hasil[i][1];
          let jarak = Math.hypot(dx, dy);
          if (jarak >= 11) continue;
          if (jarak < .01) { dx = Math.cos(i * 2.4); dy = Math.sin(i * 2.4); jarak = 1; }
          const dorong = Math.max(11 - jarak, 1) / 2 / jarak;
          hasil[i][0] -= dx * dorong; hasil[i][1] -= dy * dorong;
          hasil[j][0] += dx * dorong; hasil[j][1] += dy * dorong;
        }
      }
      hasil.forEach((t, i) => { t[0] += (tempat[i][0] - t[0]) * .04; t[1] += (tempat[i][1] - t[1]) * .04; });
    }
    return hasil;
  }

  /* Berapa persen harga satu pasar di atas atau di bawah harga nasional bulan itu. */
  const selisih = urutan => {
    const harga = data.prices[urutan][bulan];
    const nasional = data.national[bulan];
    return harga === null || nasional === null ? null : (harga / nasional - 1) * 100;
  };

  function gambarBulan() {
    // Titik terbesar digambar lebih dulu supaya titik kecil tidak tertutup.
    const urutan = titik.map((_, i) => i).sort((a, b) => Math.abs(selisih(b) ?? 0) - Math.abs(selisih(a) ?? 0));
    urutan.forEach(i => {
      const beda = selisih(i);
      titik[i].style.display = beda === null ? 'none' : '';
      if (beda === null) return;
      titik[i].setAttribute('class', Math.abs(beda) < .5 ? 'sama' : beda > 0 ? 'mahal' : 'murah');
      titik[i].setAttribute('r', (4 + Math.min(18, Math.abs(beda) * .4)).toFixed(1));
      peta.insertBefore(titik[i], cincin);
    });
    cincin.setAttribute('cx', titik[dipilih].getAttribute('cx'));
    cincin.setAttribute('cy', titik[dipilih].getAttribute('cy'));
    cincin.setAttribute('r', selisih(dipilih) === null ? 10 : Number(titik[dipilih].getAttribute('r')) + 5);
    const nama = namaBulan(bulanan[bulan]);
    keluaran.textContent = nama;
    penggeser.setAttribute('aria-valuetext', nama);
    kalimat.textContent = susunKalimat(nama);
    cari('.soal-rentang').hidden = bahan === 'all';
    const penanda = grafik.querySelector('.kini');
    if (penanda && grafik.skalaX) { penanda.setAttribute('x1', grafik.skalaX(bulan)); penanda.setAttribute('x2', grafik.skalaX(bulan)); }
  }

  function susunKalimat(nama) {
    const [namaPasar, kota] = pasar[dipilih];
    const harga = data.prices[dipilih][bulan];
    const nasional = data.national[bulan];
    if (nasional === null) return 'Kurang dari 100 pasar disurvei pada ' + nama + ', jadi harga nasionalnya tidak dihitung.';
    if (bahan === 'all') {
      if (harga === null) return 'Pada ' + nama + ', kurang dari tujuh bahan disurvei di ' + namaPasar + ', ' + kota + ', jadi rata-ratanya tidak dihitung.';
      const jauh = Math.abs(harga - 100);
      return 'Pada ' + nama + ', harga bahan pokok di ' + namaPasar + ', ' + kota + ', rata-rata '
        + (jauh ? jauh + '% di ' + (harga > 100 ? 'atas' : 'bawah') : 'sama dengan') + ' harga tengah nasional.';
    }
    if (harga === null) return namaPasar + ' di ' + kota + ' tidak disurvei untuk ' + NAMA[bahan].toLowerCase() + ' pada ' + nama + '.';
    const beda = harga - nasional;
    const banding = Math.abs(beda / nasional) < .005 ? 'Sama dengan harga tengah nasional.'
      : rupiah(Math.abs(beda)) + (beda > 0 ? ' lebih mahal' : ' lebih murah') + ' dari harga tengah nasional, ' + rupiah(nasional) + '.';
    return NAMA[bahan] + ' ' + rupiah(harga) + ' per kilo di ' + namaPasar + ', ' + kota + ', pada ' + nama + '. ' + banding;
  }

  /* Dua garis: harga nasional dan pasar pilihan, ditambah rentang tiga bulan ke depan. */
  function gambarGrafik() {
    const lebar = grafik.parentElement.clientWidth;
    if (!lebar || !data) return;
    const indeks = bahan === 'all';
    const sempit = lebar < 560;
    const tinggi = sempit ? 260 : 330;
    const tepi = { kiri: indeks ? 56 : 88, kanan: sempit ? 14 : 170, atas: 14, bawah: 34 };
    const depan = indeks ? [] : prakiraan[bahan].points;       // indeks semua bahan tidak diramal
    const jumlah = bulanan.length + depan.length;
    const sendiri = data.prices[dipilih];
    const semua = [...data.national, ...sendiri, ...depan.flatMap(p => [p[2], p[3]])].filter(n => n !== null);
    const [kecil, besar] = [Math.min(...semua), Math.max(...semua)];
    const langkah = [5, 10, 20, 25, 50, 500, 1000, 2000, 2500, 5000, 10000, 20000, 25000].find(n => (besar - kecil) / n <= 5) || 50000;
    const bawah = Math.floor(kecil / langkah) * langkah;
    const atas = Math.ceil(besar / langkah) * langkah;
    const x = i => tepi.kiri + i / (jumlah - 1) * (lebar - tepi.kiri - tepi.kanan);
    const y = n => tepi.atas + (atas - n) / (atas - bawah) * (tinggi - tepi.atas - tepi.bawah);
    const jalur = daftar => {
      let garis = '';
      let tersambung = false;
      daftar.forEach((n, i) => {
        if (n === null) { tersambung = false; return; }
        garis += (tersambung ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(n).toFixed(1);
        tersambung = true;
      });
      return garis;
    };
    grafik.skalaX = x;
    grafik.setAttribute('viewBox', '0 0 ' + lebar + ' ' + tinggi);
    grafik.replaceChildren();
    for (let n = bawah; n <= atas; n += langkah) {
      grafik.append(buat('line', { class: 'bantu', x1: tepi.kiri, x2: lebar - tepi.kanan, y1: y(n), y2: y(n) }), buat('text', { x: 0, y: y(n) + 5 }, indeks ? persenBulat(n - 100) : rupiah(n)));
    }
    bulanan.forEach((kunci, i) => {
      const [tahun, nomor] = kunci.split('-');
      if (nomor === '01' && (!sempit || tahun % 2 === 0)) grafik.append(buat('text', { x: x(i), y: tinggi - 8 }, tahun));
    });
    grafik.append(buat('line', { class: 'kini', x1: x(bulan), x2: x(bulan), y1: tepi.atas, y2: tinggi - tepi.bawah }));

    const ujung = bulanan.length - 1;
    const tempat = (p, i, k) => x(ujung + 1 + i).toFixed(1) + ' ' + y(p[k]).toFixed(1);
    const awal = x(ujung).toFixed(1) + ' ' + y(data.national[ujung]).toFixed(1);
    const keliling = [awal, ...depan.map((p, i) => tempat(p, i, 3)), ...depan.map((p, i) => tempat(p, i, 2)).reverse()];
    if (!indeks) grafik.append(buat('path', { class: 'rentang', d: 'M' + keliling.join('L') + 'Z' }));
    grafik.append(buat('path', { class: 'nasional', d: jalur(data.national) }), buat('path', { class: 'pilihan', d: jalur(sendiri) }));

    if (!sempit) {
      let satu = y(sendiri.findLast(n => n !== null) ?? data.national[ujung]);
      const dua = y(data.national[ujung]);
      if (Math.abs(satu - dua) < 20) satu = dua + (satu <= dua ? -20 : 20);
      const kanan = x(jumlah - 1) + 10;
      grafik.append(buat('text', { class: 'teks-hitam', x: kanan, y: satu + 5 }, pasar[dipilih][0]), buat('text', { class: 'teks-biru', x: kanan, y: dua + 5 }, 'Harga tengah nasional'));
    }
    grafik.setAttribute('aria-label', (indeks ? 'Rata-rata semua bahan dibanding harga tengah nasional, ' : 'Harga ' + NAMA[bahan].toLowerCase() + ' per kilo, ') + namaBulan(bulanan[0]) + ' sampai ' + namaBulan(bulanan[ujung]) + ': ' + pasar[dipilih][0] + ' dan harga tengah nasional');
  }

  const pilih = urutan => {
    dipilih = urutan;
    pilihan.value = urutan;
    gambarBulan();
    gambarGrafik();
  };
  const terdekat = acara => {
    const kotak = peta.getBoundingClientRect();
    const satuan = 1200 / kotak.width;
    const px = (acara.clientX - kotak.left) * satuan;
    const py = (acara.clientY - kotak.top) * satuan;
    let ketemu = -1;
    let jarak = 26 * Math.max(1, satuan * .7);
    titik.forEach((lingkaran, i) => {
      if (lingkaran.style.display === 'none') return;
      const d = Math.hypot(lingkaran.getAttribute('cx') - px, lingkaran.getAttribute('cy') - py) - lingkaran.getAttribute('r') * .6;
      if (d < jarak) { jarak = d; ketemu = i; }
    });
    return ketemu;
  };
  peta.addEventListener('pointermove', acara => {
    const i = terdekat(acara);
    tip.hidden = i < 0;
    if (i < 0) return;
    tip.querySelector('b').textContent = bahan === 'all' ? persenBulat(selisih(i)) + ' dari nasional' : rupiah(data.prices[i][bulan]) + ' (' + persenBulat(selisih(i)) + ')';
    tip.querySelector('span').textContent = pasar[i][0] + ', ' + pasar[i][1];
    const lebar = peta.getBoundingClientRect().width;
    const rasio = lebar / 1200;
    const separuh = tip.offsetWidth / 2;
    tip.style.left = Math.min(Math.max(titik[i].getAttribute('cx') * rasio, separuh), lebar - separuh) + 'px';
    tip.style.top = titik[i].getAttribute('cy') * rasio + 'px';
    tip.classList.toggle('bawah', titik[i].getAttribute('cy') * rasio < 90);
  });
  peta.addEventListener('pointerleave', () => { tip.hidden = true; });
  peta.addEventListener('click', acara => { const i = terdekat(acara); if (i >= 0) pilih(i); });
  pilihan.addEventListener('change', () => { pilih(Number(pilihan.value)); tampakkan(); });
  penggeser.addEventListener('input', () => { berhenti(); bulan = Number(penggeser.value); gambarBulan(); });

  function berhenti() {
    clearInterval(pemutar);
    pemutar = 0;
    tombol.textContent = 'Putar';
    kalimat.setAttribute('aria-live', 'polite');
  }
  tombol.addEventListener('click', () => {
    if (pemutar) { berhenti(); return; }
    if (bulan === bulanan.length - 1) bulan = 0;
    tombol.textContent = 'Jeda';
    kalimat.setAttribute('aria-live', 'off');
    pemutar = setInterval(() => {
      if (bulan === bulanan.length - 1) { berhenti(); return; }
      bulan += 1;
      penggeser.value = bulan;
      gambarBulan();
    }, 160);
  });

  cari('.bahan').addEventListener('change', async acara => {
    const nama = acara.target.value;
    try { simpanan[nama] ??= await muat(nama); } catch { kalimat.textContent = 'Harga ' + NAMA[nama].toLowerCase() + ' gagal dimuat. Cek koneksi, lalu pilih lagi.'; return; }
    bahan = nama;
    data = simpanan[nama];
    gambarBulan();
    gambarGrafik();
  });

  mulai().catch(() => {
    kalimat.textContent = location.protocol === 'file:'
      ? 'Browser melarang halaman yang dibuka langsung dari folder membaca file datanya. Jalankan "python -m http.server -d web" dari folder proyek, lalu buka http://localhost:8000.'
      : 'File harganya gagal dimuat. Muat ulang halaman ini.';
  });
})();
