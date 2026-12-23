<script setup>
import { ref, computed, onMounted } from 'vue'
import AppBar from '../components/AppBar.vue'
import CameraCard from '../components/CameraCard.vue'
import StatusLampu from '../components/StatusLampu.vue'
import { api } from '../api'
import { ARSIP_UJI, DATA_MODE } from '../config'
import { usePenyegaran } from '../composables'
import { KATEGORI, jam, pesanGalat } from '../utils/format'

const kamera = ref([])
const memuat = ref(true)
const galat = ref(null)
const terakhir = ref(null)
const sudahMasuk = ref(false)

async function muat() {
  try {
    const data = await api.kameraPublik()
    kamera.value = data.kamera || []
    galat.value = null
    terakhir.value = new Date().toISOString()
  } catch (e) {
    galat.value = pesanGalat(e)
  } finally {
    memuat.value = false
  }
}
const { sisa, sekarang, kunci, segarkan, total } = usePenyegaran(muat)
const labelPantauan = ARSIP_UJI ? 'Arsip CCTV' : DATA_MODE === 'mock' ? 'Simulasi' : 'Pantauan CCTV'
onMounted(async () => {
  try { const s = await api.saya(); sudahMasuk.value = s.login && s.petugas } catch { /* abaikan */ }
})

const ringkas = computed(() => {
  const ada = kamera.value.filter((k) => k.ringkasan?.kondisi === 'data_tersedia')
  const hitung = { singkat: 0, rendah: 0, sedang: 0, tinggi: 0 }
  ada.forEach((k) => { if (hitung[k.ringkasan.kategori] !== undefined) hitung[k.ringkasan.kategori]++ })
  const hijau = ada.map((k) => k.ringkasan.rekomendasi_hijau_s).filter((x) => x != null)
  const aktif = kamera.value.filter((k) => k.snapshot?.status_sumber === 'aktif').length
  return {
    hitung,
    aktif,
    total: kamera.value.length,
    siklus: hijau.reduce((a, b) => a + b, 0),
  }
})

const LANGKAH = [
  { ikon: 'mdi-cctv', warna: 'primary', judul: 'Pengamatan CCTV',
    teks: 'Setiap giliran fase, satu frame CCTV diambil dan kendaraan di area pengamatan (ROI) dihitung.' },
  { ikon: 'mdi-chart-bell-curve-cumulative', warna: 'secondary', judul: 'Kategori kepadatan', teks: null },
  { ikon: 'mdi-traffic-light', warna: 'success', judul: 'Rekomendasi durasi hijau',
    teks: 'Durasi hijau disusun dari kategori kepadatan dan dikirim ke pengendali lampu pada prototipe.' },
]
</script>

