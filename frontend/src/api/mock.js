// Data contoh agar dashboard dapat dijalankan tanpa backend.
// Bentuk respons mengikuti API Django (docs/operasional/dashboard-lokal.md) dan
// configs/mqtt/dashboard-giliran.example.json. Bukan data lalu lintas aktual.
import { GalatApi } from './django'

const KUNCI_SESI = 'mock-sesi-pemantauan'
export const AKUN_DEMO = { username: 'petugas_uji', password: 'demo1234' }
// Akun tanpa izin pemantauan, untuk mencoba UJI-39.
export const AKUN_TANPA_IZIN = { username: 'tamu_uji', password: 'demo1234' }

// Skenario uji (UJI-35, UJI-36, UJI-38): 'normal' atau 'gangguan'.
// gangguan = snapshot B terlambat + rencana B tertunda, CCTV C pengukuran gagal + snapshot
// tidak tersedia + rekaman C tidak tersedia. Bisa juga lewat URL ?skenario=gangguan.
const KUNCI_SKENARIO = 'mock-skenario'
if (typeof window !== 'undefined') {
  const q = new URLSearchParams(window.location.search).get('skenario')
  if (q === 'gangguan' || q === 'normal') sessionStorage.setItem(KUNCI_SKENARIO, q)
}
export const skenario = () => sessionStorage.getItem(KUNCI_SKENARIO) || 'normal'
export function setSkenario(s) {
  sessionStorage.setItem(KUNCI_SKENARIO, s)
  cache = null
}
const gangguan = () => skenario() === 'gangguan'

// Ambang k1/k2 (kendaraan/km/lajur) dan durasi per kategori, mengikuti configs/control.json (draft).
const KAMERA = [
  { camera_id: 'cctv-A', phase: 'A', nama: 'Kamera A', length_m: 18, lanes: 1, dasar: 25,
    k1: 1180.6, k2: 1541.7, hijau: { rendah: 15, sedang: 27, tinggi: 27 } },
  { camera_id: 'cctv-B', phase: 'B', nama: 'Kamera B', length_m: 36, lanes: 2, dasar: 41,
    k1: 380, k2: 520, hijau: { rendah: 15, sedang: 25, tinggi: 35 } },
  { camera_id: 'cctv-C', phase: 'C', nama: 'Kamera C', length_m: 30, lanes: 2, dasar: 12,
    k1: 300, k2: 450, hijau: { rendah: 15, sedang: 24, tinggi: 32 } },
]

let giliran = 4
const tunda = (ms = 250) => new Promise((r) => setTimeout(r, ms + Math.random() * 200))
const acak = (n) => Array.from({ length: n }, () => Math.floor(Math.random() * 16).toString(16)).join('')
const iso = (ms) => new Date(ms).toISOString()

function buatPengukuran(k, sekarang) {
  const vehicle_count = Math.max(0, k.dasar + Math.round((Math.random() - 0.5) * 8))
  const density_k = vehicle_count / (k.length_m / 1000) / k.lanes
  const category = density_k < k.k1 ? 'rendah' : density_k < k.k2 ? 'sedang' : 'tinggi'
  const green_s = k.hijau[category]
  const measured_at = iso(sekarang - 4000 - Math.random() * 6000)
  const motor = Math.round(vehicle_count * 0.55)
  const mobil = Math.round(vehicle_count * 0.35)
  const truk = Math.max(0, Math.round(vehicle_count * 0.05))
  return {
    measurement_id: acak(32),
    session_id: 'uji-w11-001',
    turn_id: giliran,
    controller_id: 'esp32-01',
    camera_id: k.camera_id,
    frame_id: `frame-w11-${k.phase}-${String(giliran).padStart(4, '0')}`,
    phase: k.phase,
    measured_at,
    measurement_valid: true,
    measurement_status: vehicle_count === 0 ? 'zero_vehicle_valid' : 'valid_with_vehicles',
    failure_reason: null,
    vehicle_count,
    class_counts: { motorcycle: motor, car: mobil, truck: truk, bus: Math.max(0, vehicle_count - motor - mobil - truk) },
    density_k,
    length_m: k.length_m,
    lanes: k.lanes,
    model_version: 'yolo-contoh',
    plan_available: true,
    plan_status: 'plan_ready',
    plan: {
      plan_id: `plan-uji-w11-001-${giliran}`,
      planned_at: measured_at,
      category,
      green_proposed_s: green_s,
      green_s,
      parameter_version: `s04-w09-t02-draft-v2-${k.phase}`,
    },
    frame: { tersedia: true, url: `/mock/frame/${k.camera_id}.jpg` },
  }
}

