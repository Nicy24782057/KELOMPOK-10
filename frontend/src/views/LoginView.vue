<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppBar from '../components/AppBar.vue'
import { api, DATA_MODE } from '../api'
import { AKUN_DEMO, AKUN_TANPA_IZIN } from '../api/mock'
import { pesanGalat } from '../utils/format'

const route = useRoute()
const router = useRouter()
const username = ref('')
const password = ref('')
const lihat = ref(false)
const memuat = ref(false)
const galat = ref(null)
const capsLock = ref(false)

const FITUR = [
  { i: 'mdi-play-box-multiple-outline', t: 'Pemutar rekaman CCTV', d: 'Jika tersedia, rekaman tiap kamera langsung berputar, bisa dijeda dan digeser.' },
  { i: 'mdi-image-filter-center-focus', t: 'Frame deteksi YOLO', d: 'Frame yang dipakai untuk menghitung kendaraan di ROI.' },
  { i: 'mdi-timer-cog-outline', t: 'Rencana durasi hijau', d: 'Kategori, kerapatan, dan durasi yang dikirim ke pengendali.' },
]
const AKUN_UJI = [
  { ...AKUN_DEMO, peran: 'Petugas', ket: 'Akses penuh', ikon: 'mdi-account-check-outline', warna: 'success' },
  { ...AKUN_TANPA_IZIN, peran: 'Tamu', ket: 'Uji penolakan akses', ikon: 'mdi-account-cancel-outline', warna: 'warning' },
]

async function kirim() {
  if (!username.value || !password.value) {
    galat.value = 'Isi nama pengguna dan kata sandi.'
    return
  }
  memuat.value = true
  galat.value = null
  try {
    const hasil = await api.masuk(username.value.trim(), password.value)
    if (!hasil.petugas) {
      await api.keluar().catch(() => {})
      galat.value = 'Akun ini belum memiliki akses ke Ruang Pemantauan.'
      return
    }
    const lanjut = typeof route.query.lanjut === 'string' && route.query.lanjut.startsWith('/') ? route.query.lanjut : '/pemantauan'
    router.replace(lanjut)
  } catch (e) {
    galat.value = pesanGalat(e)
  } finally {
    memuat.value = false
  }
}
function pakaiAkun(a) {
  username.value = a.username
  password.value = a.password
  galat.value = null
}
function cekCaps(e) {
  if (e.getModifierState) capsLock.value = e.getModifierState('CapsLock')
}
</script>

<template>
  <div class="halaman">
    <AppBar subjudul="Masuk petugas">
      <v-btn to="/" variant="text" prepend-icon="mdi-arrow-left" class="d-none d-sm-flex">Halaman utama</v-btn>
      <v-btn to="/" variant="text" icon="mdi-arrow-left" size="small" aria-label="Halaman utama" class="d-sm-none" />
    </AppBar>

    <main class="wadah isi">
      <div class="tata">
        <!-- Kiri: penjelasan (desktop) -->
        <section class="d-none d-md-block">
          <v-chip color="primary" variant="tonal" size="small" class="mb-5"><v-icon start icon="mdi-shield-lock-outline" /> Akses terbatas</v-chip>
          <h1 class="judul-besar mb-4">Ruang <span class="gradien-teks">Pemantauan</span></h1>
          <p class="teks-redup mb-8" style="line-height:1.7; max-width: 460px">
            Pantau video CCTV setiap simpang bersama frame deteksi, jumlah kendaraan, kerapatan, dan durasi hijau dalam satu layar.
          </p>
          <div class="daftar-fitur">
            <div v-for="f in FITUR" :key="f.t" class="fitur">
              <div class="ikon-fitur"><v-icon :icon="f.i" color="primary" size="22" /></div>
              <div>
                <div class="font-weight-bold">{{ f.t }}</div>
                <div class="teks-redup teks-kecil">{{ f.d }}</div>
              </div>
            </div>
          </div>
        </section>

        <!-- Kanan: formulir -->
        <section>
          <v-card class="kartu kartu-masuk">
            <div class="d-flex align-center ga-4 mb-6">
              <div class="ikon-kunci"><v-icon icon="mdi-shield-account-outline" size="26" color="white" /></div>
              <div>
                <h2 class="judul-kartu">Masuk</h2>
                <div class="teks-redup teks-kecil">Gunakan akun petugas yang telah diberikan kepada Anda.</div>
              </div>
            </div>

            <v-form class="d-flex flex-column ga-4" @submit.prevent="kirim">
              <div>
                <label for="nama-pengguna" class="label-kolom">Nama pengguna</label>
                <v-text-field id="nama-pengguna" v-model="username" placeholder="mis. petugas_uji" prepend-inner-icon="mdi-account-outline"
                              autocomplete="username" autofocus color="primary" hide-details @update:model-value="galat = null" />
              </div>
              <div>
                <label for="kata-sandi" class="label-kolom">Kata sandi</label>
                <v-text-field id="kata-sandi" v-model="password" :type="lihat ? 'text' : 'password'" placeholder="Masukkan kata sandi"
                              prepend-inner-icon="mdi-lock-outline" autocomplete="current-password" color="primary" hide-details
                              @update:model-value="galat = null" @keyup="cekCaps" @keydown="cekCaps">
                  <template #append-inner>
                    <v-btn :icon="lihat ? 'mdi-eye-off-outline' : 'mdi-eye-outline'" variant="text" size="small" density="comfortable"
                           :aria-label="lihat ? 'Sembunyikan kata sandi' : 'Tampilkan kata sandi'" @click="lihat = !lihat" />
                  </template>
                </v-text-field>
                <div v-if="capsLock" class="teks-kecil text-warning mt-2 d-flex align-center ga-1">
                  <v-icon icon="mdi-keyboard-caps" size="16" /> Caps Lock aktif
                </div>
              </div>

              <v-expand-transition>
                <div v-if="galat">
                  <v-alert type="error" variant="tonal" density="compact" rounded="lg" :text="galat" />
                </div>
              </v-expand-transition>

              <v-btn type="submit" color="primary" variant="flat" size="large" block :loading="memuat" append-icon="mdi-arrow-right" class="mt-1">
                Masuk
              </v-btn>
            </v-form>

            <!-- Akun uji (mode data contoh) -->
            <div v-if="DATA_MODE === 'mock'" class="akun-uji mt-6">
              <div class="d-flex align-center ga-2 mb-3">
                <v-icon icon="mdi-flask-outline" size="16" color="secondary" />
                <span class="label-mini">Akun uji · mode data contoh</span>
              </div>
              <button v-for="a in AKUN_UJI" :key="a.username" type="button" class="baris-akun" @click="pakaiAkun(a)">
                <v-icon :icon="a.ikon" :color="a.warna" size="20" />
                <span class="flex-grow-1 text-left" style="min-width:0">
                  <span class="d-block font-weight-bold teks-kecil">{{ a.peran }} <span class="teks-redup font-weight-regular">· {{ a.ket }}</span></span>
                  <span class="d-block mono teks-redup kredensial"><span class="mono">{{ a.username }}</span> / <span class="mono">{{ a.password }}</span></span>
                </span>
                <span class="pakai d-none d-sm-inline">{{ username === a.username ? 'Terisi' : 'Gunakan' }}</span>
                <v-icon class="d-sm-none" :icon="username === a.username ? 'mdi-check' : 'mdi-chevron-right'" size="18" color="primary" />
              </button>
            </div>

            <v-divider class="my-6" />
            <div class="d-flex align-center justify-center ga-1 teks-kecil teks-redup flex-wrap text-center">
              Halaman utama tetap dapat dilihat tanpa masuk.
              <router-link to="/" class="tautan">Buka halaman utama</router-link>
            </div>
          </v-card>
        </section>
      </div>
    </main>
  </div>
