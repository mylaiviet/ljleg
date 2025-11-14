"use client"

import { useEffect } from "react"

/**
 * Browser polyfills for Edge browser compatibility.
 *
 * Loads ResizeObserver and IntersectionObserver polyfills when APIs are missing.
 * Only loads in browsers that don't have native support.
 *
 * These APIs are required by Radix UI components (Dialog, Select, Tabs, etc.)
 * and must be available before components render.
 */
export function BrowserPolyfills() {
  useEffect(() => {
    // Only run in browser environment
    if (typeof window === "undefined") return

    // Polyfill ResizeObserver if missing
    if (typeof window.ResizeObserver === "undefined") {
      import("@juggle/resize-observer").then((module) => {
        window.ResizeObserver = module.ResizeObserver
      })
    }

    // Polyfill IntersectionObserver if missing
    // Note: intersection-observer polyfills automatically on import
    // It's deprecated but still needed for legacy Edge browsers
    if (typeof window.IntersectionObserver === "undefined") {
      // Import the polyfill - it automatically patches window.IntersectionObserver
      // @ts-ignore - intersection-observer doesn't have types, but it polyfills automatically
      import("intersection-observer").catch(() => {
        // If import fails, provide a minimal fallback polyfill
        window.IntersectionObserver = class IntersectionObserver {
          constructor() {}
          observe() {}
          unobserve() {}
          disconnect() {}
          takeRecords() {
            return []
          }
        } as any
      })
    }
  }, [])

  // This component doesn't render anything
  return null
}

