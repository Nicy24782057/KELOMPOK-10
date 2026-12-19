// Pengaturan dibaca dari berkas .env (lihat .env.example).
const env = import.meta.env

export const DATA_MODE = (env.VITE_DATA_MODE || 'mock').toLowerCase() === 'api' ? 'api' : 'mock'
export const ARSIP_UJI = DATA_MODE === 'api' && env.VITE_API_ARCHIVE === '1'
export const VIDEO_REPLAY = DATA_MODE === 'api' && env.VITE_VIDEO_REPLAY === '1'
export const CCTV_LIVE_URLS = DATA_MODE === 'api' && !VIDEO_REPLAY ? {
  'cctv-A': env.VITE_CCTV_A_HLS_URL?.trim(),
  'cctv-B': env.VITE_CCTV_B_HLS_URL?.trim(),
  'cctv-C': env.VITE_CCTV_C_HLS_URL?.trim(),
} : {}
// Kosong = asal yang sama (proxy /api Vite atau disajikan oleh Django).
export const API_BASE = (env.VITE_API_BASE || '').replace(/\/+$/, '')
export const REFRESH_SECONDS = Math.max(5, Number(env.VITE_REFRESH_SECONDS) || 15)
