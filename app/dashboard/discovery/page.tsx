"use client";

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useAuth } from '@/contexts/auth-context';
import { apiClient } from '@/lib/api-client';
import { 
  RefreshCw, 
  Search, 
  Filter, 
  AlertCircle,
  TrendingUp,
  Zap,
  Clock
} from 'lucide-react';

interface UpgradeCandidate {
  cluster_id: string;
  cluster_name: string;
  project_id: string;
  current_version: string;
  recommended_version: string;
  upgrade_priority: string;
  priority_score: number;
  cost_impact: number;
  estimated_annual_cost: number;
  efficiency_vcores: number;
  efficiency_memory: number;
  cluster_opinion: string;
  cluster_type: string;
  is_active: boolean;
  team: string;
  region: string;
  app_id: string;
  app_name: string;
  upgrade_notes: string;
  breaking_changes: boolean;
  requires_manual_review: boolean;
}

interface DiscoverySummary {
  critical_upgrades: number;
  high_priority: number;
  medium_priority: number;
  low_priority: number;
  total_estimated_cost: number;
  total_annual_cost_impact: number;
  version_distribution: Record<string, number>;
  efficiency_categories: Record<string, number>;
  active_clusters: number;
  recommendations: {
    focus_on_critical: boolean;
    immediate_action_needed: boolean;
    efficiency_improvements_available: boolean;
    high_cost_candidates: number;
    urgent_1x_upgrades: number;
  };
}

