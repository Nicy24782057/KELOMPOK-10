// Label tampilan berbahasa Indonesia dan metadata lokasi kamera (proposal Tabel 5.8).

export const LOKASI = {
  'cctv-A': { kode: 'A', lokasi: 'Simpang APPI 2', detail: 'Jl. Menteri Supeno', arah: 'Barat daya', roi_m: 18, lajur: 1 },
  'cctv-B': { kode: 'B', lokasi: 'Prapatan Pingit', detail: 'Yogyakarta', arah: 'Utara', roi_m: 36, lajur: 2 },
  'cctv-C': { kode: 'C', lokasi: 'Simpang Sugeng Jeroni', detail: 'Bugisan 1', arah: 'Timur', roi_m: 30, lajur: 2 },
}
export const lokasi = (id) => LOKASI[id] || { kode: id?.slice(-1) || '?', lokasi: id, detail: '', arah: '-' }

export const KATEGORI = {
  singkat: { label: 'Antrean singkat', sub: '0-5 kendaraan', warna: 'info', ikon: 'mdi-car' },
  rendah: { label: 'Lancar', sub: 'Kepadatan rendah', warna: 'success', ikon: 'mdi-car' },
  sedang: { label: 'Sedang', sub: 'Kepadatan sedang', warna: 'warning', ikon: 'mdi-car-multiple' },
  tinggi: { label: 'Padat', sub: 'Kepadatan tinggi', warna: 'error', ikon: 'mdi-car-brake-alert' },
}
export const kategori = (k) =>
  KATEGORI[k] || { label: 'Belum tersedia', sub: 'Kategori belum tersedia', warna: 'netral', ikon: 'mdi-help-circle-outline' }

export const KONDISI = {
  data_tersedia: { label: 'Data tersedia', warna: 'success' },
  pengukuran_gagal: { label: 'Data tidak tersedia', warna: 'error' },
  data_belum_tersedia: { label: 'Menunggu data', warna: 'netral' },
}

export const SUMBER_SNAPSHOT = {
  aktif: { label: 'Aktif', warna: 'success', ikon: 'mdi-circle' },
  terlambat: { label: 'Terlambat', warna: 'warning', ikon: 'mdi-clock-alert-outline' },
  tidak_tersedia: { label: 'Tidak tersedia', warna: 'netral', ikon: 'mdi-image-off-outline' },
}
export const sumberSnapshot = (s) => SUMBER_SNAPSHOT[s] || SUMBER_SNAPSHOT.tidak_tersedia

export const STATUS_UKUR = {
  valid_with_vehicles: { label: 'Valid', warna: 'success', ikon: 'mdi-check-decagram' },
  zero_vehicle_valid: { label: 'Valid · ROI kosong', warna: 'info', ikon: 'mdi-check-circle-outline' },
  measurement_failed: { label: 'Data tidak tersedia', warna: 'error', ikon: 'mdi-alert-circle-outline' },
  measurement_not_recorded_yet: { label: 'Belum tercatat', warna: 'netral', ikon: 'mdi-timer-sand' },
}
export const statusUkur = (s) => STATUS_UKUR[s] || { label: s || 'Tidak diketahui', warna: 'netral', ikon: 'mdi-help-circle-outline' }

export const STATUS_RENCANA = {
  preview_ready: { label: 'Usulan uji lokal', warna: 'info' },
  plan_ready: { label: 'Rencana siap', warna: 'success' },
  plan_not_available: { label: 'Durasi belum tersedia', warna: 'netral' },
}
export const statusRencana = (s) => STATUS_RENCANA[s] || { label: s || '-', warna: 'netral' }

export const SUMBER_DETAIL = {
  replay_lokal: 'YOLO replay lokal (uji, tanpa ESP32)',
  replay_menunggu_pengukuran: 'Menunggu YOLO replay lokal',
  replay_pengukuran_tidak_lengkap: 'Sebagian hasil replay belum segar',
  nodered: 'Node-RED (lengkap)',
  influxdb_cadangan: 'InfluxDB (cadangan)',
  tidak_terjangkau: 'Sumber tidak terjangkau',
  belum_ada_pengukuran: 'Belum ada pengukuran',
  influxdb_belum_dikonfigurasi: 'InfluxDB belum dikonfigurasi di server',
}

const fmtJam = new Intl.DateTimeFormat('id-ID', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
const fmtTgl = new Intl.DateTimeFormat('id-ID', { day: 'numeric', month: 'short', year: 'numeric' })
export function waktu(isoStr) {
  if (!isoStr) return '-'
  const d = new Date(isoStr)
  if (isNaN(d)) return '-'
  return `${fmtTgl.format(d)}, ${fmtJam.format(d).replace(/\./g, ':')}`
}
export function jam(isoStr) {
  if (!isoStr) return '-'
  const d = new Date(isoStr)
  return isNaN(d) ? '-' : fmtJam.format(d).replace(/\./g, ':')
}
export function relatif(isoStr, sekarang = Date.now()) {
  if (!isoStr) return '-'
  const dt = Math.round((sekarang - new Date(isoStr).getTime()) / 1000)
  if (isNaN(dt)) return '-'
  if (dt < 5) return 'baru saja'
  if (dt < 60) return `${dt} detik lalu`
  if (dt < 3600) return `${Math.floor(dt / 60)} menit lalu`
  if (dt < 86400) return `${Math.floor(dt / 3600)} jam lalu`
  return `${Math.floor(dt / 86400)} hari lalu`
}
export const angka = (n, d = 0) =>
  n === null || n === undefined || isNaN(n) ? '-' : Number(n).toLocaleString('id-ID', { maximumFractionDigits: d })
export function ukuran(b) {
  if (!b && b !== 0) return '-'
  if (b < 1024) return `${b} B`
  if (b < 1048576) return `${(b / 1024).toFixed(0)} KB`
  return `${(b / 1048576).toFixed(1)} MB`
}
export function durasi(s) {
  if (!isFinite(s)) return '0:00'
  const m = Math.floor(s / 60)
  return `${m}:${String(Math.floor(s % 60)).padStart(2, '0')}`
}

export const KELAS = { motorcycle: 'Motor', car: 'Mobil', bus: 'Bus', truck: 'Truk' }
export const KELAS_IKON = { motorcycle: 'mdi-motorbike', car: 'mdi-car-side', bus: 'mdi-bus-side', truck: 'mdi-truck-outline' }
// Nilainya diatur per tema di style.css (--kelas-*), agar tetap kontras di mode terang.
export const KELAS_WARNA = { motorcycle: 'var(--kelas-motor)', car: 'var(--kelas-mobil)', truck: 'var(--kelas-truk)', bus: 'var(--kelas-bus)' }

export function pesanGalat(e) {
  const k = e?.kode
  if (e?.status === 0 || k === 'server_tidak_terjangkau') return 'Server tidak dapat dihubungi. Periksa koneksi atau alamat API.'
  if (k === 'login_gagal') return 'Nama pengguna atau kata sandi tidak sesuai.'
  if (k === 'bukan_petugas' || e?.status === 403) return 'Akun ini belum memiliki akses ke Ruang Pemantauan.'
  if (e?.status === 401) return 'Sesi berakhir. Silakan masuk kembali.'
  if (e?.status === 503) return 'Sumber data sedang tidak terjangkau.'
  return 'Terjadi kendala saat memuat data.'
}
