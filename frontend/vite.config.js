import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig(({ command, mode }) => {
  // A production build without an API address would silently call 127.0.0.1 from
  // visitors' browsers. Fail the build instead (frontend/.env.production sets it).
  const env = loadEnv(mode, process.cwd(), 'VITE_')
  if (command === 'build' && mode === 'production' && !env.VITE_API_URL) {
    throw new Error('VITE_API_URL is not set for the production build (see frontend/.env.production)')
  }

  return {
    plugins: [react()],
    // Fixed port: the backend only accepts requests from this origin. strictPort makes
    // a port conflict fail loudly instead of silently moving to 5174.
    server: { port: 5173, strictPort: true },
  }
})
