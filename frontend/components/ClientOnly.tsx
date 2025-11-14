"use client"

import React, { useEffect, useState } from "react"

/**
 * ClientOnly component wrapper.
 *
 * Prevents hydration mismatches by only rendering children after client-side mount.
 * Use this component to wrap any content that:
 * - Uses browser-only APIs (window, localStorage, document, etc.)
 * - Depends on client-side state that differs from server
 * - Uses Date.now() or other time-dependent values
 * - Accesses session storage or other browser-only features
 *
 * @param {Object} props - Component props
 * @param {React.ReactNode} props.children - Content to render only on client side
 * @returns {React.ReactNode} null during SSR, children after hydration
 *
 * @example
 * ```tsx
 * <ClientOnly>
 *   <ComponentThatUsesWindow />
 * </ClientOnly>
 * ```
 */
export default function ClientOnly({ children }: { children: React.ReactNode }) {
  const [isClient, setIsClient] = useState(false)

  useEffect(() => {
    setIsClient(true)
  }, [])

  if (!isClient) return null

  return <>{children}</>
}

