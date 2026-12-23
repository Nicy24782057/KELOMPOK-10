<script setup>
import { ref, watch, onBeforeUnmount } from 'vue'
import { durasi } from '../utils/format'

const props = defineProps({
  modeCctv: { type: Boolean, default: false },
  src: { type: String, default: null },
  otomatis: { type: Boolean, default: false }, // putar otomatis (tanpa suara) dan berulang
  ringkas: { type: Boolean, default: false },  // kontrol ringkas untuk kartu kecil
})
const video = ref(null)
const wadah = ref(null)
const main = ref(false)
const posisi = ref(0)
const panjang = ref(0)
const geser = ref(false)
const bisu = ref(props.otomatis)
const laju = ref(1)
const galat = ref(false)
const memuat = ref(false)

watch(() => props.src, () => {
  main.value = false; posisi.value = 0; panjang.value = 0; galat.value = false; memuat.value = !!props.src
})

function toggle() {
  const v = video.value
  if (!v || galat.value) return
  v.paused ? v.play().catch(() => (galat.value = true)) : v.pause()
}
function lompat(dt) {
  const v = video.value
  if (v) v.currentTime = Math.min(Math.max(0, v.currentTime + dt), panjang.value || 0)
}
function keGeser(nilai) { if (video.value) video.value.currentTime = nilai }
function setLaju(l) { laju.value = l; if (video.value) video.value.playbackRate = l }
function layarPenuh() {
  const el = wadah.value
  if (!el) return
  document.fullscreenElement ? document.exitFullscreen() : el.requestFullscreen?.()
}
function onKey(e) {
  if (props.modeCctv) return
  if (e.target.closest('input, textarea')) return
  if (e.code === 'Space') { e.preventDefault(); toggle() }
  if (e.code === 'ArrowRight') lompat(5)
  if (e.code === 'ArrowLeft') lompat(-5)
}
onBeforeUnmount(() => video.value?.pause())
</script>

<template>
  <div ref="wadah" class="pemutar" tabindex="0" @keydown="onKey">
    <div class="media-16x9 layar" @click="(!modeCctv || !main) && toggle()">
      <video v-if="src" ref="video" :src="src" preload="metadata" playsinline :muted="bisu" :autoplay="otomatis" :loop="otomatis"
             @loadedmetadata="panjang = $event.target.duration; memuat = false"
             @timeupdate="!geser && (posisi = $event.target.currentTime)"
             @play="main = true" @pause="main = false" @ended="main = false"
             @waiting="memuat = true" @playing="memuat = false"
             @error="galat = true; memuat = false" />
      <div v-if="!src" class="tengah"><slot name="kosong"><v-icon icon="mdi-movie-off-outline" size="40" class="mb-2" /><div>Rekaman tidak tersedia</div></slot></div>
      <div v-else-if="galat" class="tengah"><v-icon icon="mdi-movie-off-outline" size="44" class="mb-2" color="error" /><div class="font-weight-bold">Rekaman tidak tersedia</div><div class="teks-kecil">Berkas tidak ditemukan atau formatnya tidak didukung browser.</div></div>
      <div v-else-if="memuat" class="tengah transparan"><v-progress-circular indeterminate /></div>
      <transition name="fade">
        <div v-if="src && !main && !galat && !memuat" class="tengah transparan">
          <div class="tombol-besar"><v-icon icon="mdi-play" size="40" /></div>
        </div>
      </transition>
      <slot />
    </div>

    <div v-if="!modeCctv" class="kontrol">
      <v-btn icon size="small" variant="text" :disabled="!src || galat" :aria-label="main ? 'Jeda' : 'Putar'" @click="toggle">
        <v-icon :icon="main ? 'mdi-pause' : 'mdi-play'" />
      </v-btn>
      <v-btn v-if="!ringkas" icon size="small" variant="text" :disabled="!src || galat" aria-label="Mundur 10 detik" @click="lompat(-10)"><v-icon icon="mdi-rewind-10" /></v-btn>
      <v-btn v-if="!ringkas" icon size="small" variant="text" :disabled="!src || galat" aria-label="Maju 10 detik" @click="lompat(10)"><v-icon icon="mdi-fast-forward-10" /></v-btn>
      <span class="waktu">{{ durasi(posisi) }}</span>
      <v-slider v-model="posisi" :max="panjang || 1" :step="0.1" hide-details color="primary" track-color="grey" thumb-size="12"
                :disabled="!src || galat || !panjang" class="mx-2 flex-grow-1"
                @start="geser = true" @end="(v) => { geser = false; keGeser(v) }" @update:model-value="(v) => geser && keGeser(v)" />
      <span v-if="!ringkas" class="waktu">{{ durasi(panjang) }}</span>
      <v-menu v-if="!ringkas" location="top">
        <template #activator="{ props: p }">
          <v-btn v-bind="p" size="small" variant="text" :disabled="!src">{{ laju }}×</v-btn>
        </template>
        <v-list density="compact">
          <v-list-item v-for="l in [0.5, 1, 1.5, 2]" :key="l" :active="l === laju" @click="setLaju(l)">{{ l }}×</v-list-item>
        </v-list>
      </v-menu>
      <v-btn icon size="small" variant="text" :disabled="!src" aria-label="Suara" @click="bisu = !bisu">
        <v-icon :icon="bisu ? 'mdi-volume-off' : 'mdi-volume-high'" />
      </v-btn>
      <v-btn icon size="small" variant="text" :disabled="!src" aria-label="Layar penuh" @click="layarPenuh"><v-icon icon="mdi-fullscreen" /></v-btn>
    </div>
  </div>
</template>

<style scoped>
.pemutar { outline: none; }
.pemutar:fullscreen { background: #000; display: flex; flex-direction: column; justify-content: center; }
.pemutar:fullscreen .layar { border-radius: 0; }
.layar { cursor: pointer; }
.layar video { object-fit: contain; background: #000; }
.tengah {
  position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
  color: rgba(255,255,255,.7); background: #0b1220;
}
.tengah.transparan { background: rgba(0,0,0,.25); }
.v-theme--siang .tengah:not(.transparan) {
  color: rgba(15, 23, 42, .55);
  background: repeating-linear-gradient(135deg, #e8edf4 0 14px, #eef2f7 14px 28px);
}
.tombol-besar {
  width: 76px; height: 76px; border-radius: 50%; display: grid; place-items: center; color: #fff;
  background: rgba(56, 189, 248, .85); box-shadow: 0 10px 40px rgba(56,189,248,.45);
}
.kontrol {
  display: flex; min-width: 0; align-items: center; gap: 2px; margin-top: 10px; padding: 4px 6px;
  border-radius: 14px; background: rgba(var(--v-theme-on-surface), 0.05);
}
.waktu { font-variant-numeric: tabular-nums; font-size: .8rem; min-width: 38px; text-align: center; opacity: .8; }
.fade-enter-active, .fade-leave-active { transition: opacity .2s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
