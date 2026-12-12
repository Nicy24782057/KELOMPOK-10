<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  src: { type: String, default: null },
  alt: { type: String, default: '' },
  kosong: { type: String, default: 'Gambar tidak tersedia' },
  pas: { type: Boolean, default: false },
})
const galat = ref(false)
const muat = ref(true)
watch(() => props.src, () => { galat.value = false; muat.value = true })
</script>

<template>
  <div class="media-16x9" :class="{ pas }">
    <img v-if="src && !galat" :src="src" :alt="alt" loading="lazy" @load="muat = false" @error="galat = true; muat = false" />
    <div v-if="!src || galat" class="kosong">
      <v-icon icon="mdi-image-off-outline" size="40" class="mb-2" />
      <div class="teks-kecil">{{ kosong }}</div>
    </div>
    <div v-else-if="muat" class="kosong"><v-progress-circular indeterminate size="28" width="3" /></div>
    <slot />
  </div>
</template>

<style scoped>
.kosong {
  position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
  color: rgba(255,255,255,.55);
  background: repeating-linear-gradient(135deg, #0b1220 0 14px, #0e1729 14px 28px);
}
.v-theme--siang .kosong {
  color: rgba(15, 23, 42, .5);
  background: repeating-linear-gradient(135deg, #e8edf4 0 14px, #eef2f7 14px 28px);
}
</style>
