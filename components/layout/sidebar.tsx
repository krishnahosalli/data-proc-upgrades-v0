'use client'

import { MainNav } from '@/components/navigation/main-nav'
import { UserNav } from '@/components/navigation/user-nav'
import { Logo } from '@/components/ui/logo'
import Link from 'next/link'
import { Zap } from 'lucide-react'

export function Sidebar({ user }) {
  return (
    <div className="flex flex-col h-full">
      {/* Logo */}
      <div className="flex items-center px-4 py-6">
        <Logo />
      </div>

      {/* Navigation */}
      <div className="flex-1 px-4 pb-4">
        <MainNav />
      </div>

      {/* User Navigation */}
      <div className="px-4 py-4 border-t">
        <UserNav />
      </div>

      {/* LLM Administration */}
      {user.role === 'admin' && (
        <Link
          href="/admin/llm"
          className="flex items-center space-x-2 px-3 py-2 rounded-md text-sm font-medium text-gray-300 hover:text-white hover:bg-gray-700"
        >
          <Zap className="w-4 h-4" />
          <span>LLM Admin</span>
        </Link>
      )}
    </div>
  )
}
