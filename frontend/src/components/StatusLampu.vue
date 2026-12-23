<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import { jam } from '../utils/format'

const props = defineProps({ petugas: Boolean })
const emit = defineEmits(['status-kartu'])
const laporan = ref(null)
const sekarang = ref(performance.now())
const berlakuSampai = ref(0)
const lampuSampai = ref(0)
const yoloSampai = ref(0)
let jadwal
let jamLokal
let berhenti = false
let memuat = false

const aktif = computed(() => sekarang.value < berlakuSampai.value ? laporan.value?.aktif : null)
const sinyal = computed(() => sekarang.value < lampuSampai.value ? aktif.value : null)
const yolo = computed(() => aktif.value && sekarang.value < yoloSampai.value ? laporan.value?.yolo?.phase : null)
if (props.petugas) {
  watch([aktif, sinyal, yolo], ([lampu, lampuTerpantau, faseYolo]) => {
    emit('status-kartu', { lampu, lampuTerpantau, faseYolo })
  }, { immediate: true })
}
const fase = computed(() => Object.entries(laporan.value?.terakhir || {}).sort(([a], [b]) => a.localeCompare(b)))
const labelMode = { adaptive: 'Adaptif', static: 'Statis cadangan' }
const varianStatus = props.petugas ? 'flat' : 'tonal'

function jedaPenyegaran() {
  if (!props.petugas || !laporan.value) return 2000
  const sisa = berlakuSampai.value - sekarang.value
  return aktif.value?.lamp_state === 'green' && sisa > 2000 ? 1000 : 500
}

function tanganiVisibilitas() {
  clearTimeout(jadwal)
  if (!document.hidden) muat()
}

async function muat() {
  if (berhenti || memuat || (props.petugas && document.hidden)) return
  memuat = true
  const mulai = performance.now()
  try {
    const data = await api.statusLampu(props.petugas)
    laporan.value = data
    // Beri batas aktif dari jam server, dikurangi waktu permintaan sebagai perkiraan konservatif.
    berlakuSampai.value = mulai + (data.aktif?.berlaku_ms || 0)
    const lampu = data.aktif
    const batasLama = lampu?.lamp_state === 'all_red' ? 0 : lampu?.berlaku_ms
    lampuSampai.value = mulai + (lampu?.lampu_berlaku_ms ?? batasLama ?? 0)
    yoloSampai.value = mulai + (data.yolo?.berlaku_ms || 0)
  } catch {
    laporan.value = null
    berlakuSampai.value = 0
    lampuSampai.value = 0
    yoloSampai.value = 0
  } finally {
    sekarang.value = performance.now()
    memuat = false
    if (!berhenti && (!props.petugas || !document.hidden)) {
      jadwal = setTimeout(muat, jedaPenyegaran())
    }
  }
}

onMounted(() => {
  muat()
  if (props.petugas) document.addEventListener('visibilitychange', tanganiVisibilitas)
  jamLokal = setInterval(() => { sekarang.value = performance.now() }, props.petugas ? 150 : 500)
})
onBeforeUnmount(() => {
  berhenti = true
  clearTimeout(jadwal)
  clearInterval(jamLokal)
  if (props.petugas) document.removeEventListener('visibilitychange', tanganiVisibilitas)
})
</script>

<template>
  <v-card class="kartu pa-4">
    <div class="d-flex flex-wrap align-center ga-3" aria-live="polite">
      <v-icon icon="mdi-traffic-light" />
      <h2 class="font-weight-bold text-subtitle-1">Status lampu prototipe</h2>
      <v-chip v-if="aktif?.lamp_state === 'green'" color="success" size="small" :variant="varianStatus">
        Fase {{ aktif.phase }} hijau
      </v-chip>
      <v-chip v-else-if="aktif?.lamp_state === 'yellow' || (petugas && aktif?.lamp_state === 'pre_green')"
              color="warning" size="small" :variant="varianStatus">
        Fase {{ aktif.phase }} kuning
      </v-chip>
      <v-chip v-else-if="aktif" color="warning" size="small" :variant="varianStatus">
        <v-icon v-if="petugas" start icon="mdi-timer-sand" />Transisi fase
      </v-chip>
      <v-chip v-else-if="petugas" color="netral" variant="flat" size="small">
        <v-icon start icon="mdi-help-circle-outline" />Menunggu status terbaru ESP32
      </v-chip>
      <span v-else class="teks-kecil teks-redup">Menunggu status terbaru ESP32</span>
    </div>
    <template v-if="aktif?.lamp_state === 'green'">
      <div v-if="aktif.applied_green_s != null" class="mt-2">
        Hijau dijalankan <strong>{{ aktif.applied_green_s }} detik</strong>
        <span v-if="labelMode[aktif.mode]" class="ml-2 teks-kecil teks-redup">{{ labelMode[aktif.mode] }}</span>
      </div>
      <div v-else class="mt-2 teks-kecil teks-redup">ESP32 belum melaporkan durasi yang diterapkan.</div>
      <div v-if="petugas && aktif.turn_id != null" class="mt-1 teks-kecil teks-redup">
        Sesi {{ aktif.session_id }} / giliran {{ aktif.turn_id }}
      </div>
    </template>
    <div v-if="fase.length" class="mt-3 d-flex flex-wrap ga-2">
      <span class="align-self-center teks-kecil teks-redup">Hijau terakhir dijalankan</span>
      <v-chip v-for="[huruf, data] in fase" :key="huruf" size="small" variant="outlined" :title="labelMode[data.mode]">
        {{ huruf }} · {{ data.applied_green_s }} detik · {{ jam(data.waktu) }}
      </v-chip>
    </div>
  </v-card>
</template>
