import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Proxy API calls to the FastAPI backend so there are no CORS issues in dev.
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
