/* Dipakai bersama oleh peta.js dan temuan.js. */
const NAMA = {
  rice: 'Beras', eggs: 'Telur ayam', meat_chicken: 'Daging ayam', meat_beef: 'Daging sapi',
  onions: 'Bawang merah', garlic: 'Bawang putih', oil: 'Minyak goreng', sugar: 'Gula pasir',
};
const BULAN = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'];

const cari = selektor => document.querySelector(selektor);

const muat = async nama => {
  const jawaban = await fetch(nama + '.json');
  if (!jawaban.ok) throw new Error(nama + ' gagal dimuat');
  return jawaban.json();
};

/** Satu elemen SVG beserta atribut dan teksnya. */
const buat = (nama, atribut = {}, teks) => {
  const elemen = document.createElementNS('http://www.w3.org/2000/svg', nama);
  for (const kunci in atribut) elemen.setAttribute(kunci, atribut[kunci]);
  if (teks !== undefined) elemen.textContent = teks;
  return elemen;
};

/** 2026-11 menjadi November 2026. */
const namaBulan = kunci => {
  const [tahun, bulan] = kunci.split('-');
  return BULAN[bulan - 1] + ' ' + tahun;
};

const rupiah = nilai => 'Rp' + Math.round(nilai).toLocaleString('id-ID');
const tanda = nilai => (nilai > 0 ? '+' : nilai < 0 ? '\u2212' : '');

/** 6.6 menjadi +6,6%. */
const persen = nilai => tanda(nilai) + Math.abs(nilai).toLocaleString('id-ID', { minimumFractionDigits: nilai ? 1 : 0 }) + '%';

/** 6.6 menjadi +7%. Setengah dibulatkan menjauhi nol, dan -0.4 menjadi 0%. */
const persenBulat = nilai => {
  const utuh = Math.floor(Math.abs(nilai) + 0.5);
  return tanda(utuh && nilai) + utuh + '%';
};
