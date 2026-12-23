<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import { VIDEO_REPLAY } from '../config'
import { useDisplay } from 'vuetify'
import LiveCameraPlayer from './LiveCameraPlayer.vue'
import VideoPlayer from './VideoPlayer.vue'
import MediaImage from './MediaImage.vue'
import DensityMeter from './DensityMeter.vue'
import KomposisiKendaraan from './KomposisiKendaraan.vue'
import { useKameraPemantauan } from '../composables'
import { SUMBER_DETAIL, statusRencana, waktu, jam, relatif, angka, ukuran } from '../utils/format'

const buka = defineModel({ type: Boolean, default: false })
const props = defineProps({
  kamera: { type: Object, required: true },
  rekaman: { type: Array, default: () => [] },
  sekarang: { type: Number, default: () => Date.now() },
  cacheKey: { type: Number, default: 0 },
})

const { smAndDown, xs } = useDisplay()
const {
  lok, p, plan, kat, su, snap, ss, gagal, tampil, pilihRekaman, rekamanAktif, srcLive, srcVideo, srcSnapshot, srcFrame, komposisi,
} = useKameraPemantauan(props)

const replayWadah = ref(null)

watch(tampil, async (mode) => {
  if (!VIDEO_REPLAY || mode !== 'video') return
  await nextTick()
  const video = replayWadah.value?.querySelector('video')
  if (video?.paused) video.play().catch(() => {})
})


const ringkasan = computed(() => [
  { label: 'Kategori', nilai: plan.value ? kat.value.label : '-', ikon: kat.value.ikon, warna: plan.value ? kat.value.warna : undefined },
  { label: p.value?.preview_only ? 'Usulan hijau' : 'Rencana hijau', nilai: plan.value?.green_s ?? '-', satuan: plan.value?.green_s != null ? 'detik' : '', ikon: 'mdi-traffic-light', warna: plan.value?.green_s != null ? 'success' : undefined },
  { label: 'Kendaraan di ROI', nilai: angka(p.value?.vehicle_count), ikon: 'mdi-car-multiple' },
  { label: 'Kerapatan (k)', nilai: angka(p.value?.density_k, 1), satuan: p.value?.density_k != null ? 'kend/km/lajur' : '', ikon: 'mdi-gauge' },
])

const identitas = computed(() => [
  { label: 'ID pengukuran', nilai: p.value?.measurement_id, salin: true },
  { label: 'ID frame', nilai: p.value?.frame_id, salin: true },
  { label: 'Sesi / giliran', nilai: p.value ? `${p.value.session_id ?? '-'} / ${p.value.turn_id ?? '-'}` : null },
  { label: 'ID rencana', nilai: plan.value?.plan_id, salin: true },
  { label: 'Versi parameter', nilai: plan.value?.parameter_version },
  { label: 'Model deteksi', nilai: p.value?.model_version },
  { label: 'Pengendali', nilai: p.value?.controller_id },
])

const waktuSumber = computed(() => [
  { label: 'Waktu ukur', nilai: waktu(p.value?.measured_at), sub: relatif(p.value?.measured_at, props.sekarang) },
  { label: 'Status rencana', nilai: statusRencana(p.value?.plan_status).label },
  { label: 'Snapshot', nilai: ss.value.label, sub: snap.value.waktu ? jam(snap.value.waktu) : null },
  { label: 'Rekaman', nilai: rekamanAktif.value?.nama || 'Tidak tersedia',
    sub: rekamanAktif.value ? `${waktu(rekamanAktif.value.diubah)} · ${ukuran(rekamanAktif.value.ukuran_byte)}` : null },
  { label: 'Sumber data', nilai: SUMBER_DETAIL[props.kamera.sumber_detail] || props.kamera.sumber_detail || '-' },
])

const lokasiInfo = computed(() => {
  const roi = p.value?.length_m ?? lok.value.roi_m
  const lajur = p.value?.lanes ?? lok.value.lajur
  return [
    lok.value.detail,
    `arah ${lok.value.arah}`,
    roi != null ? `ROI ${roi} m` : null,
    lajur != null ? `${lajur} lajur` : null,
  ].filter(Boolean).join(' · ')
})

