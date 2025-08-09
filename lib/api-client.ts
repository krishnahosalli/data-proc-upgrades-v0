/**
 * Comprehensive API client for the Dataproc Upgrade Platform
 * Handles all backend communication including dataproc clusters, admin functions, auth, etc.
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface ApiResponse<T> {
  data?: T
  error?: string
  status: number
}

interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  per_page: number
  pages: number
}

// Types for Dataproc Clusters
interface DataprocCluster {
  cluster_id: string
  cluster_name: string
  project_id: string
  region: string
  zone?: string
  network?: string
  subnet?: string
  machine_type?: string
  primary_disk_size_gb?: number
  num_instances?: number
  preemptible_instances?: number
  dataproc_version: string
  spark_version?: string
  hadoop_version?: string
  status: string
  created_at: string
  updated_at: string
  cost_estimate_monthly?: number
  upgrade_priority?: 'low' | 'medium' | 'high' | 'critical'
  risk_score?: number
  last_job_date?: string
  job_count_30d?: number
  labels?: Record<string, string>
}

interface UpgradeCandidate {
  cluster: DataprocCluster
  target_version: string
  current_version: string
  compatibility_score: number
  risk_level: 'low' | 'medium' | 'high'
  estimated_duration_hours: number
  cost_impact: number
  recommended_action: string
  upgrade_benefits: string[]
  potential_issues: string[]
}

interface Job {
  id: string
  name: string
  description?: string
  cluster_id: string
  job_type: 'discovery' | 'analysis' | 'transformation' | 'validation' | 'deployment'
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  priority: 'low' | 'medium' | 'high' | 'critical'
  created_at: string
  started_at?: string
  completed_at?: string
  progress: number
  result?: any
  error_message?: string
  created_by: string
}

interface DashboardStats {
  total_clusters: number
  clusters_requiring_upgrade: number
  active_jobs: number
  completed_jobs_today: number
  total_cost_savings_potential: number
  average_risk_score: number
  last_discovery_run: string
  discovery_frequency: string
}

// Admin Types
interface AdminDashboard {
  discovery: {
    total_clusters: number
    last_sync: string
    sync_frequency: string
    pending_jobs: number
    failed_jobs: number
  }
  jobs: {
    total_jobs: number
    active_jobs: number
    success_rate: number
    avg_completion_time: number
  }
  platform: {
    total_users: number
    active_sessions: number
    api_health: string
    system_load: number
  }
  recent_activities: Array<{
    id: string
    type: string
    description: string
    timestamp: string
    user: string
  }>
  system_health: {
    api_uptime: number
    database_health: string
    cache_hit_rate: number
    error_rate: number
  }
}

interface JobPriorityConfig {
  default_priority: string
  cluster_priority_overrides: Record<string, string>
  auto_priority_rules: Array<{
    condition: string
    priority: string
  }>
}

interface SystemConfig {
  discovery: {
    frequency_hours: number
    bigquery_sync_enabled: boolean
    auto_job_creation: boolean
  }
  notifications: {
    email_enabled: boolean
    slack_enabled: boolean
    webhook_url?: string
  }
  risk_analysis: {
    ai_enabled: boolean
    threshold_high: number
    threshold_critical: number
  }
}

// Pipeline Types
interface PipelineRequest {
  cluster_ids: string[]
  pipeline_type?: string
  auto_proceed?: boolean
  notification_email?: string
  custom_config?: Record<string, any>
}

interface PipelineStatus {
  pipeline_id: string
  status: string
  current_stage: string
  total_stages: number
  completed_stages: number
  cluster_count: number
  started_at: string
  estimated_completion?: string
  errors: string[]
  results: Record<string, any>
}

interface PipelineLog {
  timestamp: string
  level: string
  message: string
  component?: string
  cluster_id?: string
}

interface PipelineStats {
  total_pipelines: number
  running: number
  completed: number
  failed: number
  paused: number
  success_rate: number
  average_duration_minutes: number
}

class ApiClient {
  private baseUrl: string
  private token: string | null = null

  constructor() {
    this.baseUrl = API_BASE_URL
    if (typeof window !== 'undefined') {
      this.token = localStorage.getItem('auth_token')
    }
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    const url = `${this.baseUrl}${endpoint}`
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...((options.headers as Record<string, string>) || {})
    }

    if (this.token) {
      headers.Authorization = `Bearer ${this.token}`
    }

    try {
      const response = await fetch(url, {
        ...options,
        headers
      })

      const data = await response.json()

      return {
        data: response.ok ? data : undefined,
        error: response.ok ? undefined : data.detail || 'An error occurred',
        status: response.status
      }
    } catch (error) {
      return {
        error: error instanceof Error ? error.message : 'Network error',
        status: 0
      }
    }
  }

  setToken(token: string | null) {
    this.token = token
    if (typeof window !== 'undefined') {
      if (token) {
        localStorage.setItem('auth_token', token)
      } else {
        localStorage.removeItem('auth_token')
      }
    }
  }

  // Authentication API
  async login(email: string, password: string) {
    return this.request<{
      access_token: string
      token_type: string
      user: any
    }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({
        username: email,
        password: password
      })
    })
  }

  async logout() {
    return this.request<{ message: string }>('/auth/logout', {
      method: 'POST'
    })
  }

  async register(email: string, password: string, fullName: string) {
    return this.request<{
      access_token: string
      token_type: string
      user: any
    }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({
        email,
        password,
        username: email.split('@')[0],
        full_name: fullName
      })
    })
  }

  async getCurrentUser() {
    return this.request<any>('/auth/me')
  }

  async refreshToken() {
    return this.request<{
      access_token: string
      token_type: string
    }>('/auth/refresh', {
      method: 'POST'
    })
  }

  // Discovery API - Dataproc Clusters
  async getClusters(params: {
    page?: number
    per_page?: number
    search?: string
    region?: string
    status?: string
    upgrade_priority?: string
    needs_upgrade?: boolean
  } = {}) {
    const queryParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== '') {
        queryParams.append(key, value.toString())
      }
    })
    
    return this.request<PaginatedResponse<DataprocCluster>>(
      `/discovery/clusters?${queryParams}`
    )
  }

  async getClusterById(clusterId: string) {
    return this.request<DataprocCluster>(`/discovery/clusters/${clusterId}`)
  }

  async getUpgradeCandidates(params: {
    page?: number
    per_page?: number
    risk_level?: string
    min_compatibility?: number
  } = {}) {
    const queryParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== '') {
        queryParams.append(key, value.toString())
      }
    })
    
    return this.request<PaginatedResponse<UpgradeCandidate>>(
      `/discovery/upgrade-candidates?${queryParams}`
    )
  }

  async getDashboardSummary() {
    return this.request<DashboardStats>('/discovery/dashboard')
  }

  async refreshFromBigQuery() {
    return this.request<{ message: string }>('/discovery/refresh', {
      method: 'POST'
    })
  }

  async createJobsFromClusters(clusterIds: string[], jobType: string = 'analysis') {
    return this.request<{ created_jobs: Job[] }>('/discovery/create-jobs', {
      method: 'POST',
      body: JSON.stringify({ cluster_ids: clusterIds, job_type: jobType })
    })
  }

  // Admin API
  async getAdminDashboard() {
    return this.request<AdminDashboard>('/admin/dashboard')
  }

  async getJobPriorityConfig() {
    return this.request<JobPriorityConfig>('/admin/job-priority-config')
  }

  async updateJobPriorityConfig(config: Partial<JobPriorityConfig>) {
    return this.request<JobPriorityConfig>('/admin/job-priority-config', {
      method: 'PUT',
      body: JSON.stringify(config)
    })
  }

  async getClusterManagement(params: {
    page?: number
    per_page?: number
    search?: string
    status?: string
  } = {}) {
    const queryParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== '') {
        queryParams.append(key, value.toString())
      }
    })
    
    return this.request<{
      clusters: PaginatedResponse<DataprocCluster>
      priority_stats: Record<string, number>
    }>(`/admin/cluster-management?${queryParams}`)
  }

  async updateClusterPriority(clusterId: string, priority: string) {
    return this.request(`/admin/cluster-management/${clusterId}/priority`, {
      method: 'PUT',
      body: JSON.stringify({ priority })
    })
  }

  async getSystemConfig() {
    return this.request<SystemConfig>('/admin/system-config')
  }

  async updateSystemConfig(config: Partial<SystemConfig>) {
    return this.request<SystemConfig>('/admin/system-config', {
      method: 'PUT',
      body: JSON.stringify(config)
    })
  }

  async triggerManualDiscovery(forceRefresh: boolean = true, maxCandidates: number = 100) {
    return this.request<{
      message: string
      bigquery_refresh: any
      discovery_results: any
      timestamp: string
    }>(`/admin/trigger-discovery?force_refresh=${forceRefresh}&max_candidates=${maxCandidates}`, {
      method: 'POST'
    })
  }

  async getUserActivity() {
    return this.request<{
      total_users: number
      active_users_today: number
      recent_logins: Array<{
        user_id: string
        username: string
        last_login: string
        session_count: number
      }>
    }>('/admin/user-activity')
  }

  async scheduleDiscovery(intervalHours: number = 6) {
    return this.request<{
      message: string
      bigquery_sync: any
      discovery_config: any
      next_scheduled_run: string
    }>(`/admin/schedule-discovery?interval_hours=${intervalHours}`, {
      method: 'POST'
    })
  }

  async getSyncStatus() {
    return this.request<{
      bigquery: any
      database: any
      status: string
    }>('/admin/sync-status')
  }

  async getBigQueryStatus() {
    return this.request<{
      bigquery_available: boolean
      project_id: string
      dataset_id: string
      table_id: string
      last_sync: string | null
      sync_frequency: string
      status: string
      pending_syncs: number
      failed_syncs: number
      total_syncs: number
    }>('/admin/bigquery-status')
  }

  async validateBigQueryConnection() {
    return this.request<{
      status: string
      message: string
      dataset_exists?: boolean
      table_exists?: boolean
      project_id?: string
      dataset_id?: string
      table_id?: string
      recommendations?: string[]
    }>('/admin/validate-bigquery', {
      method: 'POST'
    })
  }

  // Pipeline Management Methods
  async startPipeline(request: PipelineRequest) {
    return this.request<{
      pipeline_id: string
      status: string
      message: string
    }>('/pipelines/start', {
      method: 'POST',
      body: JSON.stringify(request)
    })
  }

  async getPipelineStatus(pipelineId: string) {
    return this.request<PipelineStatus>(`/pipelines/${pipelineId}/status`)
  }

  async listPipelines(options?: {
    limit?: number
    offset?: number
    status_filter?: string
  }) {
    const params = new URLSearchParams()
    if (options?.limit) params.append('limit', options.limit.toString())
    if (options?.offset) params.append('offset', options.offset.toString())
    if (options?.status_filter) params.append('status_filter', options.status_filter)
    
    return this.request<PipelineStatus[]>(`/pipelines?${params.toString()}`)
  }

  async pausePipeline(pipelineId: string) {
    return this.request<{
      status: string
      message: string
    }>(`/pipelines/${pipelineId}/pause`, {
      method: 'POST'
    })
  }

  async resumePipeline(pipelineId: string) {
    return this.request<{
      status: string
      message: string
    }>(`/pipelines/${pipelineId}/resume`, {
      method: 'POST'
    })
  }

  async cancelPipeline(pipelineId: string, reason?: string) {
    return this.request<{
      status: string
      message: string
    }>(`/pipelines/${pipelineId}/cancel`, {
      method: 'POST',
      body: reason ? JSON.stringify({ reason }) : undefined
    })
  }

  async getPipelineLogs(pipelineId: string, options?: {
    limit?: number
    level?: string
  }) {
    const params = new URLSearchParams()
    if (options?.limit) params.append('limit', options.limit.toString())
    if (options?.level) params.append('level', options.level)
    
    return this.request<{
      logs: PipelineLog[]
    }>(`/pipelines/${pipelineId}/logs?${params.toString()}`)
  }

  async getPipelineStats() {
    return this.request<PipelineStats>('/pipelines/stats/overview')
  }
}

// Create singleton instance
export const apiClient = new ApiClient()

// Export types
export type {
  DataprocCluster,
  UpgradeCandidate,
  Job,
  DashboardStats,
  AdminDashboard,
  JobPriorityConfig,
  SystemConfig,
  PaginatedResponse,
  ApiResponse,
  PipelineRequest,
  PipelineStatus,
  PipelineLog,
  PipelineStats
}
