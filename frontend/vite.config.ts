/// <reference types="vitest/config" />
import { fileURLToPath, URL } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  server: {
    host: true, // reachable from a phone on the LAN for QR tests
    proxy: { '/api': 'http://127.0.0.1:8000' }, // FastAPI on the host (dev only)
  },
  test: { environment: 'jsdom', include: ['tests/unit/**/*.spec.ts'] },
})
