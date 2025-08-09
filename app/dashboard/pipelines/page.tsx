"use client";

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { useAuth } from '@/contexts/auth-context';
import { apiClient, type PipelineStatus, type PipelineStats, type PipelineLog } from '@/lib/api-client';
import { 
  Play, 
  Pause, 
  Square, 
  RefreshCw, 
  Clock,
  CheckCircle,
  XCircle,
  AlertCircle,
  Activity,
  TrendingUp,
  Timer,
  Users
} from 'lucide-react';

const statusIcons = {
  running: <Activity className="h-4 w-4 text-blue-500" />,
  completed: <CheckCircle className="h-4 w-4 text-green-500" />,
  failed: <XCircle className="h-4 w-4 text-red-500" />,
  paused: <Pause className="h-4 w-4 text-yellow-500" />,
  cancelled: <Square className="h-4 w-4 text-gray-500" />,
  pending: <Clock className="h-4 w-4 text-orange-500" />
};

const statusColors = {
  running: 'bg-blue-100 text-blue-800',
  completed: 'bg-green-100 text-green-800',
  failed: 'bg-red-100 text-red-800',
  paused: 'bg-yellow-100 text-yellow-800',
  cancelled: 'bg-gray-100 text-gray-800',
  pending: 'bg-orange-100 text-orange-800'
};

