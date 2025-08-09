'use client'

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import { apiClient } from '@/lib/api-client'
import { useRouter } from 'next/navigation'

interface User {
  id: string
  email: string
  name: string
  username?: string
  full_name?: string
  role: 'admin' | 'user'
  permissions?: string[]
  last_login?: string
  created_at?: string
}

interface AuthContextType {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<boolean>
  logout: () => Promise<void>
  register: (email: string, password: string, name: string) => Promise<boolean>
  isAdmin: () => boolean
  hasPermission: (permission: string) => boolean
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [mounted, setMounted] = useState(false)

  useEffect(() => {
    setMounted(true)
  }, [])

  useEffect(() => {
    if (!mounted) return
    
    // Check for existing session and validate token
    const initAuth = async () => {
      const savedUser = localStorage.getItem('user')
      const token = localStorage.getItem('auth_token')
      
      if (savedUser && token) {
        try {
          // Parse saved user data
          const userData = JSON.parse(savedUser)
          setUser(userData)
          apiClient.setToken(token)
          
          // Try to validate token with backend
          const response = await apiClient.getCurrentUser()
          if (response.data) {
            setUser(response.data)
          }
        } catch (error) {
          console.error('Error validating session:', error)
          // Don't clear session on API errors - backend might be down
          // Just use the saved user data
          try {
            const userData = JSON.parse(savedUser)
            setUser(userData)
            apiClient.setToken(token)
          } catch (parseError) {
            // Clear if data is corrupted
            localStorage.removeItem('user')
            localStorage.removeItem('auth_token')
            apiClient.setToken(null)
          }
        }
      }
      setLoading(false)
    }

    initAuth()
  }, [mounted])

  const login = async (email: string, password: string): Promise<boolean> => {
    setLoading(true)
    
    try {
      const response = await apiClient.login(email, password)
      
      if (response.data) {
        const { access_token, user: userData } = response.data
        
        // Set token in API client
        apiClient.setToken(access_token)
        
        // Save user data
        setUser(userData)
        localStorage.setItem('user', JSON.stringify(userData))
        
        setLoading(false)
        return true
      }
      
      // Fallback to mock authentication for development
      if (email === 'admin@example.com' && password === 'admin') {
        const mockUser: User = {
          id: '1',
          email: 'admin@example.com',
          name: 'Admin User',
          role: 'admin',
          permissions: ['admin:read', 'admin:write', 'clusters:read', 'clusters:write', 'jobs:read', 'jobs:write'],
          last_login: new Date().toISOString()
        }
        setUser(mockUser)
        localStorage.setItem('user', JSON.stringify(mockUser))
        localStorage.setItem('auth_token', 'mock-admin-token')
        apiClient.setToken('mock-admin-token')
        setLoading(false)
        return true
      } else if (email === 'user@example.com' && password === 'user') {
        const mockUser: User = {
          id: '2',
          email: 'user@example.com',
          name: 'Regular User',
          role: 'user',
          permissions: ['clusters:read', 'jobs:read'],
          last_login: new Date().toISOString()
        }
        setUser(mockUser)
        localStorage.setItem('user', JSON.stringify(mockUser))
        localStorage.setItem('auth_token', 'mock-user-token')
        apiClient.setToken('mock-user-token')
        setLoading(false)
        return true
      }
      
      setLoading(false)
      return false
    } catch (error) {
      console.error('Login error:', error)
      setLoading(false)
      return false
    }
  }

  const register = async (email: string, password: string, name: string): Promise<boolean> => {
    setLoading(true)
    
    try {
      const response = await apiClient.register(email, password, name)
      
      if (response.data) {
        const { access_token, user: userData } = response.data
        
        // Set token in API client
        apiClient.setToken(access_token)
        
        // Save user data
        setUser(userData)
        localStorage.setItem('user', JSON.stringify(userData))
        
        setLoading(false)
        return true
      }
      
      // Fallback to mock registration for development
      const mockUser: User = {
        id: Date.now().toString(),
        email,
        name,
        role: 'user',
        permissions: ['clusters:read', 'jobs:read'],
        created_at: new Date().toISOString()
      }
      
      setUser(mockUser)
      localStorage.setItem('user', JSON.stringify(mockUser))
      localStorage.setItem('auth_token', `mock-token-${Date.now()}`)
      apiClient.setToken(`mock-token-${Date.now()}`)
      setLoading(false)
      return true
    } catch (error) {
      console.error('Registration error:', error)
      setLoading(false)
      return false
    }
  }

  const logout = async (): Promise<void> => {
    try {
      // Call backend logout endpoint
      await apiClient.logout()
    } catch (error) {
      console.error('Logout error:', error)
    } finally {
      // Clear local state regardless of backend response
      setUser(null)
      localStorage.removeItem('user')
      localStorage.removeItem('auth_token')
      apiClient.setToken(null)
      
      // Redirect to login page
      if (typeof window !== 'undefined') {
        window.location.href = '/login'
      }
    }
  }

  const refreshUser = async (): Promise<void> => {
    try {
      const response = await apiClient.getCurrentUser()
      if (response.data) {
        setUser(response.data)
        localStorage.setItem('user', JSON.stringify(response.data))
      }
    } catch (error) {
      console.error('Error refreshing user:', error)
    }
  }

  const isAdmin = (): boolean => {
    return user?.role === 'admin'
  }

  const hasPermission = (permission: string): boolean => {
    if (!user) return false
    if (user.role === 'admin') return true // Admins have all permissions
    return user.permissions?.includes(permission) || false
  }

  const value: AuthContextType = {
    user,
    loading,
    login,
    logout,
    register,
    isAdmin,
    hasPermission,
    refreshUser
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
