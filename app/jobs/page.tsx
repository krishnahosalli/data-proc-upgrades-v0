'use client'

import React, { useState, useEffect, Suspense } from 'react'
import { useRouter } from 'next/navigation'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Progress } from '@/components/ui/progress'
import { Database, Search, Filter, Plus, RefreshCw, Zap, Clock, CheckCircle, AlertCircle, Calendar, TrendingUp, Activity, Settings, Play, Pause } from 'lucide-react'
import Link from 'next/link'
import { useSearchParams } from 'next/navigation'

interface Job {
  id: string
  name: string
  project: string
  region: string
  cluster: string
  status: 'discovered' | 'analyzing' | 'ready' | 'upgrading' | 'completed' | 'failed' | 'inactive'
  currentVersion: string
  targetVersion: string
  lastRun: string
  jobType: string
  confidenceScore?: number
  dependenciesCount?: number
  compatibilityIssues?: number
}

interface DiscoveryHistory {
  date: string
  total_discovered: number
  projects_scanned: number
  new_jobs: number
  updated_jobs: number
}

interface SchedulerStatus {
  running: boolean
  jobs: Array<{
    id: string
    name: string
    next_run: string | null
    trigger: string
  }>
  last_discovery: {
    timestamp: string
    discovered_count: number
    duration_seconds: number
  } | null
}

