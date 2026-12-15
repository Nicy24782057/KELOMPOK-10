<script setup>
import { useTheme } from 'vuetify'
import { ref } from 'vue'
import { ARSIP_UJI, DATA_MODE } from '../config'
import { skenario, setSkenario } from '../api/mock'

defineProps({ subjudul: { type: String, default: 'Lampu lalu lintas adaptif berbasis CCTV' } })
const theme = useTheme()
const sk = ref(skenario())
function pilihSkenario(s) {
  setSkenario(s)
  sk.value = s
  window.location.reload()
}
function gantiTema() {
  const baru = theme.global.current.value.dark ? 'siang' : 'malam'
  theme.change ? theme.change(baru) : (theme.global.name.value = baru)
  localStorage.setItem('tema', baru)
}
</script>

<template>
  <header class="bilah">
    <div class="wadah d-flex align-center ga-3 py-3">
      <router-link to="/" class="d-flex align-center ga-3 text-decoration-none merek">
        <div class="logo" aria-hidden="true">
          <span style="background:#ef4444" /><span style="background:#f59e0b" /><span style="background:#22c55e" />
        </div>
        <div>
          <div class="font-weight-bold text-no-wrap" style="font-size:1.05rem; letter-spacing:-0.01em">Pantau Simpang</div>
          <div class="teks-redup teks-kecil d-none d-sm-block">{{ subjudul }}</div>
        </div>
      </router-link>
      <v-menu v-if="DATA_MODE === 'mock'">
        <template #activator="{ props: p }">
          <v-chip v-bind="p" size="small" :color="sk === 'gangguan' ? 'warning' : 'secondary'" variant="tonal" class="ml-2 d-none d-md-flex">
            <v-icon start icon="mdi-flask-outline" /> Data contoh{{ sk === 'gangguan' ? ' · simulasi gangguan' : '' }}
            <v-icon end icon="mdi-chevron-down" />
          </v-chip>
        </template>
        <v-list density="compact">
          <v-list-subheader>Skenario data contoh</v-list-subheader>
          <v-list-item :active="sk === 'normal'" prepend-icon="mdi-check-circle-outline" title="Normal" @click="pilihSkenario('normal')" />
          <v-list-item :active="sk === 'gangguan'" prepend-icon="mdi-alert-outline" title="Simulasi gangguan"
                       subtitle="Snapshot terlambat, pengukuran gagal, durasi tertunda" @click="pilihSkenario('gangguan')" />
        </v-list>
      </v-menu>
      <v-chip v-else-if="ARSIP_UJI" size="small" color="secondary" variant="tonal" class="ml-2">
        <v-icon start icon="mdi-archive-outline" /> Arsip uji
      </v-chip>
      <v-spacer />
      <slot />
      <v-btn icon variant="text" size="small" :aria-label="'Ganti tema'" @click="gantiTema">
        <v-icon :icon="theme.global.current.value.dark ? 'mdi-weather-sunny' : 'mdi-weather-night'" />
      </v-btn>
    </div>
  </header>
</template>

<style scoped>
.bilah {
  position: sticky; top: 0; z-index: 10;
  background: rgba(var(--v-theme-background), 0.72);
  backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  border-bottom: 1px solid rgba(var(--v-theme-on-surface), 0.06);
}
.merek { color: inherit; }
.logo {
  width: 22px; height: 40px; border-radius: 11px; background: #111827;
  display: flex; flex-direction: column; justify-content: space-evenly; align-items: center;
  box-shadow: inset 0 0 0 1px rgba(255,255,255,.08);
}
.logo span { width: 10px; height: 10px; border-radius: 50%; box-shadow: 0 0 8px currentColor; }
</style>
