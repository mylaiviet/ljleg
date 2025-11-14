import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./vitest.setup.ts'],
    globals: true,
    css: true,
    // Use threads pool instead of forks for better jsdom stability
    pool: 'threads',
    // Ensure proper DOM environment for React 18+ testing
    environmentOptions: {
      jsdom: {
        resources: 'usable',
        // Pre-render with proper HTML structure for React 18 createRoot
        html: '<!DOCTYPE html><html><head></head><body></body></html>',
      },
    },
    // Increase test timeout for async operations
    testTimeout: 10000,
    hookTimeout: 10000,
  },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, '.'),
    },
  },
})