function JobsPageContent() {
  const searchParams = useSearchParams()
  const filterParam = searchParams?.get('filter')
  
  const [jobs, setJobs] = useState<Job[]>([])
  const [discoveryHistory, setDiscoveryHistory] = useState<DiscoveryHistory[]>([])
  const [schedulerStatus, setSchedulerStatus] = useState<SchedulerStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [discovering, setDiscovering] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState(filterParam || 'all')
  const [projectFilter, setProjectFilter] = useState('all')
  const [regionFilter, setRegionFilter] = useState('all')
  const [activeTab, setActiveTab] = useState('jobs')

  // Add state for real Dataproc data
  const [dashboardSummary, setDashboardSummary] = useState<any>(null)
  const [discoveryResult, setDiscoveryResult] = useState<any>(null)

  // Replace mock data fetching with real API calls
  useEffect(() => {
    const fetchDataprocData = async () => {
      try {
        setLoading(true)
        
        // Fetch dashboard summary with rich Dataproc metadata
        const summaryResponse = await fetch('/api/jobs/dashboard/summary')
        if (summaryResponse.ok) {
          const summaryData = await summaryResponse.json()
          setDashboardSummary(summaryData)
        }
        
        // Fetch upgrade candidates
        const discoveryResponse = await fetch('/api/jobs/discover')
        if (discoveryResponse.ok) {
          const discoveryData = await discoveryResponse.json()
          setDiscoveryResult(discoveryData)
          
          // Convert candidates to jobs for display
          const candidates = discoveryData.discovery_result?.candidates || []
          const enrichedJobs = candidates.map((candidate: any) => ({
            id: candidate.cluster_id,
            name: candidate.cluster_name,
            currentVersion: candidate.current_version,
            targetVersion: candidate.target_version, 
            status: 'DISCOVERED',
            team: candidate.app_name || 'Unknown',
            project: candidate.project_id,
            region: candidate.region,
            lastRunTime: candidate.last_seen,
            progress: 0,
            // Rich metadata from Dataproc
            efficiency_score: candidate.efficiency_score,
            cost_per_hour: candidate.cost_impact?.current_hourly_cost,
            priority_score: candidate.priority_score,
            total_vcores: candidate.infrastructure?.total_vcores,
            auto_upgrade_eligible: candidate.auto_upgrade_eligible,
            urgency_factors: candidate.urgency_factors,
            risk_factors: candidate.risk_factors
          }))
          
          setJobs(enrichedJobs)
        }
        
      } catch (error) {
        console.error('Failed to fetch Dataproc data:', error)
        // Keep existing mock data as fallback
      } finally {
        setLoading(false)
      }
    }

    fetchDataprocData()
  }, [])

  const handleDiscovery = async () => {
    setDiscovering(true)
    // Simulate discovery process
    setTimeout(() => {
      setDiscovering(false)
      // Add some new jobs to simulate discovery
      const newJob: Job = {
        id: Date.now().toString(),
        name: `discovered-job-${Date.now()}`,
        project: 'new-project',
        region: 'us-central1',
        cluster: 'new-cluster',
        status: 'discovered',
        currentVersion: '2.0.0',
        targetVersion: '3.5.0',
        lastRun: new Date().toISOString(),
        jobType: 'PySpark'
      }
      setJobs(prev => [newJob, ...prev])
    }, 3000)
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'discovered':
        return <Database className="h-4 w-4" />
      case 'analyzing':
        return <Activity className="h-4 w-4 animate-pulse" />
      case 'ready':
        return <Zap className="h-4 w-4" />
      case 'upgrading':
        return <Clock className="h-4 w-4 animate-spin" />
      case 'completed':
        return <CheckCircle className="h-4 w-4" />
      case 'failed':
        return <AlertCircle className="h-4 w-4" />
      case 'inactive':
        return <Pause className="h-4 w-4" />
      default:
        return <Database className="h-4 w-4" />
    }
  }

  // Add this helper function for status colors
  const getStatusColor = (status: string) => {
    const colors = {
      'DISCOVERED': 'bg-blue-100 text-blue-800',
      'IN_PROGRESS': 'bg-yellow-100 text-yellow-800', 
      'COMPLETED': 'bg-green-100 text-green-800',
      'FAILED': 'bg-red-100 text-red-800',
      'discovered': 'bg-blue-100 text-blue-800',
      'analyzing': 'bg-purple-100 text-purple-800',
      'ready': 'bg-green-100 text-green-800',
      'upgrading': 'bg-yellow-100 text-yellow-800',
      'completed': 'bg-green-100 text-green-800',
      'failed': 'bg-red-100 text-red-800',
      'inactive': 'bg-gray-100 text-gray-800'
    }
    return colors[status] || 'bg-gray-100 text-gray-800'
  }

  const getNextAction = (job: Job) => {
    switch (job.status) {
      case 'discovered':
        return { text: 'Analyze', action: 'analyze', icon: Activity }
      case 'analyzing':
        return { text: 'Analyzing...', action: 'wait', icon: Activity }
      case 'ready':
        return { text: 'Upgrade', action: 'upgrade', icon: Zap }
      case 'upgrading':
        return { text: 'In Progress', action: 'monitor', icon: Clock }
      case 'completed':
        return { text: 'View Results', action: 'view', icon: CheckCircle }
      case 'failed':
        return { text: 'Retry', action: 'retry', icon: RefreshCw }
      case 'inactive':
        return { text: 'Reactivate', action: 'reactivate', icon: Play }
      default:
        return { text: 'View', action: 'view', icon: Database }
    }
  }

  const filteredJobs = jobs.filter(job => {
    const matchesSearch = job.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         job.project.toLowerCase().includes(searchTerm.toLowerCase())
    const matchesStatus = statusFilter === 'all' || job.status === statusFilter
    const matchesProject = projectFilter === 'all' || job.project === projectFilter
    const matchesRegion = regionFilter === 'all' || job.region === regionFilter
    
    return matchesSearch && matchesStatus && matchesProject && matchesRegion
  })

  const statusCounts = {
    all: jobs.length,
    discovered: jobs.filter(j => j.status === 'discovered').length,
    analyzing: jobs.filter(j => j.status === 'analyzing').length,
    ready: jobs.filter(j => j.status === 'ready').length,
    upgrading: jobs.filter(j => j.status === 'upgrading').length,
    completed: jobs.filter(j => j.status === 'completed').length,
    failed: jobs.filter(j => j.status === 'failed').length,
    inactive: jobs.filter(j => j.status === 'inactive').length,
  }

  const uniqueProjects = Array.from(new Set(jobs.map(job => job.project)))
  const uniqueRegions = Array.from(new Set(jobs.map(job => job.region)))

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4 text-blue-600" />
          <p className="text-gray-600">Loading jobs...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Dataproc Jobs</h1>
              <p className="mt-1 text-sm text-gray-500">
                Manage and upgrade your Dataproc job inventory
              </p>
            </div>
            <div className="flex items-center space-x-4">
              <Button 
                variant="outline" 
                size="sm"
                onClick={handleDiscovery}
                disabled={discovering}
              >
                {discovering ? (
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <RefreshCw className="h-4 w-4 mr-2" />
                )}
                {discovering ? 'Discovering...' : 'Discover Jobs'}
              </Button>
              <Button size="sm">
                <Plus className="h-4 w-4 mr-2" />
                Add Job
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        <div className="px-4 py-6 sm:px-0">
          <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
            <TabsList className="grid w-full grid-cols-3">
              <TabsTrigger value="jobs">Jobs ({jobs.length})</TabsTrigger>
              <TabsTrigger value="discovery">Discovery History</TabsTrigger>
              <TabsTrigger value="scheduler">Scheduler Status</TabsTrigger>
            </TabsList>

            <TabsContent value="jobs" className="space-y-6">
              {/* Filters */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <Filter className="h-5 w-5 mr-2" />
                    Filters
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Search</label>
                      <div className="relative">
                        <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                        <Input
                          placeholder="Search jobs..."
                          value={searchTerm}
                          onChange={(e) => setSearchTerm(e.target.value)}
                          className="pl-10"
                        />
                      </div>
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Status</label>
                      <Select value={statusFilter} onValueChange={setStatusFilter}>
                        <SelectTrigger>
                          <SelectValue placeholder="Select status" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="all">All Status ({statusCounts.all})</SelectItem>
                          <SelectItem value="discovered">Discovered ({statusCounts.discovered})</SelectItem>
                          <SelectItem value="analyzing">Analyzing ({statusCounts.analyzing})</SelectItem>
                          <SelectItem value="ready">Ready ({statusCounts.ready})</SelectItem>
                          <SelectItem value="upgrading">Upgrading ({statusCounts.upgrading})</SelectItem>
                          <SelectItem value="completed">Completed ({statusCounts.completed})</SelectItem>
                          <SelectItem value="failed">Failed ({statusCounts.failed})</SelectItem>
                          <SelectItem value="inactive">Inactive ({statusCounts.inactive})</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Project</label>
                      <Select value={projectFilter} onValueChange={setProjectFilter}>
                        <SelectTrigger>
                          <SelectValue placeholder="Select project" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="all">All Projects</SelectItem>
                          {uniqueProjects.map(project => (
                            <SelectItem key={project} value={project}>{project}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Region</label>
                      <Select value={regionFilter} onValueChange={setRegionFilter}>
                        <SelectTrigger>
                          <SelectValue placeholder="Select region" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="all">All Regions</SelectItem>
                          {uniqueRegions.map(region => (
                            <SelectItem key={region} value={region}>{region}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Jobs Table */}
              <Card>
                <CardHeader>
                  <CardTitle>Jobs ({filteredJobs.length})</CardTitle>
                  <CardDescription>
                    {filteredJobs.length === jobs.length 
                      ? 'Showing all jobs' 
                      : `Showing ${filteredJobs.length} of ${jobs.length} jobs`}
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Job Name</TableHead>
                          <TableHead>Project</TableHead>
                          <TableHead>Status</TableHead>
                          <TableHead>Version Progress</TableHead>
                          <TableHead>Analysis</TableHead>
                          <TableHead>Last Run</TableHead>
                          <TableHead>Actions</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {filteredJobs.map((job) => {
                          const nextAction = getNextAction(job)
                          const ActionIcon = nextAction.icon
                          
                          return (
                            <TableRow key={job.id}>
                              <TableCell className="font-medium">
                                <Link href={`/jobs/${job.id}`} className="text-blue-600 hover:text-blue-800">
                                  <div>
                                    <div className="font-medium">{job.name}</div>
                                    <div className="text-sm text-gray-500">{job.jobType}</div>
                                  </div>
                                </Link>
                              </TableCell>
                              <TableCell>
                                <div>
                                  <div className="font-medium">{job.project}</div>
                                  <div className="text-sm text-gray-500">{job.region}</div>
                                </div>
                              </TableCell>
                              <TableCell>
                                <div className={`flex items-center w-fit px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(job.status)}`}>
                                  {getStatusIcon(job.status)}
                                  <span className="ml-1 capitalize">{job.status}</span>
                                </div>
                              </TableCell>
                              <TableCell>
                                <div className="space-y-1">
                                  <div className="flex justify-between text-sm">
                                    <span>{job.currentVersion}</span>
                                    <span>→</span>
                                    <span>{job.targetVersion}</span>
                                  </div>
                                  <Progress 
                                    value={job.status === 'completed' ? 100 : 
                                           job.status === 'upgrading' ? 60 :
                                           job.status === 'ready' ? 40 :
                                           job.status === 'analyzing' ? 20 : 10} 
                                    className="h-2"
                                  />
                                </div>
                              </TableCell>
                              <TableCell>
                                {job.confidenceScore !== undefined ? (
                                  <div className="space-y-1">
                                    <div className="flex items-center space-x-2">
                                      <span className="text-sm font-medium">
                                        {(job.confidenceScore * 100).toFixed(0)}%
                                      </span>
                                      <div className={`h-2 w-2 rounded-full ${
                                        job.confidenceScore > 0.8 ? 'bg-green-500' :
                                        job.confidenceScore > 0.6 ? 'bg-yellow-500' : 'bg-red-500'
                                      }`} />
                                    </div>
                                    <div className="text-xs text-gray-500">
                                      {job.dependenciesCount} deps, {job.compatibilityIssues} issues
                                    </div>
                                  </div>
                                ) : (
                                  <span className="text-sm text-gray-400">Not analyzed</span>
                                )}
                              </TableCell>
                              <TableCell>
                                {new Date(job.lastRun).toLocaleDateString()}
                              </TableCell>
                              <TableCell>
                                <div className="flex items-center space-x-2">
                                  <Link href={`/jobs/${job.id}`}>
                                    <Button variant="outline" size="sm">
                                      View
                                    </Button>
                                  </Link>
                                  <Button 
                                    size="sm" 
                                    disabled={nextAction.action === 'wait'}
                                    variant={nextAction.action === 'upgrade' ? 'default' : 'outline'}
                                  >
                                    <ActionIcon className="h-4 w-4 mr-1" />
                                    {nextAction.text}
                                  </Button>
                                </div>
                              </TableCell>
                            </TableRow>
                          )
                        })}
                      </TableBody>
                    </Table>
                  </div>
                  
                  {filteredJobs.length === 0 && (
                    <div className="text-center py-8 text-gray-500">
                      <Database className="h-12 w-12 mx-auto mb-4 opacity-50" />
                      <p>No jobs found matching your criteria</p>
                      <p className="text-sm">Try adjusting your filters or discover new jobs</p>
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Enhanced Job Cards with Rich Dataproc Data */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {filteredJobs.map((job: any) => (
                  <div key={job.id} className="bg-white rounded-lg shadow hover:shadow-md transition-shadow border border-gray-200">
                    <div className="p-6">
                      {/* Header with Status */}
                      <div className="flex items-center justify-between mb-3">
                        <h3 className="text-lg font-semibold text-gray-900 truncate">{job.name}</h3>
                        <div className={`px-2 py-1 text-xs font-medium rounded-full ${getStatusColor(job.status)}`}>
                          {job.status}
                        </div>
                      </div>

                      {/* Version Information */}
                      <div className="mb-4">
                        <div className="text-sm text-gray-600">
                          {job.currentVersion} → {job.targetVersion}
                        </div>
                      </div>

                      {/* Rich Dataproc Metadata */}
                      <div className="space-y-3 mb-4">
                        {/* Cost & Efficiency */}
                        <div className="flex justify-between items-center">
                          <span className="text-sm text-gray-500">Cost/Hour:</span>
                          <span className={`text-sm font-medium ${job.cost_per_hour > 5 ? 'text-red-600' : job.cost_per_hour > 1 ? 'text-yellow-600' : 'text-green-600'}`}>
                            ${job.cost_per_hour?.toFixed(2) || 'N/A'}
                          </span>
                        </div>
                        
                        <div className="flex justify-between items-center">
                          <span className="text-sm text-gray-500">Efficiency:</span>
                          <span className={`text-sm font-medium ${job.efficiency_score < 40 ? 'text-red-600' : job.efficiency_score < 60 ? 'text-yellow-600' : 'text-green-600'}`}>
                            {job.efficiency_score?.toFixed(0)}%
                          </span>
                        </div>

                        {/* Infrastructure */}
                        <div className="flex justify-between items-center">
                          <span className="text-sm text-gray-500">vCores:</span>
                          <span className="text-sm font-medium text-gray-900">{job.total_vcores || 'N/A'}</span>
                        </div>

                        {/* Priority Score */}
                        <div className="flex justify-between items-center">
                          <span className="text-sm text-gray-500">Priority:</span>
                          <span className={`text-sm font-medium ${job.priority_score >= 70 ? 'text-red-600' : job.priority_score >= 40 ? 'text-yellow-600' : 'text-green-600'}`}>
                            {job.priority_score}/100
                          </span>
                        </div>

                        {/* Auto-upgrade eligible badge */}
                        {job.auto_upgrade_eligible && (
                          <div className="inline-flex items-center px-2 py-1 rounded-full text-xs bg-green-100 text-green-800">
                            <Zap className="w-3 h-3 mr-1" />
                            Auto-upgrade Ready
                          </div>
                        )}
                      </div>

                      {/* Urgency Factors */}
                      {job.urgency_factors && job.urgency_factors.length > 0 && (
                        <div className="mb-3">
                          <div className="text-xs font-medium text-gray-700 mb-1">Urgency Factors:</div>
                          <div className="text-xs text-red-600">
                            {job.urgency_factors.slice(0, 2).map((factor: string, index: number) => (
                              <div key={index} className="truncate">{factor}</div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Project & Region */}
                      <div className="flex items-center justify-between text-sm text-gray-500 mb-4">
                        <span>{job.project}</span>
                        <span>{job.region}</span>
                      </div>

                      {/* Actions */}
                      <div className="flex space-x-2">
                        <button className="flex-1 bg-blue-50 text-blue-700 px-3 py-2 rounded-md text-sm font-medium hover:bg-blue-100 transition-colors">
                          View Details
                        </button>
                        <button className="px-3 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors">
                          <Play className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </TabsContent>

            <TabsContent value="discovery" className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <Calendar className="h-5 w-5 mr-2" />
                    Discovery History
                  </CardTitle>
                  <CardDescription>
                    Recent job discovery activity and trends
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {discoveryHistory.map((day, index) => (
                      <div key={day.date} className="flex items-center justify-between p-4 border rounded-lg">
                        <div className="flex items-center space-x-4">
                          <div className="text-sm font-medium">{day.date}</div>
                          <div className="flex items-center space-x-2 text-sm text-gray-600">
                            <TrendingUp className="h-4 w-4" />
                            <span>{day.total_discovered} jobs discovered</span>
                          </div>
                        </div>
                        <div className="flex items-center space-x-6 text-sm">
                          <div className="text-center">
                            <div className="font-medium text-green-600">{day.new_jobs}</div>
                            <div className="text-gray-500">New</div>
                          </div>
                          <div className="text-center">
                            <div className="font-medium text-blue-600">{day.updated_jobs}</div>
                            <div className="text-gray-500">Updated</div>
                          </div>
                          <div className="text-center">
                            <div className="font-medium text-purple-600">{day.projects_scanned}</div>
                            <div className="text-gray-500">Projects</div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="scheduler" className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Card>
                  <CardHeader>
                    <CardTitle className="flex items-center">
                      <Settings className="h-5 w-5 mr-2" />
                      Scheduler Status
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-medium">Status</span>
                        <div className={`px-2 py-1 rounded-full text-xs font-medium ${schedulerStatus?.running ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
                          {schedulerStatus?.running ? 'Running' : 'Stopped'}
                        </div>
                      </div>
                      
                      {schedulerStatus?.last_discovery && (
                        <div className="space-y-2">
                          <div className="text-sm font-medium">Last Discovery</div>
                          <div className="text-sm text-gray-600">
                            <div>Time: {new Date(schedulerStatus.last_discovery.timestamp).toLocaleString()}</div>
                            <div>Jobs Found: {schedulerStatus.last_discovery.discovered_count}</div>
                            <div>Duration: {schedulerStatus.last_discovery.duration_seconds.toFixed(1)}s</div>
                          </div>
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Scheduled Jobs</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-3">
                      {schedulerStatus?.jobs.map((job) => (
                        <div key={job.id} className="flex items-center justify-between p-3 border rounded">
                          <div>
                            <div className="font-medium text-sm">{job.name}</div>
                            <div className="text-xs text-gray-500">{job.trigger}</div>
                          </div>
                          <div className="text-right">
                            <div className="text-xs text-gray-500">Next Run</div>
                            <div className="text-sm font-medium">
                              {job.next_run ? new Date(job.next_run).toLocaleString() : 'Not scheduled'}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </div>
            </TabsContent>
          </Tabs>
        </div>
      </main>
    </div>
  )
}

export default function JobsPage() {
  return (
    <Suspense fallback={<div className="flex items-center justify-center h-screen">
      <div className="text-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-gray-900 mx-auto mb-4"></div>
        <p>Loading jobs...</p>
      </div>
    </div>}>
      <JobsPageContent />
    </Suspense>
  )
}

// Check current frontend implementation for Dataproc integration
// Frontend Analysis Summary:

 /**
 * FRONTEND ANALYSIS - Does it capture rich Dataproc metadata?
 * 
 * Current Status: BASIC - Missing most of the rich BigQuery data
 * 
 * What's Currently Shown (from jobs page):
 * - Basic job info: name, version, status, team
 * - Simple progress tracking
 * - Limited metadata
 * 
 * What's MISSING from Rich Dataproc Data:
 * - Infrastructure details (vCores, memory, machine types)
 * - Cost information (hourly costs, billing breakdown)  
 * - Efficiency scores and optimization metrics
 * - Workload information (Spark classes, YARN apps)
 * - Risk and urgency factors
 * - Auto-upgrade eligibility
 * - Regional and project distribution
 * 
 * RECOMMENDATION: Enhance frontend to show Dataproc wealth
 */
