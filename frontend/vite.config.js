import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

// VITE_API_TARGET: alamat server Django saat mode "api" (dipakai proxy /api).
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const target = env.VITE_API_TARGET || 'http://127.0.0.1:8000'
  return {
    plugins: [vue()],
    optimizeDeps: { include: ['vue', 'vue-router', 'vuetify', 'vuetify/components', 'vuetify/directives'] },
    build: { chunkSizeWarningLimit: 1500 },
    server: {
      port: 5173,
      proxy: {
        // Proxy satu asal agar cookie sesi dan CSRF Django berfungsi.
        '/api': { target, changeOrigin: false },
      },
    },
  }
})
