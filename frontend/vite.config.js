import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Fixed port: the backend only accepts requests from this origin. strictPort makes
  // a port conflict fail loudly instead of silently moving to 5174.
  server: { port: 5173, strictPort: true },
})
