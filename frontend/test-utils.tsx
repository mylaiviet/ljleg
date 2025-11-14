import React from 'react'
import { render, RenderOptions } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

/**
 * Creates a QueryClient wrapper for testing
 */
function createTestWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  })
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  )
}

/**
 * Custom render function with QueryClientProvider wrapper
 *
 * React Testing Library 14+ handles React 18's createRoot automatically.
 * We just need to provide the QueryClient wrapper and ensure the DOM exists.
 */
function customRender(
  ui: React.ReactElement,
  options?: Omit<RenderOptions, 'wrapper'>
) {
  // CRITICAL: Ensure document.body exists BEFORE calling render
  // jsdom sometimes has timing issues where body is removed between tests
  if (typeof document !== 'undefined') {
    if (!document.documentElement) {
      const html = document.createElement('html')
      document.appendChild(html)
    }
    if (!document.body) {
      const body = document.createElement('body')
      document.documentElement.appendChild(body)
    }
    if (document.body && !document.body.parentElement) {
      document.documentElement.appendChild(document.body)
    }
  }

  // If options.container is provided, ensure it's attached to document.body
  if (options?.container && typeof document !== 'undefined') {
    if (!options.container.parentElement && document.body) {
      document.body.appendChild(options.container)
    }
  }

  // React Testing Library handles React 18 createRoot properly
  // We just need to wrap with QueryClientProvider
  return render(ui, {
    wrapper: createTestWrapper(),
    ...options,
  })
}

// Re-export everything from @testing-library/react
export * from '@testing-library/react'

// Override render with our custom version
export { customRender as render }