<template>
  <div>
    <AppBar>
      <v-btn v-if="sudahMasuk" to="/pemantauan" color="primary" variant="flat" prepend-icon="mdi-monitor-dashboard" class="mr-1">
        <span class="d-none d-sm-inline">Ruang Pemantauan</span><span class="d-sm-none">Pantau</span>
      </v-btn>
      <v-btn v-else to="/masuk" color="primary" variant="tonal" prepend-icon="mdi-login" class="mr-1">Masuk</v-btn>
    </AppBar>

    <main class="wadah pt-8 pt-md-12">
      <!-- Hero -->
      <section class="hero mb-12">
        <div>
          <v-chip color="success" variant="tonal" size="small" class="mb-5">
            {{ labelPantauan }} · {{ ringkas.total }} kamera
          </v-chip>
          <h1 class="judul-besar mb-4">
            Kondisi lalu lintas simpang, <span class="gradien-teks">dibaca dari CCTV secara otomatis.</span>
          </h1>
          <p class="teks-redup mb-0" style="max-width: 560px; font-size: 1.02rem; line-height: 1.7">
            Snapshot terbaru dari CCTV A, B, dan C dianalisis untuk memperkirakan kepadatan kendaraan,
            lalu sistem menyusun rekomendasi durasi lampu hijau untuk setiap fase.
          </p>
          <div class="d-flex flex-wrap ga-3 mt-7">
            <v-btn color="primary" variant="flat" size="large" href="#kamera" append-icon="mdi-arrow-down" class="tombol-hero">Lihat kamera</v-btn>
            <v-btn v-if="!sudahMasuk" to="/masuk" variant="tonal" size="large" prepend-icon="mdi-shield-lock-outline" class="tombol-hero">Masuk petugas</v-btn>
          </div>
        </div>

        <!-- Ringkasan -->
        <v-card class="kartu pa-5 pa-sm-6">
          <div class="d-flex align-center justify-space-between mb-4">
            <div>
              <div class="judul-seksi">Ringkasan saat ini</div>
              <div class="teks-kecil teks-redup">Diperbarui {{ jam(terakhir) }}</div>
            </div>
            <v-progress-circular :model-value="(sisa / total) * 100" size="38" width="3" color="primary">
              <v-btn icon size="x-small" variant="text" :loading="memuat" aria-label="Segarkan" @click="segarkan"><v-icon icon="mdi-refresh" /></v-btn>
            </v-progress-circular>
          </div>

          <div class="grid-kategori mb-3">
            <div v-for="(info, k) in KATEGORI" :key="k" class="kotak-info tile-kategori">
              <v-icon :icon="info.ikon" :color="info.warna" size="20" />
              <div class="angka-besar mt-2" :class="`text-${info.warna}`">{{ ringkas.hitung[k] }}</div>
              <div class="teks-kecil teks-redup mt-1">{{ info.label }}</div>
            </div>
          </div>

          <div class="kotak-info rapat">
            <div class="baris-ringkas">
              <span class="d-flex align-center ga-2 teks-redup teks-kecil"><v-icon icon="mdi-cctv" size="16" />Kamera aktif</span>
              <span class="font-weight-bold">{{ ringkas.aktif }}<span class="teks-redup">/{{ ringkas.total }}</span></span>
            </div>
            <div class="baris-ringkas">
              <span class="d-flex align-center ga-2 teks-redup teks-kecil"><v-icon icon="mdi-traffic-light" size="16" />Total rekomendasi hijau</span>
              <span class="font-weight-bold">{{ ringkas.siklus || '–' }} <span class="teks-redup teks-kecil font-weight-regular">detik</span></span>
            </div>
            <div class="baris-ringkas">
              <span class="d-flex align-center ga-2 teks-redup teks-kecil"><v-icon icon="mdi-timer-outline" size="16" />Penyegaran berikutnya</span>
              <span class="font-weight-bold">{{ sisa }} <span class="teks-redup teks-kecil font-weight-regular">detik</span></span>
            </div>
          </div>
        </v-card>
      </section>

      <v-alert v-if="galat" type="warning" variant="tonal" class="mb-6" rounded="lg" :text="galat" />

      <StatusLampu v-if="!ARSIP_UJI && DATA_MODE === 'api'" class="mb-6" />

      <!-- Kamera -->
      <section id="kamera" class="seksi">
        <div class="kepala-seksi">
          <div>
            <h2 class="judul-seksi">Snapshot kamera</h2>
            <div class="teks-kecil teks-redup">Diperbarui otomatis setiap {{ total }} detik · hanya snapshot yang diizinkan tayang</div>
          </div>
        </div>
        <v-row>
          <template v-if="memuat && !kamera.length">
            <v-col v-for="i in 3" :key="i" cols="12" md="6" lg="4"><v-skeleton-loader class="kartu" type="image, list-item-two-line, list-item" /></v-col>
          </template>
          <v-col v-for="k in kamera" :key="k.camera_id" cols="12" md="6" lg="4">
            <CameraCard :kamera="k" :sekarang="sekarang" :cache-key="kunci" />
          </v-col>
          <v-col v-if="!memuat && !kamera.length && !galat" cols="12">
            <v-card class="kartu pa-8 text-center teks-redup">Belum ada kamera yang ditayangkan.</v-card>
          </v-col>
        </v-row>
      </section>

      <!-- Cara kerja -->
      <section class="seksi mt-12">
        <div class="kepala-seksi">
          <div>
            <h2 class="judul-seksi">Cara kerja</h2>
            <div class="teks-kecil teks-redup">Dari gambar CCTV sampai durasi lampu hijau</div>
          </div>
        </div>
        <v-card class="kartu langkah-wadah">
          <div v-for="(l, i) in LANGKAH" :key="l.judul" class="langkah">
            <div class="d-flex align-center ga-3 mb-3">
              <div class="ikon-langkah" :style="{ '--w': `var(--v-theme-${l.warna})` }"><v-icon :icon="l.ikon" :color="l.warna" size="22" /></div>
              <span class="nomor">Langkah {{ i + 1 }}</span>
            </div>
            <div class="font-weight-bold mb-1">{{ l.judul }}</div>
            <div v-if="l.teks" class="teks-redup teks-kecil" style="line-height:1.6">{{ l.teks }}</div>
            <div v-else class="teks-redup teks-kecil" style="line-height:1.6">
              Kepadatan per lajur dikelompokkan menjadi
              <b class="text-success">Lancar</b>, <b class="text-warning">Sedang</b>, atau <b class="text-error">Padat</b>.
            </div>
          </div>
        </v-card>
      </section>
    </main>

    <footer class="kaki mt-12">
      <div class="wadah d-flex flex-wrap justify-space-between ga-2 teks-redup teks-kecil">
        <span>Pantau Simpang · Prototipe lampu lalu lintas adaptif KELOMPOK-10</span>
        <span>Informasi bersifat hanya-baca untuk riset dan demonstrasi.</span>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.hero { display: grid; gap: 32px; grid-template-columns: minmax(0, 1fr); align-items: center; }
@media (min-width: 960px) { .hero { grid-template-columns: minmax(0, 7fr) minmax(0, 5fr); gap: 56px; } }
.judul-besar { margin-top: 0; }
@media (max-width: 599px) { .tombol-hero { flex: 1 1 100%; } }

.grid-kategori { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.tile-kategori { padding: 14px 12px; text-align: center; }
.baris-ringkas { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 11px 16px; }
.baris-ringkas + .baris-ringkas { border-top: 1px solid rgba(var(--v-theme-on-surface), 0.06); }

.seksi { scroll-margin-top: 84px; }
.kepala-seksi { display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; margin-bottom: 16px; }
.kepala-seksi h2 { margin: 0 0 2px; }

.langkah-wadah { display: grid; grid-template-columns: minmax(0, 1fr); }
@media (min-width: 960px) { .langkah-wadah { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
.langkah { padding: 22px 24px; }
.langkah + .langkah { border-top: 1px solid rgba(var(--v-theme-on-surface), 0.06); }
@media (min-width: 960px) {
  .langkah + .langkah { border-top: 0; border-left: 1px solid rgba(var(--v-theme-on-surface), 0.06); }
}
.ikon-langkah { width: 42px; height: 42px; border-radius: 12px; display: grid; place-items: center; background: rgba(var(--w), 0.12); }
.nomor { font-size: .7rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: rgba(var(--v-theme-on-surface), 0.5); }

.kaki { padding: 24px 0 32px; border-top: 1px solid rgba(var(--v-theme-on-surface), 0.06); }
</style>
