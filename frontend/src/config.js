// Pengaturan dibaca dari berkas .env (lihat .env.example).
const env = import.meta.env

export const DATA_MODE = (env.VITE_DATA_MODE || 'mock').toLowerCase() === 'api' ? 'api' : 'mock'
// Kosong = asal yang sama (proxy /api Vite atau disajikan oleh Django).
export const API_BASE = (env.VITE_API_BASE || '').replace(/\/+$/, '')
export const REFRESH_SECONDS = Math.max(5, Number(env.VITE_REFRESH_SECONDS) || 15)
