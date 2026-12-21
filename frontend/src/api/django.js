// Klien API Django (backend/dashboard, S05-W11-T07).
// Kontrak endpoint: docs/operasional/dashboard-lokal.md
import { API_BASE } from '../config'

export class GalatApi extends Error {
  constructor(status, kode) {
    super(kode || `HTTP ${status}`)
    this.status = status
    this.kode = kode
  }
}

let csrfToken = null

function bacaCookie(nama) {
  const m = document.cookie.match(new RegExp('(?:^|; )' + nama + '=([^;]*)'))
  return m ? decodeURIComponent(m[1]) : null
}

async function minta(path, { method = 'GET', body } = {}) {
  const headers = { Accept: 'application/json' }
  if (method !== 'GET') {
    if (!csrfToken) await ambilCsrf()
    headers['X-CSRFToken'] = bacaCookie('csrftoken') || csrfToken
    headers['Content-Type'] = 'application/json'
  }
  let resp
  try {
    resp = await fetch(API_BASE + path, {
      method,
      headers,
      credentials: 'include',
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new GalatApi(0, 'server_tidak_terjangkau')
  }
  let data = null
  try {
    data = await resp.json()
  } catch {
    /* respons bukan JSON */
  }
  if (!resp.ok) throw new GalatApi(resp.status, data?.error)
  return data
}

async function ambilCsrf() {
  const data = await minta('/api/auth/csrf/')
  csrfToken = data?.csrf_token || null
  return csrfToken
}

export function urlMedia(url) {
  if (!url) return null
  return /^https?:/.test(url) ? url : API_BASE + url
}

export const apiDjango = {
  mode: 'api',
  urlMedia,
  kameraPublik: () => minta('/api/publik/kamera/'),
  statusLampu: (petugas) => minta(petugas ? '/api/instansi/status-lampu/' : '/api/publik/status-lampu/'),
  saya: () => minta('/api/auth/saya/'),
  async masuk(username, password) {
    await ambilCsrf()
    const data = await minta('/api/auth/login/', { method: 'POST', body: { username, password } })
    csrfToken = null // Django merotasi token setelah login
    return data
  },
  async keluar() {
    const data = await minta('/api/auth/logout/', { method: 'POST' })
    csrfToken = null
    return data
  },
  kameraPemantauan: () => minta('/api/instansi/kamera/'),
  pengukuran: (measurementId, cameraId) =>
    minta(
      `/api/instansi/pengukuran/${encodeURIComponent(measurementId)}/` +
        (cameraId ? `?camera_id=${encodeURIComponent(cameraId)}` : ''),
    ),
  rekaman: () => minta('/api/instansi/rekaman/'),
}
