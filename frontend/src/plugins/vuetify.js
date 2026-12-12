import 'vuetify/styles'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import * as directives from 'vuetify/directives'

const simpan = typeof localStorage !== 'undefined' ? localStorage.getItem('tema') : null

export default createVuetify({
  components,
  directives,
  theme: {
    defaultTheme: simpan || 'malam',
    themes: {
      malam: {
        dark: true,
        colors: {
          background: '#070b14',
          surface: '#0f1626',
          'surface-variant': '#1a2336',
          primary: '#38bdf8',
          secondary: '#a78bfa',
          success: '#22c55e',
          warning: '#f59e0b',
          error: '#ef4444',
          info: '#38bdf8',
          netral: '#94a3b8',
        },
      },
      siang: {
        dark: false,
        colors: {
          // Warna sedikit lebih gelap dari mode malam agar teks dan chip tonal
          // tetap terbaca (kontras >= 4.5:1) di atas latar putih.
          background: '#f3f6fb',
          surface: '#ffffff',
          'surface-variant': '#e8edf5',
          'on-background': '#0f172a',
          'on-surface': '#0f172a',
          primary: '#0369a1',
          secondary: '#6d28d9',
          success: '#15803d',
          warning: '#b45309',
          error: '#dc2626',
          info: '#0369a1',
          netral: '#475569',
        },
      },
    },
  },
  defaults: {
    VBtn: { rounded: 'lg', style: 'text-transform:none; letter-spacing:0; font-weight:600' },
    VCard: { rounded: 'xl', elevation: 0 },
    VChip: { rounded: 'lg' },
    VTextField: { variant: 'outlined', density: 'comfortable', rounded: 'lg' },
  },
})
