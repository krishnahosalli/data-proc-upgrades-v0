"use client";

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { 
  Settings, 
  Activity,
  CheckCircle,
  AlertCircle,
  Clock,
  TrendingUp,
  RefreshCw
} from "lucide-react";

interface AdminDashboardData {
  approval_system: {
    status: string;
    total_requests: number;
    pending_requests: number;
    avg_response_time: number;
    sla_compliance: number;
  };
  ai_risk_analysis: {
    enabled: boolean;
    success_rate: number;
    avg_analysis_time: number;
    recommendations_generated: number;
  };
  enterprise_auth: {
    sso_providers: string[];
    rbac_enabled: boolean;
    active_sessions: number;
    permission_checks_today: number;
  };
  system_health: {
    api_uptime: number;
    database_health: string;
    cache_hit_rate: number;
    error_rate: number;
  };
}

export default function Step6AdminDashboard() {
  const [data, setData] = useState<AdminDashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  // Fetch dashboard data
  const fetchDashboardData = async () => {
    try {
      // In a real implementation, this would call multiple API endpoints
      // For now, return mock data
      const mockData: AdminDashboardData = {
        approval_system: {
          status: "operational",
          total_requests: 342,
          pending_requests: 8,
          avg_response_time: 4.2,
          sla_compliance: 94.5
        },
        ai_risk_analysis: {
          enabled: true,
          success_rate: 97.3,
          avg_analysis_time: 2.1,
          recommendations_generated: 156
        },
        enterprise_auth: {
          sso_providers: ["Okta", "Azure AD"],
          rbac_enabled: true,
          active_sessions: 23,
          permission_checks_today: 1247
        },
        system_health: {
          api_uptime: 99.9,
          database_health: "healthy",
          cache_hit_rate: 89.2,
          error_rate: 0.1
        }
      };
      
      setData(mockData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard data');
    }
  };

  const refreshData = async () => {
    setRefreshing(true);
    await fetchDashboardData();
    setRefreshing(false);
  };

  useEffect(() => {
    const loadData = async () => {
      setLoading(true);
      await fetchDashboardData();
      setLoading(false);
    };
    loadData();
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <h1 className="text-3xl font-bold">Step 6 Admin Dashboard</h1>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[...Array(6)].map((_, i) => (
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
    );
  }

  if (error || !data) {
    return (
      <div className="flex items-center justify-center h-64">
        <Card className="p-6 text-center">
          <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">Unable to Load Dashboard</h3>
          <p className="text-gray-600 mb-4">{error || 'Dashboard data is not available'}</p>
          <Button onClick={fetchDashboardData}>Retry</Button>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Step 6: Approval Workflow Admin</h1>
        <div className="flex space-x-2">
          <Button
            onClick={refreshData}
            disabled={refreshing}
            variant="outline"
            size="sm"
          >
            <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
          <Button size="sm">
            <Settings className="w-4 h-4 mr-2" />
            Settings
          </Button>
        </div>
      </div>

      {/* System Status Overview */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <Activity className="h-5 w-5 text-green-500" />
              <span className="text-sm font-medium text-gray-600">System Status</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold text-green-600">Operational</div>
              <div className="text-sm text-gray-500">
                {data.system_health.api_uptime}% uptime
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <CheckCircle className="h-5 w-5 text-blue-500" />
              <span className="text-sm font-medium text-gray-600">Active Requests</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold">{data.approval_system.pending_requests}</div>
              <div className="text-sm text-gray-500">
                {data.approval_system.total_requests} total
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <Clock className="h-5 w-5 text-orange-500" />
              <span className="text-sm font-medium text-gray-600">Avg Response</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold">{data.approval_system.avg_response_time}h</div>
              <div className="text-sm text-gray-500">
                {data.approval_system.sla_compliance}% SLA compliance
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <Settings className="h-5 w-5 text-purple-500" />
              <span className="text-sm font-medium text-gray-600">Active Sessions</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold">{data.enterprise_auth.active_sessions}</div>
              <div className="text-sm text-gray-500">
                {data.enterprise_auth.permission_checks_today} auth checks
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Feature Details */}
      <Tabs defaultValue="approval-system" className="space-y-4">
        <TabsList>
          <TabsTrigger value="approval-system">Approval System</TabsTrigger>
          <TabsTrigger value="ai-analysis">AI Risk Analysis</TabsTrigger>
          <TabsTrigger value="enterprise-auth">Enterprise Auth</TabsTrigger>
          <TabsTrigger value="system-health">System Health</TabsTrigger>
        </TabsList>

        <TabsContent value="approval-system" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Approval Workflow Status</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span>System Status</span>
                    <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                      {data.approval_system.status.toUpperCase()}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Total Requests</span>
                    <span className="font-semibold">{data.approval_system.total_requests}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Pending Requests</span>
                    <span className="font-semibold">{data.approval_system.pending_requests}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Avg Response Time</span>
                    <span className="font-semibold">{data.approval_system.avg_response_time}h</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>SLA Compliance</span>
                    <span className="font-semibold">{data.approval_system.sla_compliance}%</span>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Quick Actions</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <Button className="w-full justify-start">
                    <Activity className="w-4 h-4 mr-2" />
                    View Pending Approvals
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <TrendingUp className="w-4 h-4 mr-2" />
                    Approval Analytics
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <Settings className="w-4 h-4 mr-2" />
                    Configure Workflow
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="ai-analysis" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>AI Risk Analysis Status</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span>AI Analysis Enabled</span>
                    <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                      {data.ai_risk_analysis.enabled ? 'ENABLED' : 'DISABLED'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Success Rate</span>
                    <span className="font-semibold">{data.ai_risk_analysis.success_rate}%</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Avg Analysis Time</span>
                    <span className="font-semibold">{data.ai_risk_analysis.avg_analysis_time}s</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Recommendations Generated</span>
                    <span className="font-semibold">{data.ai_risk_analysis.recommendations_generated}</span>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>AI Configuration</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <Button className="w-full justify-start">
                    <Settings className="w-4 h-4 mr-2" />
                    Configure AI Models
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <Activity className="w-4 h-4 mr-2" />
                    View Analysis History
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <TrendingUp className="w-4 h-4 mr-2" />
                    AI Performance Metrics
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="enterprise-auth" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Enterprise Authentication</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span>RBAC Enabled</span>
                    <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                      {data.enterprise_auth.rbac_enabled ? 'ENABLED' : 'DISABLED'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>SSO Providers</span>
                    <div className="flex space-x-1">
                      {data.enterprise_auth.sso_providers.map((provider, index) => (
                        <span key={index} className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                          {provider}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Active Sessions</span>
                    <span className="font-semibold">{data.enterprise_auth.active_sessions}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Permission Checks Today</span>
                    <span className="font-semibold">{data.enterprise_auth.permission_checks_today}</span>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Security Management</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <Button className="w-full justify-start">
                    <Settings className="w-4 h-4 mr-2" />
                    Manage SSO Providers
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <Settings className="w-4 h-4 mr-2" />
                    Configure RBAC
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <Activity className="w-4 h-4 mr-2" />
                    View Audit Logs
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="system-health" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>System Performance</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span>API Uptime</span>
                    <span className="font-semibold text-green-600">{data.system_health.api_uptime}%</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Database Health</span>
                    <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                      {data.system_health.database_health.toUpperCase()}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Cache Hit Rate</span>
                    <span className="font-semibold">{data.system_health.cache_hit_rate}%</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span>Error Rate</span>
                    <span className="font-semibold text-green-600">{data.system_health.error_rate}%</span>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>System Operations</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <Button className="w-full justify-start">
                    <Activity className="w-4 h-4 mr-2" />
                    View System Logs
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <TrendingUp className="w-4 h-4 mr-2" />
                    Performance Metrics
                  </Button>
                  <Button className="w-full justify-start" variant="outline">
                    <Settings className="w-4 h-4 mr-2" />
                    System Configuration
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>

      {/* Alerts */}
      <div className="space-y-4">
        <h3 className="text-lg font-semibold">System Alerts</h3>
        <Alert>
          <CheckCircle className="h-4 w-4" />
          <AlertDescription>
            All Step 6 systems are operational. Approval workflow is processing requests normally.
          </AlertDescription>
        </Alert>
      </div>
    </div>
  );
}