const tersalin = ref(null)
async function salin(teks) {
  try {
    await navigator.clipboard.writeText(teks)
    tersalin.value = teks
    setTimeout(() => { if (tersalin.value === teks) tersalin.value = null }, 1500)
  } catch { /* clipboard tidak tersedia (mis. bukan https) */ }
}
</script>

<template>
  <v-dialog v-model="buka" :fullscreen="smAndDown" max-width="1100" scrollable>
    <v-card class="dialog-detail" :rounded="smAndDown ? 0 : 'xl'">
      <!-- Kepala -->
      <div class="kepala d-flex align-center ga-3 px-5 py-4">
        <div class="kode-fase">{{ lok.kode }}</div>
        <div class="flex-grow-1" style="min-width:0">
          <div class="text-title-medium font-weight-bold text-truncate">CCTV {{ lok.kode }} · {{ lok.lokasi }}</div>
          <div class="teks-kecil teks-redup text-truncate">{{ lokasiInfo }}</div>
        </div>
        <v-chip :color="p ? su.warna : 'netral'" size="small" variant="tonal" class="d-none d-sm-flex">
          <v-icon start :icon="su.ikon" />{{ p ? su.label : 'Belum ada data' }}
        </v-chip>
        <v-btn icon="mdi-close" variant="text" size="small" aria-label="Tutup" @click="buka = false" />
      </div>
      <v-divider />

      <v-card-text class="pa-5">
        <div v-if="buka" class="grid-detail">
          <!-- Kiri: media -->
          <section class="area-media">
            <div v-if="VIDEO_REPLAY" class="teks-kecil teks-redup mb-3">Rekaman asli · pemutaran independen dari waktu pengukuran AI</div>
            <v-btn-toggle v-model="tampil" mandatory density="compact" rounded="lg" variant="outlined" divided class="mb-3 w-100 toggle-penuh">
              <v-btn v-if="srcLive" value="live" size="small">Live</v-btn>
              <v-btn value="video" size="small">Rekaman</v-btn>
              <v-btn value="frame" size="small">YOLO</v-btn>
              <v-btn value="snapshot" size="small">Snapshot</v-btn>
            </v-btn-toggle>

            <div ref="replayWadah" :class="{ 'replay-stack': VIDEO_REPLAY }">
              <LiveCameraPlayer class="replay-cover" v-if="tampil === 'live' && srcLive" :src="srcLive" :label="`Siaran CCTV ${lok.lokasi}`" />
              <VideoPlayer v-if="VIDEO_REPLAY || tampil === 'video'" :inert="VIDEO_REPLAY" :src="srcVideo" :mode-cctv="VIDEO_REPLAY" otomatis :ringkas="xs" />
              <MediaImage class="replay-cover" v-if="tampil === 'frame'" :src="srcFrame" pas :alt="`Frame YOLO ${lok.lokasi}`" kosong="Frame YOLO tidak tersedia untuk pengukuran ini" />
              <MediaImage class="replay-cover" v-if="tampil === 'snapshot' || (tampil === 'live' && !srcLive)" :src="srcSnapshot" :alt="`Snapshot ${lok.lokasi}`" kosong="Snapshot belum tersedia" />
            </div>

            <v-select v-if="tampil === 'video' && rekaman.length > 1" v-model="pilihRekaman" :items="rekaman" item-title="nama" item-value="url"
                      label="Rekaman" density="compact" variant="outlined" hide-details rounded="lg" class="mt-3" prepend-inner-icon="mdi-filmstrip">
              <template #item="{ props: ip, item }">
                <v-list-item v-bind="ip" :subtitle="waktu(item.raw.diubah)" />
              </template>
            </v-select>

          </section>

          <!-- Waktu & sumber: di bawah media (desktop) atau paling akhir (HP) -->
          <section class="area-waktu">
            <div class="label-mini mb-2">Waktu &amp; sumber</div>
            <div class="kotak-info rapat daftar">
              <div v-for="b in waktuSumber" :key="b.label" class="baris">
                <span class="teks-kecil teks-redup">{{ b.label }}</span>
                <span class="nilai-baris bungkus">
                  <span class="teks-kecil font-weight-bold">{{ b.nilai }}</span>
                  <span v-if="b.sub" class="teks-kecil teks-redup d-block d-sm-inline ml-sm-2">{{ b.sub }}</span>
                </span>
                <span class="spasi-salin" />
              </div>
            </div>
          </section>

          <!-- Kanan: data -->
          <section class="area-data">
            <v-alert v-if="gagal" type="error" variant="tonal" rounded="lg" density="compact" class="mb-4"
                     :text="`Pengukuran tidak sah${p.failure_reason ? ` (${p.failure_reason})` : ''}. Bukan berarti nol kendaraan.`" />
            <v-alert v-else-if="!p" type="info" variant="tonal" rounded="lg" density="compact" class="mb-4" text="Menunggu pengukuran giliran berikutnya." />

            <div class="label-mini mb-2">Ringkasan pengukuran</div>
            <div class="grid-ringkas">
              <div v-for="r in ringkasan" :key="r.label" class="kotak-info py-3 px-3">
                <div class="d-flex align-center ga-1 teks-kecil teks-redup"><v-icon :icon="r.ikon" size="14" />{{ r.label }}</div>
                <div class="nilai" :class="r.warna ? `text-${r.warna}` : ''">{{ r.nilai }}</div>
                <div v-if="r.satuan" class="teks-kecil teks-redup">{{ r.satuan }}</div>
              </div>
            </div>
            <DensityMeter v-if="p && !gagal" :kategori="plan?.category" class="mt-3" />

            <template v-if="komposisi.length">
              <div class="label-mini mt-6 mb-2">Komposisi kendaraan</div>
              <div class="kotak-info"><KomposisiKendaraan :komposisi="komposisi" lengkap /></div>
            </template>

            <div class="label-mini mt-6 mb-2">Identitas pengukuran</div>
            <div class="kotak-info rapat daftar">
              <div v-for="b in identitas" :key="b.label" class="baris">
                <span class="teks-kecil teks-redup">{{ b.label }}</span>
                <span class="mono nilai-baris" :title="b.nilai || ''">{{ b.nilai ?? '-' }}</span>
                <v-btn v-if="b.salin && b.nilai" size="x-small" variant="text" density="comfortable"
                       :icon="tersalin === b.nilai ? 'mdi-check' : 'mdi-content-copy'" :color="tersalin === b.nilai ? 'success' : undefined"
                       :aria-label="`Salin ${b.label}`" @click="salin(b.nilai)" />
                <span v-else class="spasi-salin" />
              </div>
            </div>
          </section>
        </div>
      </v-card-text>
    </v-card>
  </v-dialog>
