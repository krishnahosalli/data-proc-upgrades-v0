'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { 
  Database, 
  BarChart3, 
  Settings, 
  Activity, 
  Users, 
  Search,
  CheckCircle,
  GitBranch,
  Server,
  Shield,
  LogOut,
  Home
} from 'lucide-react'
import { useAuth } from '@/contexts/auth-context'

const navigation = [
  { name: 'Overview', href: '/dashboard', icon: Home },
  { name: 'Discovery', href: '/dashboard/discovery', icon: Search },
  { name: 'Jobs', href: '/dashboard/jobs', icon: Database },
  { name: 'Clusters', href: '/dashboard/clusters', icon: Server },
  { name: 'Approvals', href: '/dashboard/approvals', icon: CheckCircle },
  { name: 'Analytics', href: '/analytics', icon: BarChart3 },
  { name: 'Admin', href: '/dashboard/admin', icon: Settings },
]

export function Sidebar() {
  const pathname = usePathname()
  const { user, logout } = useAuth()

  return (
    <div className="flex flex-col w-64 bg-blue-600 shadow-xl">
      {/* Header */}
      <div className="flex items-center h-16 px-6 bg-blue-700">
        <Database className="h-8 w-8 text-white" />
        <div className="ml-3">
          <h1 className="text-white font-bold text-lg">DataProc</h1>
          <p className="text-blue-200 text-xs">Upgrade Platform</p>
        </div>
      </div>

      {/* User Info */}
      <div className="px-6 py-4 bg-blue-700/50 border-b border-blue-500">
        <div className="flex items-center">
          <div className="bg-blue-500 rounded-full p-2">
            <Users className="h-4 w-4 text-white" />
          </div>
          <div className="ml-3">
            <p className="text-white font-medium text-sm">
              {user?.username || 'User'}
            </p>
            <p className="text-blue-200 text-xs">{user?.email}</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-4 py-6 space-y-2">
        {navigation.map((item) => {
          const isActive = pathname === item.href || 
            (item.href !== '/dashboard' && pathname.startsWith(item.href))
          
          return (
            <Link
              key={item.name}
              href={item.href}
              className={cn(
                'flex items-center px-3 py-2 rounded-lg text-sm font-medium transition-colors group',
                isActive
                  ? 'bg-blue-700 text-white shadow-md'
                  : 'text-blue-100 hover:bg-blue-700/50 hover:text-white'
              )}
            >
              <item.icon 
                className={cn(
                  'mr-3 h-5 w-5',
                  isActive ? 'text-white' : 'text-blue-200 group-hover:text-white'
                )} 
              />
              {item.name}
            </Link>
          )
        })}
      </nav>

      {/* Footer */}
      <div className="px-4 py-4 border-t border-blue-500">
        <Button
          onClick={logout}
          variant="ghost"
          className="w-full justify-start text-blue-100 hover:bg-blue-700/50 hover:text-white"
        >
          <LogOut className="mr-3 h-4 w-4" />
          Sign Out
        </Button>
      </div>
    </div>
  )
}