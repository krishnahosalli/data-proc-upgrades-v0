'use client'

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { TrendingUp, Activity, Users, Clock, BarChart3, Timer } from 'lucide-react';

interface OverviewData {
  total_jobs: number;
  success_rate: number;
  active_users_30d: number;
  avg_processing_time: number;
}

interface PerformanceData {
  queue_metrics?: {
    average_queue_time_seconds: number;
    current_queue_size: number;
    processed_jobs_today: number;
  };
}

interface JobVersion {
  version: string;
  count: number;
}

interface UserActivity {
  user: string;
  last_activity: string;
  jobs_count: number;
}

interface AnalyticsData {
  overview?: OverviewData;
  performance?: PerformanceData;
  jobStats?: {
    jobs_by_version: JobVersion[];
  };
  userActivity?: UserActivity[];
}

export default function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsData>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAnalytics = async () => {
      try {
        const mockData: AnalyticsData = {
          overview: {
            total_jobs: 1247,
            success_rate: 94.2,
            active_users_30d: 156,
            avg_processing_time: 4.7
          },
          performance: {
            queue_metrics: {
              average_queue_time_seconds: 45,
              current_queue_size: 12,
              processed_jobs_today: 89
            }
          },
          jobStats: {
            jobs_by_version: [
              { version: "Spark 3.x", count: 456 },
              { version: "Spark 2.x", count: 321 },
              { version: "Hadoop 3.x", count: 234 }
            ]
          },
          userActivity: [
            { user: "alice@example.com", last_activity: "2 hours ago", jobs_count: 23 },
            { user: "bob@example.com", last_activity: "4 hours ago", jobs_count: 15 }
          ]
        };
        setData(mockData);
      } catch (error) {
        console.error('Error fetching analytics:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchAnalytics();
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <div className="text-blue-600 font-medium">Loading analytics...</div>
        </div>
      </div>
    );
  }

  const { overview, performance, jobStats, userActivity } = data;

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-blue-600 shadow-lg">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between py-6">
            <div>
              <h1 className="text-3xl font-bold text-white">Analytics Dashboard</h1>
              <p className="mt-1 text-blue-100">Platform performance and usage insights</p>
            </div>
            <Badge variant="secondary" className="bg-white text-blue-600">
              <BarChart3 className="mr-2 h-4 w-4" />
              Real-time Data
            </Badge>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Jobs</CardTitle>
              <Activity className="h-4 w-4 text-blue-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-blue-600">{overview?.total_jobs || 0}</div>
              <p className="text-xs text-muted-foreground">Jobs under management</p>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Success Rate</CardTitle>
              <TrendingUp className="h-4 w-4 text-green-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-green-600">{overview?.success_rate || 0}%</div>
              <p className="text-xs text-muted-foreground">Upgrade success rate</p>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Active Users</CardTitle>
              <Users className="h-4 w-4 text-blue-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-blue-600">{overview?.active_users_30d || 0}</div>
              <p className="text-xs text-muted-foreground">Last 30 days</p>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Avg Processing Time</CardTitle>
              <Clock className="h-4 w-4 text-orange-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-orange-600">{overview?.avg_processing_time || 0}h</div>
              <p className="text-xs text-muted-foreground">Average processing time</p>
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center">
                <Timer className="mr-2 h-5 w-5 text-blue-600" />
                Performance Metrics
              </CardTitle>
              <CardDescription>Real-time system performance indicators</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex justify-between items-center">
                  <span className="text-sm font-medium">Avg Queue Time:</span>
                  <Badge variant="outline" className="text-blue-600 border-blue-200">
                    {performance?.queue_metrics?.average_queue_time_seconds || 0}s
                  </Badge>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm font-medium">Current Queue Size:</span>
                  <Badge variant="outline" className="text-orange-600 border-orange-200">
                    {performance?.queue_metrics?.current_queue_size || 0}
                  </Badge>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm font-medium">Processed Today:</span>
                  <Badge variant="outline" className="text-green-600 border-green-200">
                    {performance?.queue_metrics?.processed_jobs_today || 0}
                  </Badge>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center">
                <BarChart3 className="mr-2 h-5 w-5 text-blue-600" />
                Jobs by Version
              </CardTitle>
              <CardDescription>Distribution of jobs across different versions</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {jobStats?.jobs_by_version?.map((version, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <span className="text-sm font-medium">{version.version}</span>
                    <div className="flex items-center space-x-3">
                      <Progress 
                        value={(version.count / (jobStats?.jobs_by_version?.[0]?.count || 1)) * 100} 
                        className="w-20" 
                      />
                      <Badge variant="outline" className="text-blue-600 border-blue-200">
                        {version.count}
                      </Badge>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center">
              <Users className="mr-2 h-5 w-5 text-blue-600" />
              Recent User Activity
            </CardTitle>
            <CardDescription>Latest user interactions with the platform</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {userActivity?.map((user, index) => (
                <div key={index} className="flex items-center justify-between p-3 border rounded-lg hover:bg-gray-50 transition-colors">
                  <div className="flex items-center space-x-3">
                    <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                      <span className="text-sm font-medium text-blue-600">
                        {user.user.charAt(0).toUpperCase()}
                      </span>
                    </div>
                    <div>
                      <div className="font-medium text-gray-900">{user.user}</div>
                      <div className="text-sm text-gray-500">Last seen: {user.last_activity}</div>
                    </div>
                  </div>
                  <Badge variant="secondary" className="bg-blue-100 text-blue-800">
                    {user.jobs_count} jobs
                  </Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
