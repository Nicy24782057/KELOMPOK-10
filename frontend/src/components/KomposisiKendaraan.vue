<script setup>
import { KELAS, KELAS_IKON, KELAS_WARNA, angka } from '../utils/format'

defineProps({
  komposisi: { type: Array, required: true }, // [{ kelas, n, persen }]
  lengkap: { type: Boolean, default: false }, // tampilkan persentase per kelas
})
</script>

<template>
  <div class="komposisi">
    <div class="batang" role="img" :aria-label="komposisi.map((k) => `${KELAS[k.kelas] || k.kelas} ${k.n}`).join(', ')">
      <span v-for="k in komposisi" :key="k.kelas" :style="{ width: k.persen + '%', background: KELAS_WARNA[k.kelas] }" />
    </div>
    <div class="legenda" :class="{ lengkap }">
      <div v-for="k in komposisi" :key="k.kelas" class="item">
        <v-icon :icon="KELAS_IKON[k.kelas] || 'mdi-car'" size="16" :color="KELAS_WARNA[k.kelas]" />
        <span class="nama">{{ KELAS[k.kelas] || k.kelas }}</span>
        <span class="n">{{ angka(k.n) }}</span>
        <span v-if="lengkap" class="persen">{{ angka(k.persen) }}%</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.batang { display: flex; height: 6px; border-radius: 99px; overflow: hidden; gap: 2px; background: rgba(var(--v-theme-on-surface), 0.08); }
.batang span { min-width: 0; transition: width .4s; }
.legenda { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px 12px; margin-top: 10px; }
.legenda.lengkap { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px 16px; }
.item { display: flex; align-items: center; gap: 5px; min-width: 0; font-size: .8rem; }
.nama { color: rgba(var(--v-theme-on-surface), 0.62); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.n { font-weight: 700; font-variant-numeric: tabular-nums; margin-left: auto; }
.legenda:not(.lengkap) .n { margin-left: 1px; }
.legenda:not(.lengkap) .nama { overflow: visible; }
@media (max-width: 480px) {
  .legenda:not(.lengkap) { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 16px; }
  .legenda:not(.lengkap) .n { margin-left: auto; }
}
.persen { font-size: .72rem; min-width: 34px; text-align: right; color: rgba(var(--v-theme-on-surface), 0.55); font-variant-numeric: tabular-nums; }
</style>
