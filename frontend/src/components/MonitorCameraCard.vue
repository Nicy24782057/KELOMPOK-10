<script setup>
import { computed, ref, watch, nextTick } from 'vue'
import { VIDEO_REPLAY } from '../config'
import LiveCameraPlayer from './LiveCameraPlayer.vue'
import VideoPlayer from './VideoPlayer.vue'
import MediaImage from './MediaImage.vue'
import DensityMeter from './DensityMeter.vue'
import KomposisiKendaraan from './KomposisiKendaraan.vue'
import DetailKameraDialog from './DetailKameraDialog.vue'
import { useKameraPemantauan } from '../composables'
import { jam, relatif, angka, KELAS } from '../utils/format'

const props = defineProps({
  kamera: { type: Object, required: true },
  rekaman: { type: Array, default: () => [] }, // rekaman MP4 milik kamera ini, terbaru dulu
  sekarang: { type: Number, default: () => Date.now() },
  cacheKey: { type: Number, default: 0 },
  lampuJalur: { type: String, default: '' },
  menungguYolo: Boolean,
})

const STATUS_JALUR = {
  green: { teks: 'Hijau aktif', warna: 'success', ikon: 'mdi-traffic-light' },
  yellow: { teks: 'Kuning', warna: 'warning', ikon: 'mdi-traffic-light-outline' },
  red: { teks: 'Merah', warna: 'error', ikon: 'mdi-stop-circle-outline' },
  transition: { teks: 'Transisi fase', warna: 'warning', ikon: 'mdi-timer-sand' },
  unknown: { teks: 'Status jalur belum ada', warna: 'netral', ikon: 'mdi-help-circle-outline' },
}
const statusJalur = computed(() => STATUS_JALUR[props.lampuJalur])
const LENSA_LAMPU = [
  { kode: 'red', nama: 'Merah' },
  { kode: 'yellow', nama: 'Kuning' },
  { kode: 'green', nama: 'Hijau' },
]
const teksLampuVirtual = computed(() => {
  const menyala = LENSA_LAMPU.find((lensa) => lensa.kode === props.lampuJalur)
  return menyala ? `Lampu virtual ${menyala.nama.toLowerCase()} menyala` : 'Lampu virtual menunggu status ESP32'
})

const {
  lok, p, plan, kat, su, snap, ss, gagal, tampil, rekamanAktif, srcLive, srcVideo, srcSnapshot, srcFrame, komposisi,
} = useKameraPemantauan(props)

const replayWadah = ref(null)

watch(tampil, async (mode) => {
  if (!VIDEO_REPLAY || mode !== 'video') return
  await nextTick()
  const video = replayWadah.value?.querySelector('video')
  if (video?.paused) video.play().catch(() => {})
})


const PILIHAN = [
  { value: 'live', label: 'Live', ikon: 'mdi-broadcast' },
  { value: 'video', label: 'Rekaman', ikon: 'mdi-play-circle-outline' },
  { value: 'frame', label: 'YOLO', ikon: 'mdi-image-filter-center-focus' },
  { value: 'snapshot', label: 'Snapshot', ikon: 'mdi-camera-outline' },
]
const pilihan = computed(() => PILIHAN.filter((o) => o.value !== 'live' || srcLive.value))
const detail = ref(false)
</script>