export default function PipelinesPage() {
  const { user } = useAuth();
  const [pipelines, setPipelines] = useState<PipelineStatus[]>([]);
  const [stats, setStats] = useState<PipelineStats | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedPipeline, setSelectedPipeline] = useState<PipelineStatus | null>(null);
  const [logs, setLogs] = useState<PipelineLog[]>([]);
  const [filters, setFilters] = useState({
    status: '',
    search: ''
  });

  // Fetch pipelines
  const fetchPipelines = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await apiClient.listPipelines({
        limit: 100,
        status_filter: filters.status || undefined
      });
      
      if (response.error) {
        throw new Error(response.error);
      }
      
      setPipelines(response.data || []);
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch pipelines');
      console.error('Pipeline fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  // Fetch pipeline stats
  const fetchStats = async () => {
    try {
      const response = await apiClient.getPipelineStats();
      
      if (response.error) {
        console.error('Failed to fetch pipeline stats:', response.error);
        return;
      }
      
      setStats(response.data || null);
      
    } catch (err) {
      console.error('Stats fetch error:', err);
    }
  };

  // Fetch pipeline logs
  const fetchLogs = async (pipelineId: string) => {
    try {
      const response = await apiClient.getPipelineLogs(pipelineId, { limit: 100 });
      
      if (response.error) {
        console.error('Failed to fetch logs:', response.error);
        return;
      }
      
      setLogs(response.data?.logs || []);
      
    } catch (err) {
      console.error('Logs fetch error:', err);
    }
  };

  // Pipeline actions
  const pausePipeline = async (pipelineId: string) => {
    try {
      const response = await apiClient.pausePipeline(pipelineId);
      
      if (response.error) {
        throw new Error(response.error);
      }
      
      await fetchPipelines();
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to pause pipeline');
    }
  };

  const resumePipeline = async (pipelineId: string) => {
    try {
      const response = await apiClient.resumePipeline(pipelineId);
      
      if (response.error) {
        throw new Error(response.error);
      }
      
      await fetchPipelines();
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to resume pipeline');
    }
  };

  const cancelPipeline = async (pipelineId: string) => {
    if (!confirm('Are you sure you want to cancel this pipeline?')) {
      return;
    }
    
    try {
      const response = await apiClient.cancelPipeline(pipelineId, 'Cancelled by admin');
      
      if (response.error) {
        throw new Error(response.error);
      }
      
      await fetchPipelines();
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to cancel pipeline');
    }
  };

  // Filter pipelines
  const filteredPipelines = pipelines.filter(pipeline => {
    const matchesStatus = !filters.status || pipeline.status === filters.status;
    const matchesSearch = !filters.search || 
      pipeline.pipeline_id.toLowerCase().includes(filters.search.toLowerCase()) ||
      pipeline.current_stage.toLowerCase().includes(filters.search.toLowerCase());
    
    return matchesStatus && matchesSearch;
  });

  // Auto-refresh
  useEffect(() => {
    fetchPipelines();
    fetchStats();
    
    const interval = setInterval(() => {
      fetchPipelines();
      fetchStats();
    }, 10000); // Refresh every 10 seconds
    
    return () => clearInterval(interval);
  }, [filters.status]);

  // Format duration
  const formatDuration = (startTime: string, endTime?: string) => {
    const start = new Date(startTime);
    const end = endTime ? new Date(endTime) : new Date();
    const diffMs = end.getTime() - start.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    
    if (diffMins < 60) {
      return `${diffMins}m`;
    }
    
    const hours = Math.floor(diffMins / 60);
    const mins = diffMins % 60;
    
    return `${hours}h ${mins}m`;
  };

  if (!user?.permissions?.includes('admin.pipelines.view')) {
    return (
      <Alert>
        <AlertCircle className="h-4 w-4" />
        <AlertDescription>
          You don't have permission to view pipeline management.
        </AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Pipeline Management</h1>
          <p className="text-muted-foreground">
            Monitor and manage upgrade pipelines
          </p>
        </div>
        <Button onClick={fetchPipelines} disabled={loading}>
          <RefreshCw className={`mr-2 h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </Button>
      </div>

      {error && (
        <Alert className="border-red-200">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {/* Stats Cards */}
      {stats && (
        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Pipelines</CardTitle>
              <Activity className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.total_pipelines}</div>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Running</CardTitle>
              <Play className="h-4 w-4 text-blue-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-blue-600">{stats.running}</div>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Success Rate</CardTitle>
              <TrendingUp className="h-4 w-4 text-green-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-green-600">{stats.success_rate.toFixed(1)}%</div>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Avg Duration</CardTitle>
              <Timer className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{Math.round(stats.average_duration_minutes)}m</div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle>Filters</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="text-sm font-medium mb-2 block">Status</label>
              <Select value={filters.status} onValueChange={(value) => setFilters(prev => ({ ...prev, status: value }))}>
                <SelectTrigger>
                  <SelectValue placeholder="All statuses" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All statuses</SelectItem>
                  <SelectItem value="running">Running</SelectItem>
                  <SelectItem value="completed">Completed</SelectItem>
                  <SelectItem value="failed">Failed</SelectItem>
                  <SelectItem value="paused">Paused</SelectItem>
                  <SelectItem value="cancelled">Cancelled</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div>
              <label className="text-sm font-medium mb-2 block">Search</label>
              <Input
                placeholder="Search pipelines..."
                value={filters.search}
                onChange={(e) => setFilters(prev => ({ ...prev, search: e.target.value }))}
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Pipelines Table */}
      <Card>
        <CardHeader>
          <CardTitle>Pipelines ({filteredPipelines.length})</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Pipeline ID</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Stage</TableHead>
                <TableHead>Progress</TableHead>
                <TableHead>Clusters</TableHead>
                <TableHead>Duration</TableHead>
                <TableHead>Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredPipelines.map((pipeline) => (
                <TableRow key={pipeline.pipeline_id}>
                  <TableCell className="font-mono text-sm">
                    {pipeline.pipeline_id.slice(0, 8)}...
                  </TableCell>
                  <TableCell>
                    <Badge className={statusColors[pipeline.status as keyof typeof statusColors]}>
                      <span className="flex items-center gap-1">
                        {statusIcons[pipeline.status as keyof typeof statusIcons]}
                        {pipeline.status}
                      </span>
                    </Badge>
                  </TableCell>
                  <TableCell>{pipeline.current_stage}</TableCell>
                  <TableCell>
                    <div className="flex items-center space-x-2">
                      <div className="w-24 bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-blue-600 h-2 rounded-full" 
                          style={{ width: `${(pipeline.completed_stages / pipeline.total_stages) * 100}%` }}
                        />
                      </div>
                      <span className="text-sm text-muted-foreground">
                        {pipeline.completed_stages}/{pipeline.total_stages}
                      </span>
                    </div>
                  </TableCell>
                  <TableCell>{pipeline.cluster_count}</TableCell>
                  <TableCell>{formatDuration(pipeline.started_at)}</TableCell>
                  <TableCell>
                    <div className="flex items-center space-x-2">
                      {pipeline.status === 'running' && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => pausePipeline(pipeline.pipeline_id)}
                        >
                          <Pause className="h-3 w-3" />
                        </Button>
                      )}
                      
                      {pipeline.status === 'paused' && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => resumePipeline(pipeline.pipeline_id)}
                        >
                          <Play className="h-3 w-3" />
                        </Button>
                      )}
                      
                      {['running', 'paused'].includes(pipeline.status) && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => cancelPipeline(pipeline.pipeline_id)}
                        >
                          <Square className="h-3 w-3" />
                        </Button>
                      )}
                      
                      <Dialog>
                        <DialogTrigger asChild>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => {
                              setSelectedPipeline(pipeline);
                              fetchLogs(pipeline.pipeline_id);
                            }}
                          >
                            Logs
                          </Button>
                        </DialogTrigger>
                        <DialogContent className="max-w-4xl max-h-[80vh]">
                          <DialogHeader>
                            <DialogTitle>Pipeline Logs</DialogTitle>
                            <DialogDescription>
                              Logs for pipeline {pipeline.pipeline_id}
                            </DialogDescription>
                          </DialogHeader>
                          <div className="max-h-96 overflow-y-auto">
                            {logs.length > 0 ? (
                              <div className="space-y-2">
                                {logs.map((log, index) => (
                                  <div
                                    key={index}
                                    className="text-sm p-2 bg-gray-50 rounded border-l-4 border-gray-200"
                                  >
                                    <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                                      <span>{new Date(log.timestamp).toLocaleString()}</span>
                                      <Badge variant="outline" className="text-xs">
                                        {log.level}
                                      </Badge>
                                    </div>
                                    <div className="font-mono">{log.message}</div>
                                    {log.component && (
                                      <div className="text-xs text-gray-500 mt-1">
                                        Component: {log.component}
                                      </div>
                                    )}
                                  </div>
                                ))}
                              </div>
                            ) : (
                              <div className="text-center text-gray-500 py-8">
                                No logs available
                              </div>
                            )}
                          </div>
                        </DialogContent>
                      </Dialog>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          
          {filteredPipelines.length === 0 && !loading && (
            <div className="text-center text-gray-500 py-8">
              No pipelines found
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
