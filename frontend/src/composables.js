import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { CCTV_LIVE_URLS, REFRESH_SECONDS } from './config'
import { api } from './api'
import { lokasi, kategori, statusUkur, sumberSnapshot } from './utils/format'

// Memuat data secara berkala dan menyediakan hitung mundur penyegaran.
export function usePenyegaran(muat) {
  const sisa = ref(REFRESH_SECONDS)
  const sekarang = ref(Date.now())
  const kunci = ref(Date.now())
  let timer
  async function segarkan() {
    sisa.value = REFRESH_SECONDS
    kunci.value = Date.now()
    await muat()
  }
  onMounted(() => {
    segarkan()
    timer = setInterval(() => {
      sekarang.value = Date.now()
      if (document.hidden) return
      sisa.value -= 1
      if (sisa.value <= 0) segarkan()
    }, 1000)
  })
  onBeforeUnmount(() => clearInterval(timer))
  return { sisa, sekarang, kunci, segarkan, total: REFRESH_SECONDS }
}

// Data turunan satu kamera di Ruang Pemantauan (dipakai kartu dan dialog detail).
// props: { kamera, rekaman, cacheKey }
export function useKameraPemantauan(props) {
  const lok = computed(() => lokasi(props.kamera.camera_id))
  const p = computed(() => props.kamera.pengukuran)
  const plan = computed(() => (p.value?.plan_available ? p.value.plan : null))
  const kat = computed(() => kategori(plan.value?.category))
  const su = computed(() => statusUkur(p.value?.measurement_status))
  const snap = computed(() => props.kamera.snapshot || {})
  const ss = computed(() => sumberSnapshot(snap.value.status_sumber))
  const gagal = computed(() => p.value?.measurement_valid === false)
  const frameAda = computed(() => !!p.value?.frame?.tersedia && !!p.value?.frame?.url)

  const srcLive = computed(() => CCTV_LIVE_URLS[props.kamera.camera_id] || null)
  const tampil = ref(srcLive.value ? 'live' : 'video')
  const pilihRekaman = ref(null)
  watch(() => props.rekaman, (r) => {
    if (!r.find((x) => x.url === pilihRekaman.value)) pilihRekaman.value = r[0]?.url || null
  }, { immediate: true })
  const rekamanAktif = computed(() => props.rekaman.find((r) => r.url === pilihRekaman.value))
  const srcVideo = computed(() => (rekamanAktif.value ? api.urlMedia(rekamanAktif.value.url) : null))
  const srcSnapshot = computed(() => {
    if (!snap.value.tersedia || !snap.value.url) return null
    const u = api.urlMedia(snap.value.url)
    return u + (u.includes('?') ? '&' : '?') + 't=' + props.cacheKey
  })
  const srcFrame = computed(() => (frameAda.value ? api.urlMedia(p.value.frame.url) : null))

  // Komposisi kelas kendaraan, urutan tetap agar mudah dibandingkan antar kamera
  const komposisi = computed(() => {
    const c = p.value?.class_counts
    if (!c) return []
    const total = Object.values(c).reduce((a, n) => a + (n || 0), 0)
    return ['motorcycle', 'car', 'truck', 'bus']
      .filter((k) => c[k] != null)
      .map((k) => ({ kelas: k, n: c[k], persen: total ? (c[k] / total) * 100 : 0 }))
  })

  return {
    lok, p, plan, kat, su, snap, ss, gagal, frameAda,
    tampil, pilihRekaman, rekamanAktif, srcLive, srcVideo, srcSnapshot, srcFrame, komposisi,
  }
}
