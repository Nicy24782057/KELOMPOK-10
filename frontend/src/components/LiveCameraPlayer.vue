<script setup>
import { ref, watch } from 'vue'
import Hls from 'hls.js/light'

const props = defineProps({
  src: { type: String, required: true },
  label: { type: String, required: true },
})

const video = ref(null)
const percobaan = ref(0)
const memuat = ref(true)
const gagal = ref(false)

watch([video, () => props.src, percobaan], ([elemen, sumber], _, onCleanup) => {
  if (!elemen) return

  memuat.value = true
  gagal.value = false
  let pemutar
  function tanganiGalat() {
    memuat.value = false
    gagal.value = true
  }
  elemen.addEventListener('error', tanganiGalat)
  onCleanup(() => {
    elemen.removeEventListener('error', tanganiGalat)
    pemutar?.destroy()
    elemen.removeAttribute('src')
    elemen.load()
  })

  if (elemen.canPlayType('application/vnd.apple.mpegurl')) {
    elemen.src = sumber
  } else if (Hls.isSupported()) {
    pemutar = new Hls()
    pemutar.on(Hls.Events.ERROR, (_event, detail) => {
      if (detail.fatal) {
        pemutar.stopLoad()
        tanganiGalat()
      }
    })
    pemutar.loadSource(sumber)
    pemutar.attachMedia(elemen)
  } else {
    tanganiGalat()
  }
}, { flush: 'post' })
</script>

<template>
  <div class="media-16x9 live-player">
    <video ref="video" :aria-label="label" autoplay muted playsinline controls @loadeddata="memuat = false" />
    <div v-if="gagal" class="status-live" role="status">
      <span>Siaran CCTV belum bisa diputar.</span>
      <v-btn size="small" variant="tonal" color="white" @click="percobaan++">Coba lagi</v-btn>
    </div>
    <div v-else-if="memuat" class="status-live memuat" role="status">
      <v-progress-circular indeterminate size="24" width="2" />
      <span>Menyambungkan siaran CCTV</span>
    </div>
  </div>
</template>

<style scoped>
.live-player { background: #0b1220; }
.live-player video { display: block; width: 100%; height: 100%; object-fit: contain; }
.status-live {
  position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 10px; padding: 12px; color: #fff; text-align: center; background: rgba(11, 18, 32, .8);
}
.memuat { pointer-events: none; }
</style>
