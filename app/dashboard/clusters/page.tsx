'use client'

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Server, Search, Filter, RefreshCw, Plus, Settings, Activity, Cpu, HardDrive } from 'lucide-react';

interface Cluster {
  id: string;
  name: string;
  status: 'running' | 'creating' | 'deleting' | 'error' | 'stopped';
  zone: string;
  machineType: string;
  numInstances: number;
  diskSize: number;
  sparkVersion: string;
  hadoopVersion: string;
  createdAt: string;
  project: string;
}

export default function ClustersPage() {
  const [clusters, setClusters] = useState<Cluster[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  useEffect(() => {
    // Mock data fetch
    const fetchClusters = async () => {
      try {
        const mockClusters: Cluster[] = [
          {
            id: 'cluster-001',
            name: 'analytics-prod-cluster',
            status: 'running',
            zone: 'us-central1-a',
            machineType: 'n1-standard-4',
            numInstances: 5,
            diskSize: 100,
            sparkVersion: '3.0.3',
            hadoopVersion: '3.2.3',
            createdAt: '2024-01-10T08:30:00Z',
            project: 'data-analytics'
          },
          {
            id: 'cluster-002',
            name: 'ml-training-cluster',
            status: 'creating',
            zone: 'us-west1-b',
            machineType: 'n1-standard-8',
            numInstances: 10,
            diskSize: 200,
            sparkVersion: '2.4.8',
            hadoopVersion: '2.10.1',
            createdAt: '2024-01-12T14:15:00Z',
            project: 'ml-platform'
          },
          {
            id: 'cluster-003',
            name: 'etl-pipeline-cluster',
            status: 'stopped',
            zone: 'us-east1-c',
            machineType: 'n1-standard-2',
            numInstances: 3,
            diskSize: 50,
            sparkVersion: '3.1.2',
            hadoopVersion: '3.3.1',
            createdAt: '2024-01-08T10:45:00Z',
            project: 'data-pipeline'
          }
        ];
        setClusters(mockClusters);
      } catch (error) {
        console.error('Error fetching clusters:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchClusters();
  }, []);

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'running': return 'bg-green-100 text-green-800';
      case 'creating': return 'bg-blue-100 text-blue-800';
      case 'deleting': return 'bg-orange-100 text-orange-800';
      case 'error': return 'bg-red-100 text-red-800';
      case 'stopped': return 'bg-gray-100 text-gray-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const filteredClusters = clusters.filter(cluster => {
    const matchesSearch = cluster.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         cluster.project.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         cluster.zone.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === 'all' || cluster.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <div className="text-blue-600 font-medium">Loading clusters...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-blue-600 shadow-lg">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between py-6">
            <div>
              <h1 className="text-3xl font-bold text-white">Dataproc Clusters</h1>
              <p className="mt-1 text-blue-100">
                Monitor and manage your Dataproc cluster infrastructure
              </p>
            </div>
            <Button className="bg-white text-blue-600 hover:bg-blue-50">
              <Plus className="mr-2 h-4 w-4" />
              Create Cluster
            </Button>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Summary Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Clusters</CardTitle>
              <Server className="h-4 w-4 text-blue-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-blue-600">{clusters.length}</div>
              <p className="text-xs text-muted-foreground">Across all projects</p>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Running</CardTitle>
              <Activity className="h-4 w-4 text-green-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-green-600">
                {clusters.filter(c => c.status === 'running').length}
              </div>
              <p className="text-xs text-muted-foreground">Active clusters</p>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Instances</CardTitle>
              <Cpu className="h-4 w-4 text-blue-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-blue-600">
                {clusters.reduce((sum, c) => sum + c.numInstances, 0)}
              </div>
              <p className="text-xs text-muted-foreground">Compute instances</p>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Storage</CardTitle>
              <HardDrive className="h-4 w-4 text-orange-600" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-orange-600">
                {clusters.reduce((sum, c) => sum + (c.diskSize * c.numInstances), 0)} GB
              </div>
              <p className="text-xs text-muted-foreground">Total disk space</p>
            </CardContent>
          </Card>
        </div>

        {/* Filters and Search */}
        <Card className="mb-6">
          <CardHeader>
            <CardTitle className="flex items-center">
              <Filter className="mr-2 h-5 w-5 text-blue-600" />
              Filters & Search
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="flex-1">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <Input
                    placeholder="Search clusters by name, project, or zone..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="pl-9"
                  />
                </div>
              </div>
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-full sm:w-48">
                  <SelectValue placeholder="Filter by status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Statuses</SelectItem>
                  <SelectItem value="running">Running</SelectItem>
                  <SelectItem value="creating">Creating</SelectItem>
                  <SelectItem value="stopped">Stopped</SelectItem>
                  <SelectItem value="deleting">Deleting</SelectItem>
                  <SelectItem value="error">Error</SelectItem>
                </SelectContent>
              </Select>
              <Button variant="outline" onClick={() => window.location.reload()}>
                <RefreshCw className="mr-2 h-4 w-4" />
                Refresh
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Clusters Table */}
        <Card>
          <CardHeader>
            <CardTitle>Clusters ({filteredClusters.length})</CardTitle>
            <CardDescription>
              Manage your Dataproc clusters and their configurations
            </CardDescription>
          </CardHeader>
          <CardContent>
            {filteredClusters.length === 0 ? (
              <div className="text-center py-8">
                <div className="text-gray-500 mb-2">No clusters found</div>
                <Button variant="outline">
                  Create your first cluster
                </Button>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Cluster Name</TableHead>
                    <TableHead>Project</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Zone</TableHead>
                    <TableHead>Instances</TableHead>
                    <TableHead>Versions</TableHead>
                    <TableHead>Created</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredClusters.map((cluster) => (
                    <TableRow key={cluster.id} className="cursor-pointer hover:bg-gray-50">
                      <TableCell className="font-medium">{cluster.name}</TableCell>
                      <TableCell>{cluster.project}</TableCell>
                      <TableCell>
                        <Badge className={getStatusColor(cluster.status)}>
                          {cluster.status}
                        </Badge>
                      </TableCell>
                      <TableCell>{cluster.zone}</TableCell>
                      <TableCell>
                        <div className="text-sm">
                          <div>{cluster.numInstances} × {cluster.machineType}</div>
                          <div className="text-gray-500">{cluster.diskSize}GB each</div>
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="text-sm">
                          <div>Spark {cluster.sparkVersion}</div>
                          <div className="text-gray-500">Hadoop {cluster.hadoopVersion}</div>
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="text-sm text-gray-500">
                          {new Date(cluster.createdAt).toLocaleDateString()}
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center space-x-2">
                          <Button size="sm" variant="outline">
                            <Settings className="h-3 w-3" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
