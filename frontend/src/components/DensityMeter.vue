<script setup>
import { computed } from 'vue'
const props = defineProps({ kategori: { type: String, default: null } })
const tingkat = computed(() => ({ singkat: 1, rendah: 1, sedang: 2, tinggi: 3 })[props.kategori] || 0)
const warna = ['#22c55e', '#f59e0b', '#ef4444']
const warnaAktif = computed(() => props.kategori === 'singkat' ? '#38bdf8' : warna[tingkat.value - 1])
</script>

<template>
  <div class="meter" :aria-label="kategori === 'singkat' ? 'Antrean singkat' : `Tingkat kepadatan ${tingkat} dari 3`">
    <span v-for="i in 3" :key="i" :style="{ background: i <= tingkat ? warnaAktif : undefined }" :class="{ nyala: i <= tingkat }" />
  </div>
</template>

<style scoped>
.meter { display: flex; gap: 4px; }
.meter span { flex: 1; height: 6px; border-radius: 99px; background: rgba(var(--v-theme-on-surface), 0.1); transition: background .4s; }
.meter span.nyala { box-shadow: 0 0 10px currentColor; }
.v-theme--siang .meter span.nyala { box-shadow: none; }
</style>
