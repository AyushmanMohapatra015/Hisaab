import { resolve } from 'path'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'

const backendUrl = process.env.HISAAB_BACKEND_URL || 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react(), VitePWA({
    registerType: 'autoUpdate',
    injectRegister: false,
    scope: '/app/',
    manifest: {
      name: 'हिसाब · Hisaab', short_name: 'हिसाब', lang: 'hi',
      start_url: '/app/',
      scope: '/app/',
      display: 'standalone',
      background_color: '#f5f2eb', theme_color: '#122c4d',
      icons: [{ src: '/icon.svg', sizes: 'any', type: 'image/svg+xml', purpose: 'any' }],
    },
    workbox: {
      globPatterns: ['**/*.{js,css,html,svg,woff2}'],
      navigateFallback: '/app/index.html',
      navigateFallbackDenylist: [/^\/api\//, /^\/media\//, /^\/(?:index\.html)?$/],
      runtimeCaching: [],
    },
  })],
  build: {
    target: 'chrome100',
    rollupOptions: {
      input: {
        main: resolve(__dirname, 'index.html'),
        app: resolve(__dirname, 'app/index.html'),
      },
    },
  },
  server: {
    port: 5173,
    proxy: { '/api': backendUrl, '/media': backendUrl },
  },
})
