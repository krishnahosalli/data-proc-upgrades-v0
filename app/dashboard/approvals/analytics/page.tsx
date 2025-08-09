"use client";

import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { 
  TrendingUp, 
  Clock, 
  Activity, 
  AlertCircle,
  CheckCircle,
  Calendar,
  Filter
} from "lucide-react";

interface ApprovalAnalytics {
  overview: {
    total_requests: number;
    pending_count: number;
    approved_count: number;
    rejected_count: number;
    avg_approval_time: number;
    approval_rate: number;
  };
  trends: {
    weekly_requests: Array<{ week: string; count: number }>;
    approval_times: Array<{ date: string; avg_time: number }>;
    approval_rates: Array<{ month: string; rate: number }>;
  };
  breakdown: {
    by_type: Record<string, number>;
    by_risk_level: Record<string, number>;
    by_approver: Array<{ name: string; count: number; avg_time: number }>;
  };
  performance: {
    sla_compliance: number;
    escalation_rate: number;
    rework_rate: number;
    user_satisfaction: number;
  };
}

export default function ApprovalAnalyticsPage() {
  const [analytics, setAnalytics] = useState<ApprovalAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [timeRange, setTimeRange] = useState('30d');

  // Fetch analytics data
  const fetchAnalytics = async () => {
    try {
      const response = await fetch(`/api/validation/approval-requests/analytics?timeRange=${timeRange}`);
      if (!response.ok) throw new Error('Failed to fetch analytics');
      
      const data = await response.json();
      setAnalytics(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load analytics');
    }
  };

  useEffect(() => {
    const loadData = async () => {
      setLoading(true);
      await fetchAnalytics();
      setLoading(false);
    };
    loadData();
  }, [timeRange]);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <h1 className="text-3xl font-bold">Approval Analytics</h1>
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
    );
  }

  if (error || !analytics) {
    return (
      <div className="flex items-center justify-center h-64">
        <Card className="p-6 text-center">
          <AlertCircle className="h-12 w-12 text-yellow-500 mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">Unable to Load Analytics</h3>
          <p className="text-gray-600 mb-4">{error || 'Analytics data is not available'}</p>
          <Button onClick={fetchAnalytics}>Retry</Button>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Approval Analytics</h1>
        <div className="flex space-x-2">
          <Button
            variant={timeRange === '7d' ? 'default' : 'outline'}
            onClick={() => setTimeRange('7d')}
            size="sm"
          >
            7 Days
          </Button>
          <Button
            variant={timeRange === '30d' ? 'default' : 'outline'}
            onClick={() => setTimeRange('30d')}
            size="sm"
          >
            30 Days
          </Button>
          <Button
            variant={timeRange === '90d' ? 'default' : 'outline'}
            onClick={() => setTimeRange('90d')}
            size="sm"
          >
            90 Days
          </Button>
        </div>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <Activity className="h-5 w-5 text-blue-500" />
              <span className="text-sm font-medium text-gray-600">Total Requests</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold">{analytics.overview.total_requests}</div>
              <div className="text-sm text-gray-500">
                {analytics.overview.pending_count} pending
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <Clock className="h-5 w-5 text-orange-500" />
              <span className="text-sm font-medium text-gray-600">Avg. Approval Time</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold">{analytics.overview.avg_approval_time}h</div>
              <div className="text-sm text-gray-500">
                {analytics.performance.sla_compliance}% SLA compliance
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <TrendingUp className="h-5 w-5 text-green-500" />
              <span className="text-sm font-medium text-gray-600">Approval Rate</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold">{analytics.overview.approval_rate}%</div>
              <div className="text-sm text-green-600">
                {analytics.overview.approved_count} approved
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center space-x-2">
              <AlertCircle className="h-5 w-5 text-red-500" />
              <span className="text-sm font-medium text-gray-600">Escalation Rate</span>
            </div>
            <div className="mt-2">
              <div className="text-2xl font-bold">{analytics.performance.escalation_rate}%</div>
              <div className="text-sm text-red-600">
                {analytics.overview.rejected_count} rejected
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Breakdown Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Approval Type Breakdown */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <div className="h-5 w-5 bg-gray-300 rounded-full" />
              <span>Requests by Type</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {Object.keys(analytics.breakdown.by_type).map((type) => {
                const count = analytics.breakdown.by_type[type];
                return (
                  <div key={type} className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <span className="capitalize">{type.replace('_', ' ')}</span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <div className="text-sm font-medium">{count}</div>
                      <div className="w-16 bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-blue-500 h-2 rounded-full" 
                          style={{ width: `${(count / analytics.overview.total_requests) * 100}%` }}
                        />
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>

        {/* Risk Level Breakdown */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <AlertCircle className="h-5 w-5" />
              <span>Requests by Risk Level</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {Object.keys(analytics.breakdown.by_risk_level).map((risk) => {
                const count = analytics.breakdown.by_risk_level[risk];
                const color = risk === 'high' ? 'red' : risk === 'medium' ? 'yellow' : 'green';
                return (
                  <div key={risk} className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-${color}-100 text-${color}-800`}>
                        {risk.toUpperCase()}
                      </span>
                    </div>
                    <div className="flex items-center space-x-2">
                      <div className="text-sm font-medium">{count}</div>
                      <div className="w-16 bg-gray-200 rounded-full h-2">
                        <div 
                          className={`bg-${color}-500 h-2 rounded-full`}
                          style={{ width: `${(count / analytics.overview.total_requests) * 100}%` }}
                        />
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Approver Performance */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Activity className="h-5 w-5" />
            <span>Approver Performance</span>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-2 font-medium">Approver</th>
                  <th className="text-right py-2 font-medium">Requests</th>
                  <th className="text-right py-2 font-medium">Avg. Time</th>
                  <th className="text-right py-2 font-medium">Performance</th>
                </tr>
              </thead>
              <tbody>
                {analytics.breakdown.by_approver.slice(0, 10).map((approver, index) => (
                  <tr key={index} className="border-b">
                    <td className="py-3">{approver.name}</td>
                    <td className="text-right py-3">{approver.count}</td>
                    <td className="text-right py-3">{approver.avg_time}h</td>
                    <td className="text-right py-3">
                      {approver.avg_time <= 24 ? (
                        <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                          Excellent
                        </span>
                      ) : approver.avg_time <= 48 ? (
                        <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                          Good
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-red-100 text-red-800">
                          Needs Improvement
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Performance Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardContent className="p-6 text-center">
            <CheckCircle className="h-8 w-8 text-green-500 mx-auto mb-2" />
            <div className="text-2xl font-bold">{analytics.performance.sla_compliance}%</div>
            <div className="text-sm text-gray-600">SLA Compliance</div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6 text-center">
            <TrendingUp className="h-8 w-8 text-orange-500 mx-auto mb-2" />
            <div className="text-2xl font-bold">{analytics.performance.escalation_rate}%</div>
            <div className="text-sm text-gray-600">Escalation Rate</div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6 text-center">
            <div className="h-8 w-8 bg-red-500 rounded-full mx-auto mb-2" />
            <div className="text-2xl font-bold">{analytics.performance.rework_rate}%</div>
            <div className="text-sm text-gray-600">Rework Rate</div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6 text-center">
            <Activity className="h-8 w-8 text-blue-500 mx-auto mb-2" />
            <div className="text-2xl font-bold">{analytics.performance.user_satisfaction}/5</div>
            <div className="text-sm text-gray-600">User Satisfaction</div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
