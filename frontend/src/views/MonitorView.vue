<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import AppBar from '../components/AppBar.vue'
import MonitorCameraCard from '../components/MonitorCameraCard.vue'
import StatusLampu from '../components/StatusLampu.vue'
import { ARSIP_UJI, DATA_MODE } from '../config'
import { api } from '../api'
import { usePenyegaran } from '../composables'
import { KATEGORI, jam, pesanGalat, SUMBER_DETAIL } from '../utils/format'

const router = useRouter()
const pengguna = ref(null)
const kamera = ref([])
const rekaman = ref([])
const memuat = ref(true)
const galat = ref(null)
const galatIndeks = ref(null)
const terakhir = ref(null)

async function tanganiGalat(e) {
  if (e?.status === 401 || e?.status === 403) {
    router.replace({ name: 'masuk', query: { lanjut: '/pemantauan' } })
    return
  }
  galat.value = pesanGalat(e)
}

async function muat() {
  try {
    const data = await api.kameraPemantauan()
    kamera.value = data.kamera || []
    galatIndeks.value = data.galat_indeks
    galat.value = null
    terakhir.value = new Date().toISOString()
  } catch (e) {
    await tanganiGalat(e)
  } finally {
    memuat.value = false
  }
}
async function muatRekaman() {
  try {
    const data = await api.rekaman()
    rekaman.value = (data.rekaman || []).sort((a, b) => (b.diubah || '').localeCompare(a.diubah || ''))
  } catch (e) {
    await tanganiGalat(e)
  }
}
// Muat data kamera dan daftar rekaman dalam satu siklus penyegaran.
async function muatSemua() {
  await Promise.all([
    muat(),
    muatRekaman(),
  ])
}

const { sisa, sekarang, kunci, segarkan, total } = usePenyegaran(muatSemua)
const rekamanKamera = (id) => rekaman.value.filter((r) => r.camera_id === id)

const preview = computed(() => kamera.value.some((k) => k.pengukuran?.preview_only))
const tampilStatus = computed(() => !preview.value && !ARSIP_UJI && DATA_MODE === 'api')
const statusKartu = ref(null)

function lampuJalur(fase) {
  if (!tampilStatus.value) return ''
  const lampu = statusKartu.value?.lampuTerpantau
  if (!lampu) return statusKartu.value?.lampu?.lamp_state === 'all_red' ? 'transition' : 'unknown'
  if (lampu.lamp_state === 'all_red') return 'red'

  const warna = { green: 'green', yellow: 'yellow', pre_green: 'yellow' }[lampu.lamp_state]
  if (!warna || !lampu.phase) return 'unknown'
  return fase === lampu.phase ? warna : 'red'
}

const ringkas = computed(() => {
  const hitung = { singkat: 0, rendah: 0, sedang: 0, tinggi: 0 }
  let hijau = 0
  kamera.value.forEach((k) => {
    const pl = k.pengukuran?.plan_available ? k.pengukuran.plan : null
    if (pl && hitung[pl.category] !== undefined) hitung[pl.category]++
    if (pl?.green_s) hijau += pl.green_s
  })
  return { hitung, hijau, aktif: kamera.value.filter((k) => k.snapshot?.status_sumber === 'aktif').length }
})

async function keluar() {
  await api.keluar().catch(() => {})
  router.replace('/')
}

onMounted(async () => {
  try {
    pengguna.value = await api.saya()
  } catch {
    /* ditangani penjaga rute */
  }
})
</script>

<template>
  <div>
    <AppBar subjudul="Ruang Pemantauan">
      <v-btn to="/" variant="text" prepend-icon="mdi-earth" class="d-none d-sm-flex">Halaman publik</v-btn>
      <v-menu>
        <template #activator="{ props: p }">
          <v-btn v-bind="p" variant="tonal" class="ml-1">
            <v-avatar color="primary" size="24" class="mr-2 text-label-small font-weight-bold">{{ (pengguna?.username || '?')[0].toUpperCase() }}</v-avatar>
            <span class="d-none d-sm-inline">{{ pengguna?.username }}</span>
            <v-icon end icon="mdi-chevron-down" />
          </v-btn>
        </template>
        <v-list density="compact" min-width="180">
          <v-list-item to="/" prepend-icon="mdi-earth" title="Halaman publik" />
          <v-list-item prepend-icon="mdi-logout" title="Keluar" @click="keluar" />
        </v-list>
      </v-menu>
    </AppBar>

    <main class="wadah pt-8 pb-12">
      <!-- Ringkasan atas -->
      <div class="d-flex flex-wrap align-center ga-3 mb-6">
        <div class="d-flex flex-wrap ga-2 flex-grow-1">
          <v-chip color="success" variant="tonal"><span class="titik-hidup mr-2" style="background:#22c55e" />Kamera aktif {{ ringkas.aktif }}/{{ kamera.length }}</v-chip>
          <v-chip v-for="(info, k) in KATEGORI" :key="k" :color="info.warna" variant="tonal">{{ info.label }} {{ ringkas.hitung[k] }}</v-chip>
          <v-chip variant="tonal"><v-icon start icon="mdi-traffic-light" />{{ preview ? 'Total usulan hijau' : 'Total rencana hijau' }} {{ ringkas.hijau || '–' }} dtk</v-chip>
        </div>
        <div class="d-flex align-center ga-3">
          <span class="teks-kecil teks-redup">Diperbarui {{ jam(terakhir) }} · {{ sisa }} dtk lagi</span>
          <v-progress-circular :model-value="(sisa / total) * 100" size="36" width="3" color="primary">
            <v-btn icon size="x-small" variant="text" :loading="memuat" aria-label="Segarkan" @click="segarkan"><v-icon icon="mdi-refresh" /></v-btn>
          </v-progress-circular>
        </div>
      </div>

      <v-alert v-if="galat" type="warning" variant="tonal" rounded="lg" class="mb-6" :text="galat" />
      <v-alert v-else-if="galatIndeks" type="info" variant="tonal" rounded="lg" class="mb-6"
               :text="`Data pengukuran belum lengkap: ${SUMBER_DETAIL[galatIndeks] || galatIndeks}.`" />

      <StatusLampu v-if="tampilStatus" petugas class="mb-6" @status-kartu="statusKartu = $event" />
      <v-alert v-if="preview" type="info" variant="tonal" rounded="lg" density="compact" class="mb-6" text="Uji lokal: kategori dan usulan durasi dari YOLO. Belum diterapkan pada ESP32." />

      <v-row>
        <template v-if="memuat && !kamera.length">
          <v-col v-for="i in 3" :key="i" cols="12" md="6" lg="4"><v-skeleton-loader class="kartu" type="image, list-item-two-line, list-item" /></v-col>
        </template>
        <v-col v-for="k in kamera" :key="k.camera_id" cols="12" md="6" lg="4">
          <MonitorCameraCard :kamera="k" :rekaman="rekamanKamera(k.camera_id)" :sekarang="sekarang" :cache-key="kunci"
                             :lampu-jalur="lampuJalur(k.phase)" :menunggu-yolo="tampilStatus && statusKartu?.faseYolo === k.phase" />
        </v-col>
      </v-row>
    </main>
  </div>
</template>