<template>
  <v-card class="kartu pa-3 h-100 d-flex flex-column transisi-naik" :class="{ 'jalur-aktif': lampuJalur === 'green' }">
    <!-- Kepala: identitas lokasi -->
    <div class="d-flex align-center ga-3 px-1 pt-1 pb-3">
      <div class="kode-fase">{{ lok.kode }}</div>
      <div class="flex-grow-1" style="min-width:0">
        <div class="font-weight-bold text-truncate">{{ lok.lokasi }}</div>
        <div class="teks-kecil teks-redup text-truncate">{{ lok.detail }} · arah {{ lok.arah }}</div>
      </div>
      <div v-if="statusJalur" class="lampu-virtual" role="img" :aria-label="teksLampuVirtual" :title="teksLampuVirtual">
        <span v-for="lensa in LENSA_LAMPU" :key="lensa.kode" class="lensa"
              :class="[`lensa-${lensa.kode}`, { menyala: lampuJalur === lensa.kode }]" aria-hidden="true" />
      </div>
      <v-chip :color="p ? su.warna : 'netral'" size="small" variant="tonal" class="flex-shrink-0">
        <v-icon start :icon="su.ikon" />{{ p ? su.label : 'Belum ada data' }}
      </v-chip>
    </div>

    <div v-if="statusJalur" class="d-flex flex-wrap align-center ga-2 px-1 pb-3">
      <v-chip :color="statusJalur.warna" variant="flat" size="small" class="font-weight-bold">
        <v-icon start :icon="statusJalur.ikon" />{{ statusJalur.teks }}
      </v-chip>
      <v-chip v-if="menungguYolo" color="#7c3aed" size="small" variant="tonal" title="Pemicu pengukuran tercatat">
        <v-icon start icon="mdi-crosshairs-scan" />Menunggu YOLO
      </v-chip>
    </div>

    <!-- Media -->
    <div class="posisi">
      <div ref="replayWadah" :class="{ 'replay-stack': VIDEO_REPLAY }">
        <LiveCameraPlayer class="replay-cover" v-if="tampil === 'live' && srcLive" :src="srcLive" :label="`Siaran CCTV ${lok.lokasi}`" />
        <VideoPlayer v-if="VIDEO_REPLAY || tampil === 'video'" :inert="VIDEO_REPLAY" :src="srcVideo" :mode-cctv="VIDEO_REPLAY" otomatis ringkas>
          <template #kosong>
            <img v-if="!VIDEO_REPLAY && srcSnapshot" :src="srcSnapshot" alt="" class="latar-snap" />
            <div class="pesan-kosong"><v-icon icon="mdi-movie-off-outline" size="20" /> Rekaman tidak tersedia</div>
          </template>
        </VideoPlayer>
        <MediaImage class="replay-cover" v-if="tampil === 'frame'" :src="srcFrame" pas :alt="`Frame YOLO ${lok.lokasi}`" kosong="Frame YOLO tidak tersedia untuk pengukuran ini" />
        <MediaImage class="replay-cover" v-if="tampil === 'snapshot' || (tampil === 'live' && !srcLive)" :src="srcSnapshot" :alt="`Snapshot ${lok.lokasi}`" kosong="Snapshot belum tersedia" />
      </div>

      <div class="media-overlay-atas overlay">
        <span class="lencana-kaca">
          <v-icon icon="mdi-cctv" size="14" />
          <template v-if="tampil === 'live'">Live · Pemkot Yogya</template>
          <template v-else-if="tampil === 'frame'">{{ p?.frame_id || 'Frame YOLO' }}</template>
          <template v-else-if="tampil === 'snapshot'">{{ ss.label }} · {{ jam(snap.waktu) }}</template>
          <template v-else-if="VIDEO_REPLAY">CCTV {{ lok.kode }} ? Replay</template>
          <template v-else>Rekaman {{ lok.kode }}<template v-if="rekamanAktif"> · {{ jam(rekamanAktif.diubah) }}</template></template>
        </span>
        <div class="pilih-media" role="radiogroup" aria-label="Tampilan media">
          <button v-for="o in pilihan" :key="o.value" type="button" role="radio" :aria-checked="tampil === o.value" :aria-label="o.label"
                  :class="{ aktif: tampil === o.value }" :title="o.label" @click="tampil = o.value">
            <v-icon :icon="o.ikon" size="16" />
          </button>
        </div>
      </div>
    </div>

    <div v-if="VIDEO_REPLAY" class="teks-kecil teks-redup px-1 mt-2">Pemutaran independen dari waktu pengukuran AI.</div>

    <!-- Info -->
    <div class="px-1 pt-4 d-flex flex-column flex-grow-1">
      <div v-if="gagal" class="kotak-info d-flex ga-3">
        <v-icon icon="mdi-alert-circle-outline" color="error" />
        <div>
          <div class="font-weight-bold text-error">Data tidak tersedia</div>
          <div class="teks-kecil teks-redup">Pengukuran tidak sah{{ p.failure_reason ? ` (${p.failure_reason})` : '' }}. Bukan berarti nol kendaraan.</div>
        </div>
      </div>
      <div v-else-if="!p" class="kotak-info d-flex align-center ga-3">
        <v-icon icon="mdi-timer-sand" class="teks-redup" />
        <div class="teks-redup teks-kecil">Menunggu pengukuran giliran berikutnya.</div>
      </div>

      <template v-else>
        <div class="d-flex align-end justify-space-between mb-3">
          <div>
            <div class="label-mini mb-1">Kategori</div>
            <div class="d-flex align-center ga-2">
              <v-icon :icon="kat.ikon" :color="kat.warna" />
              <span class="text-title-large font-weight-bold">{{ plan ? kat.label : 'Belum tersedia' }}</span>
            </div>
          </div>
          <div class="text-right">
            <div class="label-mini mb-1">{{ p?.preview_only ? "Usulan hijau" : "Rencana hijau" }}</div>
            <template v-if="plan?.green_s != null">
              <span class="angka-besar text-success">{{ plan.green_s }}</span><span class="teks-redup ml-1">detik</span>
            </template>
            <span v-else class="font-weight-bold teks-redup teks-kecil">Durasi belum tersedia</span>
          </div>
        </div>
        <DensityMeter :kategori="plan?.category" class="mb-4" />

        <div class="kotak-info rapat">
          <div class="statistik">
            <div>
              <div class="label-mini">Kendaraan di ROI</div>
              <div class="nilai">{{ angka(p.vehicle_count) }}</div>
              <div class="satuan">kendaraan</div>
            </div>
            <div>
              <div class="label-mini">Kerapatan (k)</div>
              <div class="nilai">{{ angka(p.density_k, 1) }}</div>
              <div class="satuan">kend/km/lajur</div>
            </div>
          </div>
          <div v-if="komposisi.length" class="garis-atas px-4 py-3">
            <div v-if="VIDEO_REPLAY" class="grid-kelas">
              <div v-for="kelas in ['motorcycle', 'car', 'bus', 'truck']" :key="kelas" class="slot-kelas">
                <div class="teks-kecil teks-redup">{{ KELAS[kelas] }}</div>
                <div class="font-weight-bold">{{ angka(p.class_counts?.[kelas]) }}</div>
              </div>
            </div>
            <KomposisiKendaraan v-else :komposisi="komposisi" />
          </div>
        </div>
        <div v-if="p.measurement_status === 'zero_vehicle_valid'" class="teks-kecil teks-redup mt-2">0 kendaraan berarti ROI kosong (pengukuran valid).</div>
      </template>

      <v-spacer />
      <div class="d-flex align-center justify-space-between mt-4 teks-kecil teks-redup">
        <span><v-icon icon="mdi-update" size="14" class="mr-1" />Diukur {{ relatif(p?.measured_at, sekarang) }}</span>
        <v-btn size="small" variant="tonal" color="primary" prepend-icon="mdi-information-outline" @click="detail = true">Detail</v-btn>
      </div>
    </div>

    <DetailKameraDialog v-model="detail" :kamera="kamera" :rekaman="rekaman" :sekarang="sekarang" :cache-key="cacheKey" />
  </v-card>
