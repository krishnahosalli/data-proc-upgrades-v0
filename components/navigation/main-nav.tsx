'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { useAuth } from '@/contexts/auth-context'
import { cn } from '@/lib/utils'
import { 
  LayoutDashboard, 
  Briefcase, 
  GitBranch, 
  BarChart3, 
  Users, 
  Settings, 
  Rocket, 
  CheckCircle, 
  TestTube, 
  Activity,
  Search,
  Database,
  Shield,
  Zap,
  Monitor
} from 'lucide-react'

interface NavigationItem {
  name: string
  href: string
  icon: any
  description: string
  roles?: string[] // if specified, only these roles can see this item
  permissions?: string[] // if specified, user needs one of these permissions
}

const navigation: NavigationItem[] = [
  {
    name: 'Dashboard',
    href: '/dashboard',
    icon: LayoutDashboard,
    description: 'Overview and metrics'
  },
  {
    name: 'Discovery',
    href: '/dashboard/discovery',
    icon: Search,
    description: 'Dataproc cluster discovery'
  },
  {
    name: 'Clusters',
    href: '/dashboard/clusters',
    icon: Database,
    description: 'Manage Dataproc clusters'
  },
  {
    name: 'Jobs',
    href: '/jobs',
    icon: Briefcase,
    description: 'Manage upgrade jobs'
  },
  {
    name: 'Approvals',
    href: '/dashboard/approvals',
    icon: CheckCircle,
    description: 'Pending approvals'
  },
  {
    name: 'Analytics',
    href: '/dashboard/analytics',
    icon: BarChart3,
    description: 'Usage analytics'
  },
  {
    name: 'Deployments',
    href: '/deployments',
    icon: Rocket,
    description: 'Production deployments'
  },
  {
    name: 'Staging',
    href: '/staging',
    icon: TestTube,
    description: 'Staging environments'
  },
  {
    name: 'Bulk Operations',
    href: '/jobs/bulk',
    icon: Activity,
    description: 'Bulk job operations',
    permissions: ['jobs:write']
  },
  {
    name: 'Admin Dashboard',
    href: '/dashboard/admin',
    icon: Shield,
    description: 'Administrative controls',
    roles: ['admin']
  },
  {
    name: 'Pipelines',
    href: '/dashboard/pipelines',
    icon: Activity,
    description: 'Upgrade pipeline management',
    permissions: ['admin.pipelines.view']
  },
  {
    name: 'System Monitor',
    href: '/dashboard/admin/system-health',
    icon: Monitor,
    description: 'System health monitoring',
    roles: ['admin']
  },
  {
    name: 'LLM Admin',
    href: '/admin/llm',
    icon: Zap,
    description: 'AI model management',
    roles: ['admin']
  }
]

export function MainNav() {
  const pathname = usePathname()
  const { user, isAdmin, hasPermission } = useAuth()

  // Filter navigation items based on user role and permissions
  const filteredNavigation = navigation.filter(item => {
    // If no role/permission restrictions, show to everyone
    if (!item.roles && !item.permissions) {
      return true
    }

    // Check role restrictions
    if (item.roles && !item.roles.includes(user?.role || '')) {
      return false
    }

    // Check permission restrictions
    if (item.permissions && !item.permissions.some(permission => hasPermission(permission))) {
      return false
    }

    return true
  })

  return (
    <nav className="space-y-1">
      {filteredNavigation.map((item) => {
        const isActive = pathname === item.href || pathname.startsWith(item.href + '/')
        const Icon = item.icon
        
        return (
          <Link
            key={item.name}
            href={item.href}
            className={cn(
              'group flex items-center px-2 py-2 text-sm font-medium rounded-md transition-colors',
              isActive
                ? 'bg-blue-100 text-blue-900'
                : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
            )}
          >
            <Icon
              className={cn(
                'mr-3 flex-shrink-0 h-5 w-5',
                isActive ? 'text-blue-500' : 'text-gray-400 group-hover:text-gray-500'
              )}
            />
            <div>
              <div>{item.name}</div>
              <div className="text-xs text-gray-500">{item.description}</div>
            </div>
            {item.roles?.includes('admin') && (
              <span className="ml-auto inline-flex items-center px-1.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                Admin
              </span>
            )}
          </Link>
        )
      })}
    </nav>
  )
}
