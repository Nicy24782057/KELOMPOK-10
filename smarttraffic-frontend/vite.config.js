import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const { DELTA_API_PROXY_TARGET } = loadEnv(mode, '.', 'DELTA_')
  return {
    devtools: {
      apply: 'serve',
    },

    plugins: [react()],

    server: {
      proxy: {
        '/api': {
          target: DELTA_API_PROXY_TARGET || 'https://smarttrafficiot.my.id',
          changeOrigin: true,
          secure: true,
        },
      },
    },
  }
})
