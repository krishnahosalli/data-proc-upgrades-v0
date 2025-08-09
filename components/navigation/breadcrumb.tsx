'use client'

'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { ChevronRight, Home } from 'lucide-react'
import { Fragment } from 'react'

interface BreadcrumbItem {
  label: string
  href?: string
}

export function Breadcrumb() {
  const pathname = usePathname()
  
  const generateBreadcrumbs = (): BreadcrumbItem[] => {
    const segments = pathname.split('/').filter(Boolean)
    const breadcrumbs: BreadcrumbItem[] = [{ label: 'Home', href: '/dashboard' }]
    
    let currentPath = ''
    
    segments.forEach((segment, index) => {
      currentPath += `/${segment}`
      
      // Generate human-readable labels
      let label = segment
      if (segment === 'jobs') label = 'Jobs'
      else if (segment === 'analytics') label = 'Analytics'
      else if (segment === 'deployments') label = 'Deployments'
      else if (segment === 'approvals') label = 'Approvals'
      else if (segment === 'staging') label = 'Staging'
      else if (segment === 'bulk') label = 'Bulk Operations'
      else if (segment === 'runs') label = 'Runs'
      else if (segment === 'execute') label = 'Execute'
      else if (segment === 'deploy') label = 'Deploy'
      else if (segment === 'validate') label = 'Validate'
      else if (segment === 'reports') label = 'Reports'
      else if (segment === 'pull-requests') label = 'Pull Requests'
      else if (segment === 'create-pr') label = 'Create PR'
      else if (segment === 'validation-results') label = 'Validation Results'
      else if (segment.length > 10) label = `${segment.substring(0, 8)}...` // Truncate long IDs
      
      // Don't make the last segment clickable
      const href = index === segments.length - 1 ? undefined : currentPath
      
      breadcrumbs.push({ label, href })
    })
    
    return breadcrumbs
  }

  const breadcrumbs = generateBreadcrumbs()

  return (
    <nav className="flex items-center space-x-2 text-sm text-gray-500 mb-4">
      {breadcrumbs.map((item, index) => (
        <Fragment key={index}>
          {index > 0 && <ChevronRight className="h-4 w-4" />}
          {item.href ? (
            <Link
              href={item.href}
              className="hover:text-gray-700 transition-colors"
            >
              {index === 0 ? (
                <Home className="h-4 w-4" />
              ) : (
                item.label
              )}
            </Link>
          ) : (
            <span className="text-gray-900 font-medium">
              {index === 0 ? (
                <Home className="h-4 w-4" />
              ) : (
                item.label
              )}
            </span>
          )}
        </Fragment>
      ))}
    </nav>
  )
}