</template>

<style scoped>
.replay-stack {
  display: grid;
  isolation: isolate;
  align-items: start;
}
.replay-stack > * {
  grid-area: 1 / 1;
  min-width: 0;
}
.replay-stack > .replay-cover {
  z-index: 1;
  background: #0b1220;
}
.replay-stack :deep(.kontrol) {
  display: none;
}

.dialog-detail { background: rgb(var(--v-theme-surface)) !important; }
.toggle-penuh :deep(.v-btn) { flex: 1 1 0; }
.grid-detail { display: grid; gap: 24px; grid-template-columns: minmax(0, 1fr); grid-template-areas: 'media' 'data' 'waktu'; }
.area-media { grid-area: media; min-width: 0; }
.area-data { grid-area: data; min-width: 0; }
.area-waktu { grid-area: waktu; min-width: 0; }
@media (min-width: 960px) {
  .grid-detail { column-gap: 28px; row-gap: 24px; grid-template-columns: minmax(0, 7fr) minmax(0, 5fr);
    grid-template-rows: auto 1fr; grid-template-areas: 'media data' 'waktu data'; }
}
.grid-ringkas { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.nilai { font-size: 1.4rem; font-weight: 800; line-height: 1.25; margin-top: 2px; font-variant-numeric: tabular-nums; }
.daftar .baris {
  display: grid; grid-template-columns: 120px minmax(0, 1fr) 28px; align-items: center; gap: 8px;
  padding: 8px 8px 8px 14px; min-height: 42px;
}
.daftar .baris + .baris { border-top: 1px solid rgba(var(--v-theme-on-surface), 0.06); }
.nilai-baris { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; text-align: right; word-break: normal; }
.nilai-baris.bungkus { white-space: normal; }
.spasi-salin { width: 28px; }
</style>