</template>

<style scoped>
.lampu-virtual {
  display: grid;
  flex: 0 0 auto;
  gap: 3px;
  padding: 4px;
  border-radius: 9px;
  border: 1px solid #475569;
  background: #111827;
}

.lensa {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 1px solid #596578;
  background: #293344;
}

.lensa.menyala {
  background: var(--warna-lensa);
  border-color: var(--warna-lensa);
  box-shadow: 0 0 7px var(--warna-lensa);
}

.lensa-red { --warna-lensa: #ff5a5f; }
.lensa-yellow { --warna-lensa: #ffc83d; }
.lensa-green { --warna-lensa: #3ce77f; }

.jalur-aktif {
  outline: 3px solid rgb(var(--v-theme-success));
  outline-offset: -3px;
}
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

.grid-kelas { display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 5px; }
.slot-kelas { text-align: center; padding: 8px 2px; border-radius: 8px; background: rgba(var(--v-theme-on-surface), .05); }
.posisi { position: relative; }
.posisi :deep(.kontrol) { margin-top: 8px; }
.overlay { z-index: 2; pointer-events: none; align-items: center; }
.latar-snap { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: .35; }
.pesan-kosong { position: relative; display: flex; align-items: center; gap: 6px; font-weight: 600; font-size: .85rem; color: #fff;
  background: rgba(10,15,28,.65); padding: 6px 12px; border-radius: 10px; }

.pilih-media {
  pointer-events: auto; display: inline-flex; padding: 3px; gap: 2px; border-radius: 11px;
  background: rgba(10, 15, 28, 0.62); backdrop-filter: blur(8px); border: 1px solid rgba(255,255,255,.12);
}
.pilih-media button {
  display: inline-grid; place-items: center; width: 30px; height: 26px; border: 0; border-radius: 8px;
  color: rgba(255,255,255,.75); background: transparent; cursor: pointer; transition: background .15s, color .15s;
}
.pilih-media button:hover { color: #fff; background: rgba(255,255,255,.08); }
.pilih-media button.aktif { color: #0b1220; background: #fff; }
.pilih-media button:focus-visible { outline: 2px solid rgb(var(--v-theme-primary)); outline-offset: 1px; }

.statistik { display: grid; grid-template-columns: 1fr 1fr; }
.statistik > div { padding: 12px 16px; min-width: 0; }
@media (max-width: 480px) { .statistik > div { padding: 10px 12px; } }
.statistik > div + div { border-left: 1px solid rgba(var(--v-theme-on-surface), 0.06); }
.nilai { font-size: 1.35rem; font-weight: 800; line-height: 1.3; font-variant-numeric: tabular-nums; white-space: nowrap; }
.satuan { font-size: .72rem; color: rgba(var(--v-theme-on-surface), 0.55); }
.overlay .lencana-kaca { white-space: nowrap; min-width: 0; overflow: hidden; }
.garis-atas { border-top: 1px solid rgba(var(--v-theme-on-surface), 0.06); }
</style>
