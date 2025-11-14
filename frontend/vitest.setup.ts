import '@testing-library/jest-dom'
import { expect, afterEach, beforeEach, vi } from 'vitest'
import { cleanup } from '@testing-library/react'
import React from 'react'

// Set environment variable for tests: use real API path (mocked by Vitest)
// This ensures hooks call fetchApi instead of returning inline mocks
process.env.NEXT_PUBLIC_USE_MOCK_DATA = 'false'

// Mock DocumentUpload component globally to avoid react-dropzone issues in tests
vi.mock('./components/upload/document-upload', () => ({
  DocumentUpload: () => React.createElement('div', { 'data-testid': 'document-upload' }, 'Document Upload Mock'),
}))

// Polyfills - set up once
if (typeof global.ResizeObserver === 'undefined') {
  global.ResizeObserver = class ResizeObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
  }
}

if (typeof global.IntersectionObserver === 'undefined') {
  global.IntersectionObserver = class IntersectionObserver {
    constructor() {}
    observe() {}
    unobserve() {}
    disconnect() {}
    takeRecords() { return [] }
  } as any
}

if (typeof window !== 'undefined' && !window.matchMedia) {
  Object.defineProperty(window, 'matchMedia', {
    writable: true,
    value: (query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: () => {},
      removeListener: () => {},
      addEventListener: () => {},
      removeEventListener: () => {},
      dispatchEvent: () => true,
    }),
  })
}

// Provide URL.createObjectURL / revokeObjectURL for components using file APIs
const urlPolyfill = globalThis.URL ?? ({} as URL)
if (typeof urlPolyfill.createObjectURL !== 'function') {
  urlPolyfill.createObjectURL = vi.fn(() => 'mock-object-url')
}
if (typeof urlPolyfill.revokeObjectURL !== 'function') {
  urlPolyfill.revokeObjectURL = vi.fn()
}
globalThis.URL = urlPolyfill

// Ensure DOM structure is properly set up BEFORE EACH test
// This is critical for React 18 createRoot to work properly
beforeEach(() => {
  // Ensure document structure exists for React 18 createRoot
  // This fixes the "Target container is not a DOM element" error
  if (typeof document !== 'undefined') {
    // Ensure documentElement exists
    if (!document.documentElement) {
      const html = document.createElement('html')
      document.appendChild(html)
    }
    // Ensure body exists and is attached
    if (!document.body) {
      const body = document.createElement('body')
      document.documentElement.appendChild(body)
    }
    // Double-check body is properly attached
    if (document.body && !document.body.parentElement) {
      document.documentElement.appendChild(document.body)
    }
  }
})

// Cleanup after each test
afterEach(() => {
  cleanup()
})

