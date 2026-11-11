import { fileURLToPath, URL } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

/* Logic tests run in `node`. A file that renders a component asks for a DOM itself (`// @vitest-environment happy-dom`). */
export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  test: { globals: true, environment: 'node', include: ['src/**/*.test.{ts,tsx}'] }
})
