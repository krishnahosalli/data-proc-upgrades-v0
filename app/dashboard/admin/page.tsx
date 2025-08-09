"use client"

import React, { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Switch } from '@/components/ui/switch'
import { Label } from '@/components/ui/label'
import { 
  Shield, 
  Activity,
  Database,
  Settings,
  RefreshCw,
  Users,
  Clock,
  CheckCircle,
  AlertCircle,
  TrendingUp,
  Monitor,
  Search,
  Filter,
  Edit,
  Save,
  X
} from 'lucide-react'
import { apiClient, type AdminDashboard, type JobPriorityConfig, type SystemConfig, type DataprocCluster, type PaginatedResponse } from '@/lib/api-client'
import { useAuth } from '@/contexts/auth-context'

export default function AdminDashboardPage() {
  const { isAdmin } = useAuth()
  const [dashboardData, setDashboardData] = useState<AdminDashboard | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [refreshing, setRefreshing] = useState(false)

  // Job Priority Configuration
  const [jobPriorityConfig, setJobPriorityConfig] = useState<JobPriorityConfig | null>(null)
  const [editingPriorityConfig, setEditingPriorityConfig] = useState(false)
  const [tempPriorityConfig, setTempPriorityConfig] = useState<JobPriorityConfig | null>(null)

  // System Configuration
  const [systemConfig, setSystemConfig] = useState<SystemConfig | null>(null)
  const [editingSystemConfig, setEditingSystemConfig] = useState(false)
  const [tempSystemConfig, setTempSystemConfig] = useState<SystemConfig | null>(null)

  // Cluster Management
  const [clusters, setClusters] = useState<PaginatedResponse<DataprocCluster> | null>(null)
  const [clusterFilters, setClusterFilters] = useState({
    search: '',
    status: '',
    page: 1
  })

  // State for BigQuery sync and scheduling
  const [syncStatus, setSyncStatus] = useState<any>(null)
  const [bigqueryStatus, setBigqueryStatus] = useState<any>(null)
  const [schedulingData, setSchedulingData] = useState<any>(null)

  // Redirect if not admin
  useEffect(() => {
    if (!isAdmin()) {
      window.location.href = '/dashboard'
      return
    }
  }, [isAdmin])

  // Fetch all admin data
  const fetchAdminData = async () => {
    try {
      const [dashboardRes, jobConfigRes, systemConfigRes] = await Promise.all([
        apiClient.getAdminDashboard(),
        apiClient.getJobPriorityConfig(),
        apiClient.getSystemConfig()
      ])

      if (dashboardRes.data) setDashboardData(dashboardRes.data)
      if (jobConfigRes.data) setJobPriorityConfig(jobConfigRes.data)
      if (systemConfigRes.data) setSystemConfig(systemConfigRes.data)

      if (dashboardRes.error) throw new Error(dashboardRes.error)
      if (jobConfigRes.error) throw new Error(jobConfigRes.error)
      if (systemConfigRes.error) throw new Error(systemConfigRes.error)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load admin data')
    }
  }

  // Fetch cluster management data
  const fetchClusterData = async () => {
    try {
      const response = await apiClient.getClusterManagement(clusterFilters)
      if (response.data) {
        setClusters(response.data.clusters)
      } else if (response.error) {
        throw new Error(response.error)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load cluster data')
    }
  }

  // Fetch BigQuery and sync status
  const fetchSyncStatus = async () => {
    try {
      const [syncRes, bqRes] = await Promise.all([
        apiClient.getSyncStatus(),
        apiClient.getBigQueryStatus()
      ])

      if (syncRes.data) setSyncStatus(syncRes.data)
      if (bqRes.data) setBigqueryStatus(bqRes.data)

      if (syncRes.error) console.error('Sync status error:', syncRes.error)
      if (bqRes.error) console.error('BigQuery status error:', bqRes.error)
    } catch (err) {
      console.error('Failed to fetch sync status:', err)
    }
  }

  useEffect(() => {
    const loadData = async () => {
      setLoading(true)
      await Promise.all([
        fetchAdminData(),
        fetchSyncStatus()
      ])
      setLoading(false)
    }
    loadData()
  }, [])

  useEffect(() => {
    fetchClusterData()
  }, [clusterFilters])

  const refreshData = async () => {
    setRefreshing(true)
    await fetchAdminData()
    setRefreshing(false)
  }

  // Trigger manual discovery
  const triggerDiscovery = async () => {
    try {
      setLoading(true)
      const response = await apiClient.triggerManualDiscovery(true, 100)
      
      if (response.data) {
        alert('Discovery triggered successfully! Check the results in the Discovery tab.')
        await fetchSyncStatus() // Refresh status
      } else if (response.error) {
        throw new Error(response.error)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to trigger discovery')
    } finally {
      setLoading(false)
    }
  }

  // Schedule discovery
  const scheduleDiscovery = async (intervalHours: number) => {
    try {
      setLoading(true)
      const response = await apiClient.scheduleDiscovery(intervalHours)
      
      if (response.data) {
        setSchedulingData(response.data)
        alert(`Discovery scheduled successfully! Next run: ${response.data.next_scheduled_run}`)
      } else if (response.error) {
        throw new Error(response.error)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to schedule discovery')
    } finally {
      setLoading(false)
    }
  }

  // Validate BigQuery connection
  const validateBigQuery = async () => {
    try {
      setLoading(true)
      const response = await apiClient.validateBigQueryConnection()
      
      if (response.data) {
        const status = response.data
        const message = `BigQuery Status: ${status.status}\n${status.message}\n\n${
          status.recommendations ? 'Recommendations:\n' + status.recommendations.join('\n') : ''
        }`
        alert(message)
      } else if (response.error) {
        throw new Error(response.error)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to validate BigQuery')
    } finally {
      setLoading(false)
    }
  }

  // Save job priority configuration
  const saveJobPriorityConfig = async () => {
    if (!tempPriorityConfig) return

    try {
      const response = await apiClient.updateJobPriorityConfig(tempPriorityConfig)
      if (response.data) {
        setJobPriorityConfig(response.data)
        setEditingPriorityConfig(false)
        setTempPriorityConfig(null)
      } else {
        throw new Error(response.error)
      }
    } catch (err) {
      alert(`Failed to save configuration: ${err}`)
    }
  }

  // Save system configuration
  const saveSystemConfig = async () => {
    if (!tempSystemConfig) return

    try {
      const response = await apiClient.updateSystemConfig(tempSystemConfig)
      if (response.data) {
        setSystemConfig(response.data)
        setEditingSystemConfig(false)
        setTempSystemConfig(null)
      } else {
        throw new Error(response.error)
      }
    } catch (err) {
      alert(`Failed to save configuration: ${err}`)
    }
  }

  // Update cluster priority
  const updateClusterPriority = async (clusterId: string, priority: string) => {
    try {
      const response = await apiClient.updateClusterPriority(clusterId, priority)
      if (response.error) {
        throw new Error(response.error)
      }
      await fetchClusterData() // Refresh cluster data
    } catch (err) {
      alert(`Failed to update cluster priority: ${err}`)
    }
  }

  if (!isAdmin()) {
    return null // Will redirect
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <h1 className="text-3xl font-bold">Admin Dashboard</h1>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          {[...Array(8)].map((_, i) => (
            <Card key={i}>
              <CardContent className="p-6">
                <div className="animate-pulse space-y-3">
                  <div className="h-4 bg-gray-200 rounded w-3/4"></div>
                  <div className="h-8 bg-gray-200 rounded w-1/2"></div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    )
  }

  if (error || !dashboardData) {
    return (
      <div className="flex items-center justify-center h-64">
        <Card className="p-6 text-center">
          <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">Unable to Load Admin Dashboard</h3>
          <p className="text-gray-600 mb-4">{error || 'Dashboard data is not available'}</p>
          <Button onClick={fetchAdminData}>Retry</Button>
        </Card>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-blue-600 shadow-lg">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between py-6">
            <div>
              <h1 className="text-3xl font-bold text-white">Admin Dashboard</h1>
              <p className="mt-1 text-blue-100">
                Comprehensive platform administration and monitoring
              </p>
            </div>
            <div className="flex space-x-2">
              <Button
                onClick={refreshData}
                disabled={refreshing}
                variant="secondary"
                size="sm"
                className="bg-white text-blue-600 hover:bg-blue-50"
              >
            <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
          <Button onClick={triggerDiscovery} size="sm" className="bg-white text-blue-600 hover:bg-blue-50">
            <Search className="w-4 h-4 mr-2" />
            Trigger Discovery
          </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="space-y-6">
          {/* System Status Overview */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <Database className="h-5 w-5 text-blue-500" />
              <span className="text-sm font-medium text-gray-600">Total Clusters</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold">{dashboardData.discovery.total_clusters}</div>
              <div className="text-sm text-gray-500">
                {dashboardData.discovery.pending_jobs} pending jobs
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <Activity className="h-5 w-5 text-green-500" />
              <span className="text-sm font-medium text-gray-600">Active Jobs</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold">{dashboardData.jobs.active_jobs}</div>
              <div className="text-sm text-gray-500">
                {dashboardData.jobs.success_rate}% success rate
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <Users className="h-5 w-5 text-purple-500" />
              <span className="text-sm font-medium text-gray-600">Platform Users</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold">{dashboardData.platform.total_users}</div>
              <div className="text-sm text-gray-500">
                {dashboardData.platform.active_sessions} active sessions
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <Monitor className="h-5 w-5 text-orange-500" />
              <span className="text-sm font-medium text-gray-600">System Health</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold text-green-600">{dashboardData.system_health.api_uptime}%</div>
              <div className="text-sm text-gray-500">
                {dashboardData.system_health.database_health} DB
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Tabs */}
      <Tabs defaultValue="overview" className="space-y-4">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="job-config">Job Priority Config</TabsTrigger>
          <TabsTrigger value="cluster-mgmt">Cluster Management</TabsTrigger>
          <TabsTrigger value="system-config">System Configuration</TabsTrigger>
          <TabsTrigger value="bigquery-sync">BigQuery & Scheduling</TabsTrigger>
          <TabsTrigger value="monitoring">Monitoring</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Recent Activities */}
            <Card>
              <CardHeader>
                <CardTitle>Recent Activities</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {dashboardData.recent_activities.map((activity) => (
                    <div key={activity.id} className="flex items-start space-x-3">
                      <div className="flex-shrink-0">
                        <Activity className="h-4 w-4 text-blue-500 mt-1" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-gray-900">{activity.description}</p>
                        <p className="text-sm text-gray-500">
                          by {activity.user} • {new Date(activity.timestamp).toLocaleDateString()}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Discovery Status */}
            <Card>
              <CardHeader>
                <CardTitle>Discovery Status</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span>Last Sync</span>
                    <span className="font-semibold">{new Date(dashboardData.discovery.last_sync).toLocaleString()}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Sync Frequency</span>
                    <span className="font-semibold">{dashboardData.discovery.sync_frequency}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Failed Jobs</span>
                    <span className="font-semibold text-red-600">{dashboardData.discovery.failed_jobs}</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="job-config" className="space-y-4">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Job Priority Configuration</CardTitle>
              <div className="flex space-x-2">
                {editingPriorityConfig ? (
                  <>
                    <Button size="sm" onClick={saveJobPriorityConfig}>
                      <Save className="w-4 h-4 mr-2" />
                      Save
                    </Button>
                    <Button 
                      size="sm" 
                      variant="outline"
                      onClick={() => {
                        setEditingPriorityConfig(false)
                        setTempPriorityConfig(null)
                      }}
                    >
                      <X className="w-4 h-4 mr-2" />
                      Cancel
                    </Button>
                  </>
                ) : (
                  <Button 
                    size="sm" 
                    onClick={() => {
                      setEditingPriorityConfig(true)
                      setTempPriorityConfig(jobPriorityConfig)
                    }}
                  >
                    <Edit className="w-4 h-4 mr-2" />
                    Edit
                  </Button>
                )}
              </div>
            </CardHeader>
            <CardContent>
              {jobPriorityConfig && (
                <div className="space-y-4">
                  <div>
                    <Label htmlFor="defaultPriority">Default Priority</Label>
                    <Select
                      value={editingPriorityConfig ? tempPriorityConfig?.default_priority : jobPriorityConfig.default_priority}
                      onValueChange={(value) => {
                        if (editingPriorityConfig && tempPriorityConfig) {
                          setTempPriorityConfig({
                            ...tempPriorityConfig,
                            default_priority: value
                          })
                        }
                      }}
                      disabled={!editingPriorityConfig}
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="low">Low</SelectItem>
                        <SelectItem value="medium">Medium</SelectItem>
                        <SelectItem value="high">High</SelectItem>
                        <SelectItem value="critical">Critical</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <div>
                    <Label>Auto Priority Rules</Label>
                    <div className="mt-2 space-y-2">
                      {(editingPriorityConfig ? tempPriorityConfig?.auto_priority_rules : jobPriorityConfig.auto_priority_rules)?.map((rule, index) => (
                        <div key={index} className="flex items-center space-x-2 p-2 border rounded">
                          <span className="text-sm">{rule.condition}</span>
                          <span className="text-sm">→</span>
                          <Badge variant={rule.priority === 'critical' ? 'destructive' : 'default'}>
                            {rule.priority}
                          </Badge>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="cluster-mgmt" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Cluster Management</CardTitle>
              <div className="flex space-x-2">
                <Input
                  placeholder="Search clusters..."
                  value={clusterFilters.search}
                  onChange={(e) => setClusterFilters({ ...clusterFilters, search: e.target.value, page: 1 })}
                  className="max-w-sm"
                />
                <Select
                  value={clusterFilters.status}
                  onValueChange={(value) => setClusterFilters({ ...clusterFilters, status: value, page: 1 })}
                >
                  <SelectTrigger className="w-48">
                    <SelectValue placeholder="Filter by status" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="">All</SelectItem>
                    <SelectItem value="RUNNING">Running</SelectItem>
                    <SelectItem value="STOPPED">Stopped</SelectItem>
                    <SelectItem value="ERROR">Error</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardHeader>
            <CardContent>
              {clusters && (
                <div className="space-y-4">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Cluster Name</TableHead>
                        <TableHead>Project</TableHead>
                        <TableHead>Region</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead>Priority</TableHead>
                        <TableHead>Version</TableHead>
                        <TableHead>Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {clusters.items.map((cluster) => (
                        <TableRow key={cluster.cluster_id}>
                          <TableCell className="font-medium">{cluster.cluster_name}</TableCell>
                          <TableCell>{cluster.project_id}</TableCell>
                          <TableCell>{cluster.region}</TableCell>
                          <TableCell>
                            <Badge variant={cluster.status === 'RUNNING' ? 'default' : 'secondary'}>
                              {cluster.status}
                            </Badge>
                          </TableCell>
                          <TableCell>
                            <Select
                              value={cluster.upgrade_priority || 'medium'}
                              onValueChange={(value) => updateClusterPriority(cluster.cluster_id, value)}
                            >
                              <SelectTrigger className="w-28">
                                <SelectValue />
                              </SelectTrigger>
                              <SelectContent>
                                <SelectItem value="low">Low</SelectItem>
                                <SelectItem value="medium">Medium</SelectItem>
                                <SelectItem value="high">High</SelectItem>
                                <SelectItem value="critical">Critical</SelectItem>
                              </SelectContent>
                            </Select>
                          </TableCell>
                          <TableCell>{cluster.dataproc_version}</TableCell>
                          <TableCell>
                            <Button size="sm" variant="outline">
                              View Details
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>

                  {/* Pagination */}
                  <div className="flex items-center justify-between">
                    <div className="text-sm text-gray-500">
                      Showing {clusters.items.length} of {clusters.total} clusters
                    </div>
                    <div className="flex space-x-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => setClusterFilters({ ...clusterFilters, page: clusterFilters.page - 1 })}
                        disabled={clusterFilters.page <= 1}
                      >
                        Previous
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => setClusterFilters({ ...clusterFilters, page: clusterFilters.page + 1 })}
                        disabled={clusterFilters.page >= clusters.pages}
                      >
                        Next
                      </Button>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="system-config" className="space-y-4">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>System Configuration</CardTitle>
              <div className="flex space-x-2">
                {editingSystemConfig ? (
                  <>
                    <Button size="sm" onClick={saveSystemConfig}>
                      <Save className="w-4 h-4 mr-2" />
                      Save
                    </Button>
                    <Button 
                      size="sm" 
                      variant="outline"
                      onClick={() => {
                        setEditingSystemConfig(false)
                        setTempSystemConfig(null)
                      }}
                    >
                      <X className="w-4 h-4 mr-2" />
                      Cancel
                    </Button>
                  </>
                ) : (
                  <Button 
                    size="sm" 
                    onClick={() => {
                      setEditingSystemConfig(true)
                      setTempSystemConfig(systemConfig)
                    }}
                  >
                    <Edit className="w-4 h-4 mr-2" />
                    Edit
                  </Button>
                )}
              </div>
            </CardHeader>
            <CardContent>
              {systemConfig && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* Discovery Settings */}
                  <div className="space-y-4">
                    <h3 className="text-lg font-semibold">Discovery Settings</h3>
                    <div className="space-y-3">
                      <div>
                        <Label htmlFor="discoveryFreq">Discovery Frequency (hours)</Label>
                        <Input
                          id="discoveryFreq"
                          type="number"
                          value={editingSystemConfig ? tempSystemConfig?.discovery.frequency_hours : systemConfig.discovery.frequency_hours}
                          onChange={(e) => {
                            if (editingSystemConfig && tempSystemConfig) {
                              setTempSystemConfig({
                                ...tempSystemConfig,
                                discovery: {
                                  ...tempSystemConfig.discovery,
                                  frequency_hours: parseInt(e.target.value)
                                }
                              })
                            }
                          }}
                          disabled={!editingSystemConfig}
                        />
                      </div>
                      <div className="flex items-center space-x-2">
                        <Switch
                          id="bigquerySync"
                          checked={editingSystemConfig ? tempSystemConfig?.discovery.bigquery_sync_enabled : systemConfig.discovery.bigquery_sync_enabled}
                          onCheckedChange={(checked) => {
                            if (editingSystemConfig && tempSystemConfig) {
                              setTempSystemConfig({
                                ...tempSystemConfig,
                                discovery: {
                                  ...tempSystemConfig.discovery,
                                  bigquery_sync_enabled: checked
                                }
                              })
                            }
                          }}
                          disabled={!editingSystemConfig}
                        />
                        <Label htmlFor="bigquerySync">BigQuery Sync Enabled</Label>
                      </div>
                      <div className="flex items-center space-x-2">
                        <Switch
                          id="autoJobs"
                          checked={editingSystemConfig ? tempSystemConfig?.discovery.auto_job_creation : systemConfig.discovery.auto_job_creation}
                          onCheckedChange={(checked) => {
                            if (editingSystemConfig && tempSystemConfig) {
                              setTempSystemConfig({
                                ...tempSystemConfig,
                                discovery: {
                                  ...tempSystemConfig.discovery,
                                  auto_job_creation: checked
                                }
                              })
                            }
                          }}
                          disabled={!editingSystemConfig}
                        />
                        <Label htmlFor="autoJobs">Auto Job Creation</Label>
                      </div>
                    </div>
                  </div>

                  {/* Risk Analysis Settings */}
                  <div className="space-y-4">
                    <h3 className="text-lg font-semibold">Risk Analysis</h3>
                    <div className="space-y-3">
                      <div className="flex items-center space-x-2">
                        <Switch
                          id="aiEnabled"
                          checked={editingSystemConfig ? tempSystemConfig?.risk_analysis.ai_enabled : systemConfig.risk_analysis.ai_enabled}
                          onCheckedChange={(checked) => {
                            if (editingSystemConfig && tempSystemConfig) {
                              setTempSystemConfig({
                                ...tempSystemConfig,
                                risk_analysis: {
                                  ...tempSystemConfig.risk_analysis,
                                  ai_enabled: checked
                                }
                              })
                            }
                          }}
                          disabled={!editingSystemConfig}
                        />
                        <Label htmlFor="aiEnabled">AI Risk Analysis</Label>
                      </div>
                      <div>
                        <Label htmlFor="highThreshold">High Risk Threshold</Label>
                        <Input
                          id="highThreshold"
                          type="number"
                          step="0.1"
                          min="0"
                          max="1"
                          value={editingSystemConfig ? tempSystemConfig?.risk_analysis.threshold_high : systemConfig.risk_analysis.threshold_high}
                          onChange={(e) => {
                            if (editingSystemConfig && tempSystemConfig) {
                              setTempSystemConfig({
                                ...tempSystemConfig,
                                risk_analysis: {
                                  ...tempSystemConfig.risk_analysis,
                                  threshold_high: parseFloat(e.target.value)
                                }
                              })
                            }
                          }}
                          disabled={!editingSystemConfig}
                        />
                      </div>
                      <div>
                        <Label htmlFor="criticalThreshold">Critical Risk Threshold</Label>
                        <Input
                          id="criticalThreshold"
                          type="number"
                          step="0.1"
                          min="0"
                          max="1"
                          value={editingSystemConfig ? tempSystemConfig?.risk_analysis.threshold_critical : systemConfig.risk_analysis.threshold_critical}
                          onChange={(e) => {
                            if (editingSystemConfig && tempSystemConfig) {
                              setTempSystemConfig({
                                ...tempSystemConfig,
                                risk_analysis: {
                                  ...tempSystemConfig.risk_analysis,
                                  threshold_critical: parseFloat(e.target.value)
                                }
                              })
                            }
                          }}
                          disabled={!editingSystemConfig}
                        />
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="monitoring" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>System Performance</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span>API Uptime</span>
                    <span className="font-semibold text-green-600">{dashboardData.system_health.api_uptime}%</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Database Health</span>
                    <Badge variant={dashboardData.system_health.database_health === 'healthy' ? 'default' : 'destructive'}>
                      {dashboardData.system_health.database_health.toUpperCase()}
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Cache Hit Rate</span>
                    <span className="font-semibold">{dashboardData.system_health.cache_hit_rate}%</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Error Rate</span>
                    <span className="font-semibold text-green-600">{dashboardData.system_health.error_rate}%</span>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Platform Metrics</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span>Total Jobs</span>
                    <span className="font-semibold">{dashboardData.jobs.total_jobs}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Avg Completion Time</span>
                    <span className="font-semibold">{dashboardData.jobs.avg_completion_time}h</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>System Load</span>
                    <span className="font-semibold">{dashboardData.platform.system_load}%</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>API Health</span>
                    <Badge variant={dashboardData.platform.api_health === 'healthy' ? 'default' : 'destructive'}>
                      {dashboardData.platform.api_health.toUpperCase()}
                    </Badge>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="bigquery-sync" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* BigQuery Status */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Database className="h-5 w-5" />
                  BigQuery Connection Status
                </CardTitle>
              </CardHeader>
              <CardContent>
                {bigqueryStatus ? (
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <span className="font-medium">Status</span>
                      <Badge 
                        variant={bigqueryStatus.bigquery_available ? "default" : "destructive"}
                      >
                        {bigqueryStatus.bigquery_available ? "Connected" : "Disconnected"}
                      </Badge>
                    </div>
                    <div className="space-y-2">
                      <div className="flex justify-between">
                        <span>Project ID</span>
                        <span className="text-sm text-gray-600">{bigqueryStatus.project_id || 'Not configured'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Dataset ID</span>
                        <span className="text-sm text-gray-600">{bigqueryStatus.dataset_id || 'Not configured'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Table ID</span>
                        <span className="text-sm text-gray-600">{bigqueryStatus.table_id || 'Not configured'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Last Sync</span>
                        <span className="text-sm text-gray-600">
                          {bigqueryStatus.last_sync ? new Date(bigqueryStatus.last_sync).toLocaleString() : 'Never'}
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span>Sync Frequency</span>
                        <span className="text-sm text-gray-600">{bigqueryStatus.sync_frequency}</span>
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <Button onClick={validateBigQuery} disabled={loading} size="sm">
                        <Settings className="h-4 w-4 mr-2" />
                        Validate Connection
                      </Button>
                      <Button onClick={triggerDiscovery} disabled={loading} size="sm">
                        <RefreshCw className={`h-4 w-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
                        Trigger Sync
                      </Button>
                    </div>
                  </div>
                ) : (
                  <div className="text-center py-4">
                    <p className="text-gray-500">Loading BigQuery status...</p>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Sync Status */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Activity className="h-5 w-5" />
                  Data Sync Status
                </CardTitle>
              </CardHeader>
              <CardContent>
                {syncStatus ? (
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <span className="font-medium">Overall Status</span>
                      <Badge 
                        variant={syncStatus.status === 'healthy' ? 'default' : 'destructive'}
                      >
                        {syncStatus.status}
                      </Badge>
                    </div>
                    
                    {syncStatus.database && (
                      <div className="space-y-2">
                        <h4 className="font-medium">Database Statistics</h4>
                        <div className="grid grid-cols-2 gap-2 text-sm">
                          <div className="flex justify-between">
                            <span>Total Clusters</span>
                            <span>{syncStatus.database.total_clusters}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Active Clusters</span>
                            <span>{syncStatus.database.active_clusters}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Sync Coverage</span>
                            <span>{syncStatus.database.sync_coverage}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Last Sync</span>
                            <span>
                              {syncStatus.database.last_sync 
                                ? new Date(syncStatus.database.last_sync).toLocaleString() 
                                : 'Never'
                              }
                            </span>
                          </div>
                        </div>
                      </div>
                    )}

                    {syncStatus.bigquery && (
                      <div className="space-y-2">
                        <h4 className="font-medium">BigQuery Sync</h4>
                        <div className="grid grid-cols-2 gap-2 text-sm">
                          <div className="flex justify-between">
                            <span>Status</span>
                            <span>{syncStatus.bigquery.status}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Pending Syncs</span>
                            <span>{syncStatus.bigquery.pending_syncs || 0}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Failed Syncs</span>
                            <span>{syncStatus.bigquery.failed_syncs || 0}</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Total Syncs</span>
                            <span>{syncStatus.bigquery.total_syncs || 0}</span>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="text-center py-4">
                    <p className="text-gray-500">Loading sync status...</p>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Discovery Scheduling */}
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Clock className="h-5 w-5" />
                  Discovery Scheduling
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div>
                      <label className="text-sm font-medium">Schedule Interval (Hours)</label>
                      <Select onValueChange={(value) => scheduleDiscovery(parseInt(value))}>
                        <SelectTrigger>
                          <SelectValue placeholder="Select interval..." />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="1">Every 1 hour</SelectItem>
                          <SelectItem value="3">Every 3 hours</SelectItem>
                          <SelectItem value="6">Every 6 hours (Recommended)</SelectItem>
                          <SelectItem value="12">Every 12 hours</SelectItem>
                          <SelectItem value="24">Every 24 hours</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    
                    <div className="flex items-end">
                      <Button onClick={triggerDiscovery} disabled={loading} className="w-full">
                        <RefreshCw className={`h-4 w-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
                        Trigger Manual Discovery
                      </Button>
                    </div>
                    
                    <div className="flex items-end">
                      <Button onClick={fetchSyncStatus} disabled={loading} variant="outline" className="w-full">
                        <Activity className={`h-4 w-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
                        Refresh Status
                      </Button>
                    </div>
                  </div>

                  {schedulingData && (
                    <Alert>
                      <Clock className="h-4 w-4" />
                      <AlertTitle>Scheduled Discovery Active</AlertTitle>
                      <AlertDescription>
                        Next scheduled run: {new Date(schedulingData.next_scheduled_run).toLocaleString()}
                      </AlertDescription>
                    </Alert>
                  )}

                  <div className="text-sm text-gray-600">
                    <h4 className="font-medium mb-2">Scheduling Features:</h4>
                    <ul className="space-y-1">
                      <li>• Automatic BigQuery data synchronization</li>
                      <li>• Discovery of new upgrade candidates</li>
                      <li>• Priority-based candidate ranking</li>
                      <li>• Configurable intervals and thresholds</li>
                      <li>• Manual override capabilities</li>
                    </ul>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
        </div>
      </div>
    </div>
  )
}
