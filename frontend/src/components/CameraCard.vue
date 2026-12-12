<script setup>
import { computed } from 'vue'
import MediaImage from './MediaImage.vue'
import DensityMeter from './DensityMeter.vue'
import { api } from '../api'
import { lokasi, kategori, sumberSnapshot, KONDISI, relatif, jam } from '../utils/format'

const props = defineProps({ kamera: { type: Object, required: true }, sekarang: { type: Number, default: () => Date.now() }, cacheKey: { type: Number, default: 0 } })
const lok = computed(() => lokasi(props.kamera.camera_id))
const r = computed(() => props.kamera.ringkasan || {})
const kat = computed(() => kategori(r.value.kategori))
const snap = computed(() => props.kamera.snapshot || {})
const ss = computed(() => sumberSnapshot(snap.value.status_sumber))
const src = computed(() => {
  if (!snap.value.tersedia || !snap.value.url) return null
  const u = api.urlMedia(snap.value.url)
  return u + (u.includes('?') ? '&' : '?') + 't=' + props.cacheKey
})
const adaData = computed(() => r.value.kondisi === 'data_tersedia')
const gagal = computed(() => r.value.kondisi === 'pengukuran_gagal')
const rencanaAda = computed(() => r.value.status_rencana === 'tersedia')
</script>

<template>
  <v-card class="kartu pa-3 h-100 d-flex flex-column transisi-naik">
    <!-- Kepala: identitas lokasi -->
    <div class="d-flex align-center ga-3 px-1 pt-1 pb-3">
      <div class="kode-fase">{{ lok.kode }}</div>
      <div class="flex-grow-1" style="min-width:0">
        <div class="font-weight-bold text-truncate">{{ lok.lokasi }}</div>
        <div class="teks-kecil teks-redup text-truncate">{{ lok.detail }} · arah {{ lok.arah }}</div>
      </div>
      <v-chip :color="ss.warna" size="small" variant="tonal" class="flex-shrink-0">
        <span v-if="snap.status_sumber === 'aktif'" class="titik-hidup mr-2" style="background:#22c55e" />
        <v-icon v-else start :icon="ss.ikon" />
        {{ ss.label }}
      </v-chip>
    </div>

    <MediaImage :src="src" :alt="`Snapshot ${lok.lokasi}`" kosong="Snapshot belum tersedia">
      <div class="media-overlay-atas" style="pointer-events:none">
        <span class="lencana-kaca">
          <v-icon icon="mdi-cctv" size="14" /> CCTV {{ lok.kode }}<template v-if="snap.waktu"> · {{ jam(snap.waktu) }}</template>
        </span>
      </div>
    </MediaImage>

    <div class="px-1 pt-4 d-flex flex-column flex-grow-1">
      <template v-if="adaData">
        <div class="d-flex align-end justify-space-between mb-3">
          <div>
            <div class="label-mini mb-1">Kategori</div>
            <div class="d-flex align-center ga-2">
              <v-icon :icon="kat.ikon" :color="kat.warna" />
              <span class="text-title-large font-weight-bold">{{ kat.label }}</span>
            </div>
          </div>
          <div class="text-right">
            <div class="label-mini mb-1">Rekomendasi hijau</div>
            <template v-if="r.rekomendasi_hijau_s != null">
              <span class="angka-besar text-success">{{ r.rekomendasi_hijau_s }}</span><span class="teks-redup ml-1">detik</span>
            </template>
            <span v-else class="font-weight-bold teks-redup teks-kecil">Durasi belum tersedia</span>
          </div>
        </div>
        <DensityMeter :kategori="r.kategori" />
      </template>
      <div v-else class="kotak-info d-flex ga-3">
        <v-icon :icon="gagal ? 'mdi-alert-circle-outline' : 'mdi-timer-sand'" :color="gagal ? 'error' : undefined" :class="{ 'teks-redup': !gagal }" />
        <div>
          <div class="font-weight-bold" :class="{ 'text-error': gagal }">{{ (KONDISI[r.kondisi] || KONDISI.data_belum_tersedia).label }}</div>
          <div class="teks-redup teks-kecil">Ringkasan akan tampil setelah pengukuran berikutnya.</div>
        </div>
      </div>

      <v-spacer />
      <div class="d-flex align-center justify-space-between ga-2 mt-4 teks-kecil teks-redup">
        <span class="text-truncate"><v-icon icon="mdi-update" size="14" class="mr-1" />Diukur {{ relatif(r.waktu_pengukuran, sekarang) }}</span>
        <v-chip size="small" :color="rencanaAda ? 'success' : 'netral'" variant="tonal" class="flex-shrink-0">
          <v-icon start :icon="rencanaAda ? 'mdi-check-circle-outline' : 'mdi-timer-sand'" />
          {{ rencanaAda ? 'Rencana tersedia' : 'Rencana tertunda' }}
        </v-chip>
      </div>
    </div>
  </v-card>
</template>
