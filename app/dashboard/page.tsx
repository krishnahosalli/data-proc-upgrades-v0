'use client'

import { useEffect, useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { 
  Database, 
  CheckCircle, 
  XCircle, 
  Clock, 
  TrendingUp,
  Activity,
  Play,
  Plus,
  BarChart3,
  Zap
} from 'lucide-react'
import { useAuth } from '@/contexts/auth-context'
import Link from 'next/link'

interface DashboardStats {
  activeJobs: number
  completedJobs: number
  failedJobs: number
  successRate: number
}

interface RecentJob {
  id: string
  name: string
  status: 'completed' | 'running' | 'pending' | 'failed'
  progress: number
  lastUpdated: string
}

export default function DashboardPage() {
  const { user } = useAuth()
  const [stats, setStats] = useState<DashboardStats>({
    activeJobs: 12,
    completedJobs: 245,
    failedJobs: 8,
    successRate: 95.2
  })
  const [recentJobs, setRecentJobs] = useState<RecentJob[]>([
    {
      id: 'job-001',
      name: 'Spark 2.4 to 3.0 Migration',
      status: 'completed',
      progress: 100,
      lastUpdated: '2 hours ago'
    },
    {
      id: 'job-002', 
      name: 'Hadoop 2.x to 3.x Upgrade',
      status: 'running',
      progress: 65,
      lastUpdated: '5 minutes ago'
    },
    {
      id: 'job-003',
      name: 'Dataproc Cluster Migration',
      status: 'pending',
      progress: 0,
      lastUpdated: '1 hour ago'
    }
  ])

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="h-4 w-4 text-green-600" />
      case 'running':
        return <Activity className="h-4 w-4 text-blue-600 animate-pulse" />
      case 'failed':
        return <XCircle className="h-4 w-4 text-red-600" />
      case 'pending':
        return <Clock className="h-4 w-4 text-yellow-600" />
      default:
        return <Clock className="h-4 w-4 text-gray-600" />
    }
  }

  const getStatusBadge = (status: string) => {
    const variants: Record<string, 'default' | 'secondary' | 'destructive' | 'outline'> = {
      completed: 'default',
      running: 'secondary', 
      failed: 'destructive',
      pending: 'outline'
    }
    return (
      <Badge variant={variants[status] || 'outline'} className="capitalize">
        {status}
      </Badge>
    )
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-700 rounded-xl p-6 text-white shadow-lg">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold">
              Welcome back, {user?.username || 'User'}!
            </h1>
            <p className="text-blue-100 mt-2">
              Manage your Dataproc upgrades and monitor job progress
            </p>
          </div>
          <div className="flex space-x-3">
            <Link href="/dashboard/jobs">
              <Button className="bg-white text-blue-600 hover:bg-blue-50 font-semibold">
                <Plus className="mr-2 h-4 w-4" />
                Create New Job
              </Button>
            </Link>
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card className="border-l-4 border-l-green-500 shadow-md hover:shadow-lg transition-shadow">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">
              Active Jobs
            </CardTitle>
            <Activity className="h-5 w-5 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-gray-900">{stats.activeJobs}</div>
            <p className="text-xs text-gray-500 mt-1">Currently running</p>
          </CardContent>
        </Card>

        <Card className="border-l-4 border-l-blue-500 shadow-md hover:shadow-lg transition-shadow">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">
              Completed Jobs
            </CardTitle>
            <CheckCircle className="h-5 w-5 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-gray-900">{stats.completedJobs}</div>
            <p className="text-xs text-gray-500 mt-1">Successfully upgraded</p>
          </CardContent>
        </Card>

        <Card className="border-l-4 border-l-red-500 shadow-md hover:shadow-lg transition-shadow">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">
              Failed Jobs
            </CardTitle>
            <XCircle className="h-5 w-5 text-red-600" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-gray-900">{stats.failedJobs}</div>
            <p className="text-xs text-gray-500 mt-1">Need attention</p>
          </CardContent>
        </Card>

        <Card className="border-l-4 border-l-yellow-500 shadow-md hover:shadow-lg transition-shadow">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-gray-600">
              Success Rate
            </CardTitle>
            <TrendingUp className="h-5 w-5 text-yellow-600" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-gray-900">{stats.successRate}%</div>
            <p className="text-xs text-gray-500 mt-1">Overall performance</p>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Recent Jobs */}
        <div className="lg:col-span-2">
          <Card className="shadow-lg">
            <CardHeader className="bg-gradient-to-r from-blue-50 to-blue-100 rounded-t-lg">
              <CardTitle className="flex items-center text-blue-800">
                <Database className="mr-2 h-5 w-5" />
                Recent Jobs
              </CardTitle>
              <CardDescription className="text-blue-600">
                Monitor your latest upgrade activities
              </CardDescription>
            </CardHeader>
            <CardContent className="p-6">
              <div className="space-y-4">
                {recentJobs.map((job) => (
                  <div key={job.id} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors">
                    <div className="flex items-center space-x-4">
                      {getStatusIcon(job.status)}
                      <div>
                        <h4 className="font-medium text-gray-900">{job.name}</h4>
                        <p className="text-sm text-gray-500">ID: {job.id}</p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-4">
                      <div className="text-right">
                        {getStatusBadge(job.status)}
                        <p className="text-xs text-gray-500 mt-1">{job.lastUpdated}</p>
                      </div>
                      {job.status === 'running' && (
                        <div className="w-20">
                          <Progress value={job.progress} className="h-2" />
                          <p className="text-xs text-center text-gray-500 mt-1">{job.progress}%</p>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
              <div className="mt-6 text-center">
                <Link href="/dashboard/jobs">
                  <Button variant="outline" className="text-blue-600 border-blue-600 hover:bg-blue-50">
                    View All Jobs
                  </Button>
                </Link>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Quick Actions */}
        <div className="space-y-6">
          <Card className="shadow-lg">
            <CardHeader className="bg-gradient-to-r from-green-50 to-green-100 rounded-t-lg">
              <CardTitle className="flex items-center text-green-800">
                <Zap className="mr-2 h-5 w-5" />
                Quick Actions
              </CardTitle>
            </CardHeader>
            <CardContent className="p-6 space-y-4">
              <Link href="/dashboard/discovery">
                <Button className="w-full justify-start bg-blue-600 hover:bg-blue-700">
                  <Database className="mr-2 h-4 w-4" />
                  Discover Jobs
                </Button>
              </Link>
              <Link href="/dashboard/jobs">
                <Button variant="outline" className="w-full justify-start border-blue-600 text-blue-600 hover:bg-blue-50">
                  <Play className="mr-2 h-4 w-4" />
                  Start Upgrade
                </Button>
              </Link>
              <Link href="/analytics">
                <Button variant="outline" className="w-full justify-start border-green-600 text-green-600 hover:bg-green-50">
                  <BarChart3 className="mr-2 h-4 w-4" />
                  View Analytics
                </Button>
              </Link>
            </CardContent>
          </Card>

          <Card className="shadow-lg">
            <CardHeader className="bg-gradient-to-r from-yellow-50 to-yellow-100 rounded-t-lg">
              <CardTitle className="flex items-center text-yellow-800">
                <Activity className="mr-2 h-5 w-5" />
                System Status
              </CardTitle>
            </CardHeader>
            <CardContent className="p-6">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">API Status</span>
                  <Badge className="bg-green-100 text-green-800">Online</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">BigQuery Connection</span>
                  <Badge className="bg-green-100 text-green-800">Connected</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Job Queue</span>
                  <Badge className="bg-blue-100 text-blue-800">Processing</Badge>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