export default function DiscoveryPage() {
  const { user } = useAuth();
  const [candidates, setCandidates] = useState<UpgradeCandidate[]>([]);
  const [summary, setSummary] = useState<DiscoverySummary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedCandidates, setSelectedCandidates] = useState<string[]>([]);
  const [filters, setFilters] = useState({
    project: '',
    priority: '',
    version: '',
    search: ''
  });

  // Fetch upgrade candidates from real API
  const fetchCandidates = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Use the API client to get upgrade candidates
      const response = await apiClient.getUpgradeCandidates({
        page: 1,
        per_page: 100,
        risk_level: filters.priority.toLowerCase() || undefined,
        min_compatibility: 0
      });
      
      if (response.error) {
        throw new Error(response.error);
      }
      
      // Transform API response to match our interface
      const transformedCandidates = response.data?.items.map(candidate => ({
        cluster_id: candidate.cluster.cluster_id,
        cluster_name: candidate.cluster.cluster_name,
        project_id: candidate.cluster.project_id,
        current_version: candidate.current_version,
        recommended_version: candidate.target_version,
        upgrade_priority: candidate.risk_level.toUpperCase(),
        priority_score: candidate.compatibility_score,
        cost_impact: candidate.cost_impact,
        estimated_annual_cost: candidate.cluster.cost_estimate_monthly ? candidate.cluster.cost_estimate_monthly * 12 : 0,
        efficiency_vcores: 0,
        efficiency_memory: 0,
        cluster_opinion: 'UNKNOWN',
        cluster_type: 'STANDARD',
        is_active: candidate.cluster.status === 'RUNNING',
        team: candidate.cluster.labels?.team || 'Unknown',
        region: candidate.cluster.region,
        app_id: candidate.cluster.labels?.app_id || '',
        app_name: candidate.cluster.labels?.app_name || '',
        upgrade_notes: candidate.recommended_action,
        breaking_changes: candidate.potential_issues.length > 0,
        requires_manual_review: candidate.risk_level === 'high'
      })) || [];
      
      setCandidates(transformedCandidates);
      
      // Generate summary from candidates
      const summaryData: DiscoverySummary = {
        critical_upgrades: transformedCandidates.filter(c => c.upgrade_priority === 'CRITICAL').length,
        high_priority: transformedCandidates.filter(c => c.upgrade_priority === 'HIGH').length,
        medium_priority: transformedCandidates.filter(c => c.upgrade_priority === 'MEDIUM').length,
        low_priority: transformedCandidates.filter(c => c.upgrade_priority === 'LOW').length,
        total_estimated_cost: transformedCandidates.reduce((sum, c) => sum + c.cost_impact, 0),
        total_annual_cost_impact: transformedCandidates.reduce((sum, c) => sum + c.estimated_annual_cost, 0),
        version_distribution: {},
        efficiency_categories: {},
        active_clusters: transformedCandidates.filter(c => c.is_active).length,
        recommendations: {
          focus_on_critical: transformedCandidates.filter(c => c.upgrade_priority === 'CRITICAL').length > 0,
          immediate_action_needed: transformedCandidates.filter(c => c.upgrade_priority === 'CRITICAL').length > 0,
          efficiency_improvements_available: true,
          high_cost_candidates: transformedCandidates.filter(c => c.cost_impact > 1000).length,
          urgent_1x_upgrades: transformedCandidates.filter(c => c.current_version.startsWith('1.')).length
        }
      };
      
      setSummary(summaryData);
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch candidates');
      console.error('Discovery error:', err);
    } finally {
      setLoading(false);
    }
  };

  // Create jobs from selected clusters
  const createJobsFromSelection = async () => {
    if (selectedCandidates.length === 0) {
      alert('Please select at least one cluster to create jobs');
      return;
    }

    try {
      setLoading(true);
      
      const response = await apiClient.createJobsFromClusters(selectedCandidates, 'analysis');
      
      if (response.error) {
        throw new Error(response.error);
      }
      
      const result = response.data;
      alert(`Successfully created ${result?.created_jobs.length || 0} jobs from ${selectedCandidates.length} selected clusters`);
      setSelectedCandidates([]);
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create jobs');
      console.error('Job creation error:', err);
    } finally {
      setLoading(false);
    }
  };

  // Start automated pipeline for selected clusters
  const startAutomatedPipeline = async () => {
    if (selectedCandidates.length === 0) {
      alert('Please select at least one cluster to start the pipeline');
      return;
    }

    if (!confirm(`Start automated upgrade pipeline for ${selectedCandidates.length} clusters? This will run analysis, transformation, validation, and create PRs automatically.`)) {
      return;
    }

    try {
      setLoading(true);
      
      const response = await apiClient.startPipeline({
        cluster_ids: selectedCandidates,
        pipeline_type: 'full',
        auto_proceed: true,
        notification_email: user?.email
      });
      
      if (response.error) {
        throw new Error(response.error);
      }
      
      const result = response.data;
      alert(`Pipeline started successfully! Pipeline ID: ${result?.pipeline_id}. You can monitor progress in the Pipelines page.`);
      setSelectedCandidates([]);
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start pipeline');
      console.error('Pipeline start error:', err);
    } finally {
      setLoading(false);
    }
  };

  // Refresh data from BigQuery
  const refreshFromBigQuery = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await apiClient.refreshFromBigQuery();
      
      if (response.error) {
        throw new Error(response.error);
      }
      
      await fetchCandidates();
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to refresh data');
      console.error('Refresh error:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCandidates();
  }, []);

  const getPriorityBadge = (priority: string) => {
    const styles = {
      CRITICAL: 'bg-red-500 text-white',
      HIGH: 'bg-orange-500 text-white',
      MEDIUM: 'bg-yellow-500 text-black',
      LOW: 'bg-blue-500 text-white'
    };
    return (
      <span className={`px-2 py-1 rounded text-xs font-medium ${styles[priority as keyof typeof styles] || 'bg-gray-500 text-white'}`}>
        {priority}
      </span>
    );
  };

  const getEfficiencyBadge = (opinion: string) => {
    const styles = {
      'VERY-POOR': 'bg-red-100 text-red-800',
      'POOR': 'bg-orange-100 text-orange-800',
      'INEFFICIENT': 'bg-yellow-100 text-yellow-800',
      'OPTIMAL': 'bg-green-100 text-green-800',
      'EFFICIENT': 'bg-blue-100 text-blue-800'
    };
    return (
      <span className={`px-2 py-1 rounded text-xs ${styles[opinion as keyof typeof styles] || 'bg-gray-100 text-gray-800'}`}>
        {opinion}
      </span>
    );
  };

  const filteredCandidates = candidates.filter(candidate => {
    if (filters.search && !candidate.cluster_name.toLowerCase().includes(filters.search.toLowerCase()) &&
        !candidate.project_id.toLowerCase().includes(filters.search.toLowerCase())) {
      return false;
    }
    if (filters.priority && candidate.upgrade_priority !== filters.priority) {
      return false;
    }
    if (filters.project && candidate.project_id !== filters.project) {
      return false;
    }
    return true;
  });

  return (
    <div className="p-6 space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Upgrade Discovery</h1>
          <p className="text-gray-600">Discover and prioritize Dataproc clusters for version upgrades</p>
        </div>
        <div className="flex gap-2">
          <Button onClick={refreshFromBigQuery} disabled={loading} variant="outline">
            <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
            Sync BigQuery
          </Button>
          <Button onClick={fetchCandidates} disabled={loading}>
            <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
          {selectedCandidates.length > 0 && (
            <div className="flex space-x-2">
              <Button onClick={createJobsFromSelection} disabled={loading} variant="outline">
                Create {selectedCandidates.length} Jobs
              </Button>
              {user?.permissions?.includes('admin.pipelines.manage') && (
                <Button onClick={startAutomatedPipeline} disabled={loading}>
                  <Zap className="w-4 h-4 mr-2" />
                  Start Pipeline ({selectedCandidates.length})
                </Button>
              )}
            </div>
          )}
        </div>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Filter className="h-4 w-4" />
            Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div>
              <label className="text-sm font-medium">Search</label>
              <Input
                placeholder="Search clusters or projects..."
                value={filters.search}
                onChange={(e) => setFilters({...filters, search: e.target.value})}
              />
            </div>
            <div>
              <label className="text-sm font-medium">Priority</label>
              <Select value={filters.priority} onValueChange={(value) => setFilters({...filters, priority: value})}>
                <SelectTrigger>
                  <SelectValue placeholder="All priorities" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All priorities</SelectItem>
                  <SelectItem value="CRITICAL">Critical</SelectItem>
                  <SelectItem value="HIGH">High</SelectItem>
                  <SelectItem value="MEDIUM">Medium</SelectItem>
                  <SelectItem value="LOW">Low</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="text-sm font-medium">Project</label>
              <Input
                placeholder="Filter by project..."
                value={filters.project}
                onChange={(e) => setFilters({...filters, project: e.target.value})}
              />
            </div>
            <div className="flex items-end">
              <Button 
                variant="outline" 
                onClick={() => setFilters({project: '', priority: '', version: '', search: ''})}
              >
                Clear Filters
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {summary && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Critical Upgrades</CardTitle>
              <AlertCircle className="h-4 w-4 text-red-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-red-600">{summary.critical_upgrades}</div>
              <p className="text-xs text-muted-foreground">Immediate action required</p>
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">High Priority</CardTitle>
              <TrendingUp className="h-4 w-4 text-orange-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-orange-600">{summary.high_priority}</div>
              <p className="text-xs text-muted-foreground">Recommended upgrades</p>
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Cost Impact</CardTitle>
              <TrendingUp className="h-4 w-4 text-green-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">${summary.total_estimated_cost.toFixed(2)}</div>
              <p className="text-xs text-muted-foreground">Annual: ${summary.total_annual_cost_impact.toFixed(2)}</p>
            </CardContent>
          </Card>
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Active Clusters</CardTitle>
              <Zap className="h-4 w-4 text-blue-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{summary.active_clusters}</div>
              <p className="text-xs text-muted-foreground">Currently running</p>
            </CardContent>
          </Card>
        </div>
      )}

      {summary?.recommendations && (
        <Card>
          <CardHeader>
            <CardTitle>Recommendations</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {summary.recommendations.immediate_action_needed && (
                <Alert>
                  <AlertCircle className="h-4 w-4" />
                  <AlertDescription>
                    <strong>Immediate Action Required:</strong> {summary.recommendations.urgent_1x_upgrades} clusters running unsupported 1.x versions
                  </AlertDescription>
                </Alert>
              )}
              {summary.recommendations.efficiency_improvements_available && (
                <div className="p-3 bg-blue-50 rounded-lg">
                  <p className="text-sm">
                    <strong>Efficiency Opportunity:</strong> Multiple clusters with poor efficiency detected. 
                    Upgrading could reduce costs significantly.
                  </p>
                </div>
              )}
              {summary.recommendations.high_cost_candidates > 0 && (
                <div className="p-3 bg-green-50 rounded-lg">
                  <p className="text-sm">
                    <strong>High Impact:</strong> {summary.recommendations.high_cost_candidates} high-cost clusters 
                    identified for maximum savings potential.
                  </p>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>
            Upgrade Candidates ({filteredCandidates.length}
            {filteredCandidates.length !== candidates.length && ` of ${candidates.length}`})
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="flex items-center justify-center h-32">
              <RefreshCw className="w-8 h-8 animate-spin" />
              <span className="ml-2">Discovering upgrade candidates...</span>
            </div>
          ) : filteredCandidates.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              No upgrade candidates found. Try refreshing or adjusting filters.
            </div>
          ) : (
            <div className="space-y-3">
              {filteredCandidates.map((candidate) => (
                <div key={candidate.cluster_id} 
                     className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50">
                  <div className="flex items-center space-x-4">
                    <input
                      type="checkbox"
                      checked={selectedCandidates.indexOf(candidate.cluster_id) !== -1}
                      onChange={(e) => {
                        if (e.target.checked) {
                          setSelectedCandidates([...selectedCandidates, candidate.cluster_id]);
                        } else {
                          setSelectedCandidates(selectedCandidates.filter(id => id !== candidate.cluster_id));
                        }
                      }}
                      className="rounded"
                    />
                    <div>
                      <h3 className="font-semibold">{candidate.cluster_name}</h3>
                      <p className="text-sm text-gray-600">
                        {candidate.project_id} • {candidate.region} • {candidate.team}
                      </p>
                      <p className="text-xs text-gray-500">
                        {candidate.app_name || candidate.app_id}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center space-x-4">
                    <div className="text-right">
                      <div className="text-sm font-medium">
                        {candidate.current_version} → {candidate.recommended_version}
                      </div>
                      <div className="text-xs text-gray-500">
                        Score: {candidate.priority_score}/100
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-sm font-medium">
                        ${candidate.cost_impact.toFixed(2)}
                      </div>
                      <div className="text-xs text-gray-500">
                        Annual: ${candidate.estimated_annual_cost.toFixed(2)}
                      </div>
                    </div>
                    <div className="flex flex-col space-y-1">
                      {getPriorityBadge(candidate.upgrade_priority)}
                      {getEfficiencyBadge(candidate.cluster_opinion)}
                    </div>
                    <div className="flex items-center space-x-2">
                      {candidate.is_active && (
                        <span className="px-2 py-1 bg-green-100 text-green-800 rounded text-xs">
                          Active
                        </span>
                      )}
                      {candidate.breaking_changes && (
                        <span className="px-2 py-1 bg-red-100 text-red-800 rounded text-xs">
                          Breaking
                        </span>
                      )}
                      {candidate.requires_manual_review && (
                        <span className="px-2 py-1 bg-yellow-100 text-yellow-800 rounded text-xs">
                          Manual Review
                        </span>
                      )}
                    </div>
                    <span className="text-gray-400">›</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}