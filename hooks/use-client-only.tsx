'use client'

import { useEffect, useState } from 'react'

/**
 * Custom hook to detect when component has mounted on client-side
 * Useful for preventing hydration mismatches
 */
export function useClientOnly() {
  const [hasMounted, setHasMounted] = useState(false)

  useEffect(() => {
    setHasMounted(true)
  }, [])

  return hasMounted
}

/**
 * Component wrapper to only render children on client-side
 * Useful for components that use browser-only APIs
 */
interface ClientOnlyProps {
  children: React.ReactNode
  fallback?: React.ReactNode
}

export function ClientOnly({ children, fallback = null }: ClientOnlyProps) {
  const hasMounted = useClientOnly()

  if (!hasMounted) {
    return <>{fallback}</>
  }

  return <>{children}</>
}