function terapkanGangguan(k, d) {
  if (!gangguan()) return d
  if (k.camera_id === 'cctv-B') {
    return { ...d, plan_available: false, plan_status: 'plan_not_available', plan: null }
  }
  if (k.camera_id === 'cctv-C') {
    return {
      ...d, measurement_valid: false, measurement_status: 'measurement_failed',
      failure_reason: 'frame_tidak_terbaca', vehicle_count: null, density_k: null, class_counts: null,
      plan_available: false, plan_status: 'plan_not_available', plan: null,
      frame: { tersedia: false, url: null },
    }
  }
  return d
}

let cache = null
function dataTerkini() {
  const sekarang = Date.now()
  if (!cache || sekarang - cache.t > 10000) {
    giliran += 1
    cache = { t: sekarang, data: KAMERA.map((k) => ({ k, d: terapkanGangguan(k, buatPengukuran(k, sekarang)) })) }
  }
  return cache.data
}

function snapshot(camera_id) {
  if (gangguan() && camera_id === 'cctv-C') {
    return { tersedia: false, status_sumber: 'tidak_tersedia', waktu: null, umur_detik: null, url: null }
  }
  if (gangguan() && camera_id === 'cctv-B') {
    const umur = 300 + Math.random() * 60
    return { tersedia: true, status_sumber: 'terlambat', waktu: iso(Date.now() - umur * 1000),
             umur_detik: Math.round(umur), url: `/mock/snapshot/${camera_id}.jpg` }
  }
  const umur = 3 + Math.random() * 20
  return {
    tersedia: true,
    status_sumber: 'aktif',
    waktu: iso(Date.now() - umur * 1000),
    umur_detik: Math.round(umur * 10) / 10,
    url: `/mock/snapshot/${camera_id}.jpg`,
  }
}

const masuk = () => sessionStorage.getItem(KUNCI_SESI)
function wajibMasuk() {
  if (!masuk()) throw new GalatApi(401, 'login_diperlukan')
}

export const apiMock = {
  mode: 'mock',
  urlMedia: (url) => url,
  async kameraPublik() {
    await tunda()
    return {
      ok: true,
      versi_konfigurasi: 'contoh-mock',
      kamera: dataTerkini().map(({ k, d }) => ({
        camera_id: k.camera_id,
        phase: k.phase,
        nama: k.nama,
        snapshot: snapshot(k.camera_id),
        ringkasan: {
          kondisi: d.measurement_valid ? 'data_tersedia' : 'pengukuran_gagal',
          waktu_pengukuran: d.measured_at,
          kategori: d.plan?.category ?? null,
          rekomendasi_hijau_s: d.plan?.green_s ?? null,
          status_rencana: d.plan ? 'tersedia' : 'belum_tersedia',
        },
      })),
    }
  },
  async saya() {
    const u = masuk()
    return { ok: true, login: !!u, petugas: !!u, username: u }
  },
  async masuk(username, password) {
    await tunda(400)
    if (username === AKUN_TANPA_IZIN.username && password === AKUN_TANPA_IZIN.password) {
      return { ok: true, login: true, petugas: false, username }
    }
    if (username !== AKUN_DEMO.username || password !== AKUN_DEMO.password) {
      throw new GalatApi(401, 'login_gagal')
    }
    sessionStorage.setItem(KUNCI_SESI, username)
    return { ok: true, login: true, petugas: true, username }
  },
  async keluar() {
    sessionStorage.removeItem(KUNCI_SESI)
    return { ok: true, login: false, petugas: false, username: null }
  },
  async kameraPemantauan() {
    wajibMasuk()
    await tunda()
    return {
      ok: true,
      galat_indeks: null,
      kamera: dataTerkini().map(({ k, d }) => ({
        camera_id: k.camera_id,
        phase: k.phase,
        nama: k.nama,
        snapshot_publik: true,
        snapshot: snapshot(k.camera_id),
        sumber_detail: 'nodered',
        pengukuran: d,
      })),
    }
  },
  async pengukuran(measurementId) {
    wajibMasuk()
    await tunda()
    const hit = dataTerkini().find(({ d }) => d.measurement_id === measurementId)
    if (!hit) throw new GalatApi(404, 'tidak_ditemukan')
    return { ok: true, sumber_detail: 'nodered', pengukuran: hit.d }
  },
  async rekaman() {
    wajibMasuk()
    await tunda()
    const hari = new Date()
    hari.setHours(7, 30, 0, 0)
    return {
      ok: true,
      rekaman: KAMERA.filter((k) => !(gangguan() && k.camera_id === 'cctv-C')).map((k, i) => ({
        nama: `${k.camera_id}-contoh.mp4`,
        ukuran_byte: [870000, 905000, 880000][i],
        diubah: iso(hari.getTime() + i * 3600000),
        camera_id: k.camera_id,
        url: `/mock/rekaman/${k.camera_id}-contoh.mp4`,
      })),
    }
  },
}
