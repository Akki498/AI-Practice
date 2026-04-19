import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // Dev only — proxy /api to local FastAPI
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