</template>

<style scoped>
.halaman { min-height: 100vh; display: flex; flex-direction: column; }
.isi { flex: 1; display: flex; align-items: center; padding-top: 40px; padding-bottom: 56px; }
.tata { width: 100%; display: grid; grid-template-columns: minmax(0, 1fr); justify-items: center; }
.tata > section { width: 100%; max-width: 460px; }
@media (min-width: 960px) {
  .tata { grid-template-columns: minmax(0, 1fr) 440px; gap: 72px; align-items: center; justify-items: stretch; }
  .tata > section { max-width: none; }
}

.daftar-fitur { display: flex; flex-direction: column; gap: 4px; max-width: 460px; }
.fitur { display: flex; align-items: center; gap: 16px; padding: 12px 0; }
.fitur + .fitur { border-top: 1px solid rgba(var(--v-theme-on-surface), 0.06); }
.ikon-fitur {
  width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center; flex-shrink: 0;
  background: rgba(var(--v-theme-primary), 0.12);
}

.kartu-masuk { padding: 24px 20px; }
@media (max-width: 599px) {
  .akun-uji { padding: 12px 8px; }
  .akun-uji .label-mini { padding-left: 4px; }
  .baris-akun { padding: 8px; gap: 10px; }
}
@media (min-width: 600px) { .kartu-masuk { padding: 36px; } }
.ikon-kunci {
  width: 52px; height: 52px; border-radius: 16px; display: grid; place-items: center; flex-shrink: 0;
  background: linear-gradient(135deg, rgb(var(--v-theme-primary)), rgb(var(--v-theme-secondary)));
  box-shadow: 0 8px 24px rgba(var(--v-theme-primary), 0.3);
}
.judul-kartu { margin: 0 0 2px; font-size: 1.5rem; font-weight: 800; line-height: 1.2; letter-spacing: -0.01em; }
.kredensial { word-break: normal; margin-top: 1px; }
.kredensial > span { white-space: nowrap; }
.judul-besar { margin-top: 0; }
.label-kolom { display: block; font-size: .82rem; font-weight: 600; margin-bottom: 6px; }

.akun-uji {
  border-radius: 14px; padding: 14px;
  background: rgba(var(--v-theme-secondary), 0.06);
  border: 1px dashed rgba(var(--v-theme-secondary), 0.35);
}
.baris-akun {
  width: 100%; display: flex; align-items: center; gap: 12px; padding: 10px 12px; border-radius: 10px;
  border: 0; background: transparent; color: inherit; cursor: pointer; transition: background .15s;
}
.baris-akun + .baris-akun { margin-top: 2px; }
.baris-akun:hover { background: rgba(var(--v-theme-on-surface), 0.05); }
.baris-akun:focus-visible { outline: 2px solid rgb(var(--v-theme-primary)); outline-offset: 1px; }
.pakai { font-size: .75rem; font-weight: 700; color: rgb(var(--v-theme-primary)); flex-shrink: 0; }
.tautan { color: rgb(var(--v-theme-primary)); font-weight: 600; text-decoration: none; }
.tautan:hover { text-decoration: underline; }
</style>
