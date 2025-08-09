"use client";

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { cn } from '@/lib/utils';
import { 
  Clock, 
  CheckCircle, 
  AlertCircle, 
  Calendar,
  TrendingUp,
  Filter,
  RefreshCw,
  Settings,
  Activity,
  Plus
} from 'lucide-react';

interface ApprovalRequest {
  id: string;
  run_id: string;
  approval_type: string;
  status: 'pending' | 'approved' | 'rejected' | 'escalated';
  priority: 'low' | 'medium' | 'high' | 'critical';
  title: string;
  description: string;
  risk_assessment: {
    level: string;
    factors: string[];
    score: number;
  };
  validation_results: {
    overall_score: number;
    total_validations: number;
    passed_validations: number;
    failed_validations: number;
  };
  conditions?: string[];
  requester: {
    id: string;
    name: string;
    email: string;
  };
  assignee?: {
    id: string;
    name: string;
    email: string;
  };
  approver?: {
    id: string;
    name: string;
    email: string;
  };
  approval_comments?: string;
  created_at: string;
  expires_at?: string;
  approved_at?: string;
  job: {
    id: string;
    name: string;
    current_version: string;
    target_version: string;
  };
}

interface ApprovalStats {
  total_pending: number;
  total_approved: number;
  total_rejected: number;
  total_escalated: number;
  by_priority: Record<string, number>;
  by_type: Record<string, number>;
  avg_approval_time_hours: number;
  approval_rate: number;
}

export default function ApprovalsPage() {
  const [pendingApprovals, setPendingApprovals] = useState<ApprovalRequest[]>([]);
  const [stats, setStats] = useState<ApprovalStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedRequest, setSelectedRequest] = useState<ApprovalRequest | null>(null);
  const [activeTab, setActiveTab] = useState('pending');
  const [filter, setFilter] = useState<string>('all');

  // Fetch pending approvals
  const fetchPendingApprovals = async () => {
    try {
      const response = await fetch('/api/validation/approval-requests/pending');
      if (!response.ok) throw new Error('Failed to fetch approvals');
      const data = await response.json();
      setPendingApprovals(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch approvals');
    }
  };

  // Fetch approval statistics
  const fetchApprovalStats = async () => {
    try {
      const response = await fetch('/api/validation/approval-requests/stats');
      if (!response.ok) throw new Error('Failed to fetch stats');
      const data = await response.json();
      setStats(data);
    } catch (err) {
      console.error('Failed to fetch approval stats:', err);
    }
  };

  // Process approval decision
  const processDecision = async (requestId: string, decision: 'approved' | 'rejected', comments?: string) => {
    try {
      const response = await fetch(`/api/validation/approval-requests/${requestId}/decision`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          decision,
          comments,
          conditions: []
        })
      });
      
      if (!response.ok) throw new Error('Failed to process decision');
      
      // Refresh data
      await fetchPendingApprovals();
      await fetchApprovalStats();
      setSelectedRequest(null);
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to process decision');
    }
  };

  // Escalate approval
  const escalateApproval = async (requestId: string, reason: string) => {
    try {
      const response = await fetch(`/api/validation/approval-requests/${requestId}/escalate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason })
      });
      
      if (!response.ok) throw new Error('Failed to escalate');
      
      await fetchPendingApprovals();
      setSelectedRequest(null);
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to escalate');
    }
  };

  // Initialize data
  useEffect(() => {
    const initData = async () => {
      setLoading(true);
      await Promise.all([
        fetchPendingApprovals(),
        fetchApprovalStats()
      ]);
      setLoading(false);
    };
    initData();
  }, []);

  // Priority badge styling
  const getPriorityBadge = (priority: string) => {
    const variantMap = {
      critical: 'destructive',
      high: 'secondary',
      medium: 'outline',
      low: 'default'
    };
    return (
      <span className={cn(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold',
        priority === 'critical' ? 'bg-red-500 text-white' :
        priority === 'high' ? 'bg-orange-500 text-white' :
        priority === 'medium' ? 'bg-yellow-500 text-black' : 'bg-blue-500 text-white'
      )}>
        {priority.toUpperCase()}
      </span>
    );
  };

  // Status badge styling
  const getStatusBadge = (status: string) => {
    return (
      <span className={cn(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold',
        status === 'pending' ? 'bg-yellow-100 text-yellow-800' :
        status === 'approved' ? 'bg-green-100 text-green-800' :
        status === 'rejected' ? 'bg-red-100 text-red-800' : 'bg-purple-100 text-purple-800'
      )}>
        <Clock className="w-3 h-3 mr-1" />
        {status.charAt(0).toUpperCase() + status.slice(1)}
      </span>
    );
  };

  // Filter approvals
  const filteredApprovals = pendingApprovals.filter(approval => {
    if (filter === 'all') return true;
    if (filter === 'high-priority') return ['high', 'critical'].indexOf(approval.priority) !== -1;
    if (filter === 'expiring-soon') {
      if (!approval.expires_at) return false;
      const expiresAt = new Date(approval.expires_at);
      const now = new Date();
      const hoursUntilExpiry = (expiresAt.getTime() - now.getTime()) / (1000 * 60 * 60);
      return hoursUntilExpiry <= 24 && hoursUntilExpiry > 0;
    }
    return approval.approval_type === filter;
  });

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="w-8 h-8 animate-spin" />
        <span className="ml-2">Loading approvals...</span>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Approval Management</h1>
          <p className="text-gray-600">Review and approve Dataproc upgrade requests</p>
        </div>
        <div className="flex gap-2">
          <Button onClick={() => Promise.all([fetchPendingApprovals(), fetchApprovalStats()])} variant="outline">
            <RefreshCw className="w-4 h-4 mr-2" />
            Refresh
          </Button>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {/* Statistics Cards */}
      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Pending Approvals</CardTitle>
              <Clock className="h-4 w-4 text-orange-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-orange-600">{stats.total_pending}</div>
              <p className="text-xs text-muted-foreground">
                Require your attention
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Approval Rate</CardTitle>
              <TrendingUp className="h-4 w-4 text-green-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-green-600">{stats.approval_rate}%</div>
              <p className="text-xs text-muted-foreground">
                Last 30 days
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Avg Approval Time</CardTitle>
              <Calendar className="h-4 w-4 text-blue-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-blue-600">{stats.avg_approval_time_hours}h</div>
              <p className="text-xs text-muted-foreground">
                Average processing time
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Critical Requests</CardTitle>
              <AlertCircle className="h-4 w-4 text-red-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-red-600">{stats.by_priority.critical || 0}</div>
              <p className="text-xs text-muted-foreground">
                High priority approvals
              </p>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <Filter className="w-5 h-5 mr-2" />
            Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap gap-2">
            {[
              { value: 'all', label: 'All Requests' },
              { value: 'high-priority', label: 'High Priority' },
              { value: 'expiring-soon', label: 'Expiring Soon' },
              { value: 'code_review', label: 'Code Review' },
              { value: 'deployment', label: 'Deployment' },
              { value: 'rollback', label: 'Rollback' }
            ].map(filterOption => (
              <Button
                key={filterOption.value}
                variant={filter === filterOption.value ? "default" : "outline"}
                size="sm"
                onClick={() => setFilter(filterOption.value)}
              >
                {filterOption.label}
              </Button>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Main Content */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="pending">
            Pending ({filteredApprovals.length})
          </TabsTrigger>
          <TabsTrigger value="history">History</TabsTrigger>
        </TabsList>

        <TabsContent value="pending" className="space-y-4">
          {filteredApprovals.length === 0 ? (
            <Card>
              <CardContent className="text-center py-8">
                <CheckCircle className="w-12 h-12 text-green-500 mx-auto mb-4" />
                <h3 className="text-lg font-semibold mb-2">All caught up!</h3>
                <p className="text-gray-600">No pending approval requests at the moment.</p>
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-4">
              {filteredApprovals.map((approval) => (
                <Card key={approval.id} className="hover:shadow-md transition-shadow">
                  <CardContent className="p-6">
                    <div className="flex items-start justify-between">
                      <div className="flex-1 space-y-3">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center space-x-3">
                            <h3 className="text-lg font-semibold">{approval.title}</h3>
                            {getPriorityBadge(approval.priority)}
                            {getStatusBadge(approval.status)}
                          </div>
                          <div className="flex items-center space-x-2">
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => setSelectedRequest(approval)}
                            >
                              <Activity className="w-4 h-4 mr-2" />
                              Review
                            </Button>
                          </div>
                        </div>
                        
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                          <div>
                            <span className="font-medium">Job:</span> {approval.job.name}
                            <br />
                            <span className="text-gray-600">
                              {approval.job.current_version} → {approval.job.target_version}
                            </span>
                          </div>
                          <div>
                            <span className="font-medium">Risk Level:</span> {approval.risk_assessment.level}
                            <br />
                            <span className="text-gray-600">
                              Score: {approval.validation_results.overall_score}/100
                            </span>
                          </div>
                          <div>
                            <span className="font-medium">Requested by:</span> {approval.requester.name}
                            <br />
                            <span className="text-gray-600">
                              {new Date(approval.created_at).toLocaleDateString()}
                            </span>
                          </div>
                        </div>

                        {approval.expires_at && (
                          <div className="text-sm text-orange-600">
                            <Clock className="w-4 h-4 inline mr-1" />
                            Expires: {new Date(approval.expires_at).toLocaleString()}
                          </div>
                        )}
                      </div>
                      
                      <div className="w-5 h-5 text-gray-400 ml-4 flex items-center justify-center">›</div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>

        <TabsContent value="history">
          <Card>
            <CardContent className="text-center py-8">
              <Calendar className="w-12 h-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">Approval History</h3>
              <p className="text-gray-600">View past approval decisions and patterns.</p>
              <Button className="mt-4" variant="outline">
                Load History
              </Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Approval Detail Modal */}
      {selectedRequest && (
        <ApprovalDetailModal
          approval={selectedRequest}
          onApprove={(comments) => processDecision(selectedRequest.id, 'approved', comments)}
          onReject={(comments) => processDecision(selectedRequest.id, 'rejected', comments)}
          onEscalate={(reason) => escalateApproval(selectedRequest.id, reason)}
          onClose={() => setSelectedRequest(null)}
        />
      )}
    </div>
  );
}

// Approval Detail Modal Component
interface ApprovalDetailModalProps {
  approval: ApprovalRequest;
  onApprove: (comments?: string) => void;
  onReject: (comments?: string) => void;
  onEscalate: (reason: string) => void;
  onClose: () => void;
}

function ApprovalDetailModal({ approval, onApprove, onReject, onEscalate, onClose }: ApprovalDetailModalProps) {
  const [comments, setComments] = useState('');
  const [escalationReason, setEscalationReason] = useState('');
  const [activeAction, setActiveAction] = useState<'approve' | 'reject' | 'escalate' | null>(null);

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <Card className="w-full max-w-4xl max-h-[90vh] overflow-y-auto">
        <CardHeader>
          <div className="flex justify-between items-start">
            <div>
              <CardTitle className="text-xl">{approval.title}</CardTitle>
              <div className="flex items-center space-x-2 mt-2">
                <div className={`px-2 py-1 rounded-full text-xs font-medium ${approval.priority === 'critical' ? 'bg-red-500 text-white' : 
                                approval.priority === 'high' ? 'bg-orange-500 text-white' :
                                approval.priority === 'medium' ? 'bg-yellow-500 text-black' : 'bg-blue-500 text-white'}`}>
                  {approval.priority.toUpperCase()}
                </div>
                <div className="px-2 py-1 border rounded-full text-xs font-medium">{approval.approval_type.replace('_', ' ')}</div>
              </div>
            </div>
            <Button variant="ghost" onClick={onClose}>×</Button>
          </div>
        </CardHeader>

        <CardContent className="space-y-6">
          {/* Job Information */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <h4 className="font-semibold mb-2">Job Details</h4>
              <div className="space-y-1 text-sm">
                <div><span className="font-medium">Name:</span> {approval.job.name}</div>
                <div><span className="font-medium">Version Upgrade:</span> {approval.job.current_version} → {approval.job.target_version}</div>
                <div><span className="font-medium">Requested by:</span> {approval.requester.name} ({approval.requester.email})</div>
                <div><span className="font-medium">Created:</span> {new Date(approval.created_at).toLocaleString()}</div>
              </div>
            </div>

            <div>
              <h4 className="font-semibold mb-2">Risk Assessment</h4>
              <div className="space-y-1 text-sm">
                <div><span className="font-medium">Risk Level:</span> {approval.risk_assessment.level}</div>
                <div><span className="font-medium">Risk Score:</span> {approval.risk_assessment.score}/100</div>
                <div><span className="font-medium">Validation Score:</span> {approval.validation_results.overall_score}/100</div>
                <div>
                  <span className="font-medium">Validations:</span> {approval.validation_results.passed_validations}/{approval.validation_results.total_validations} passed
                </div>
              </div>
            </div>
          </div>

          {/* Risk Factors */}
          {approval.risk_assessment.factors.length > 0 && (
            <div>
              <h4 className="font-semibold mb-2">Risk Factors</h4>
              <ul className="list-disc list-inside space-y-1 text-sm">
                {approval.risk_assessment.factors.map((factor, index) => (
                  <li key={index}>{factor}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Description */}
          <div>
            <h4 className="font-semibold mb-2">Description</h4>
            <div className="bg-gray-50 p-3 rounded-lg text-sm whitespace-pre-wrap">
              {approval.description}
            </div>
          </div>

          {/* Action Buttons */}
          {activeAction === null && (
            <div className="flex space-x-3">
              <Button
                onClick={() => setActiveAction('approve')}
                className="bg-green-500 hover:bg-green-600 text-white"
              >
                <CheckCircle className="w-4 h-4 mr-2" />
                Approve
              </Button>
              <Button
                onClick={() => setActiveAction('reject')}
                variant="destructive"
              >
                <AlertCircle className="w-4 h-4 mr-2" />
                Reject
              </Button>
              <Button
                onClick={() => setActiveAction('escalate')}
                variant="outline"
              >
                <AlertCircle className="w-4 h-4 mr-2" />
                Escalate
              </Button>
            </div>
          )}

          {/* Comments/Reason Input */}
          {(activeAction === 'approve' || activeAction === 'reject') && (
            <div className="space-y-3">
              <label className="block text-sm font-medium">
                {activeAction === 'approve' ? 'Approval Comments (Optional)' : 'Rejection Reason'}
              </label>
              <textarea
                value={comments}
                onChange={(e) => setComments(e.target.value)}
                className="w-full p-3 border rounded-lg resize-none"
                rows={3}
                placeholder={activeAction === 'approve' ? 
                  'Add any comments or conditions...' : 
                  'Please explain why this request is being rejected...'
                }
              />
              <div className="flex space-x-2">
                <Button
                  onClick={() => activeAction === 'approve' ? onApprove(comments) : onReject(comments)}
                  className={activeAction === 'approve' ? 'bg-green-500 hover:bg-green-600 text-white' : ''}
                  variant={activeAction === 'approve' ? 'default' : 'destructive'}
                >
                  <Activity className="w-4 h-4 mr-2" />
                  {activeAction === 'approve' ? 'Confirm Approval' : 'Confirm Rejection'}
                </Button>
                <Button variant="outline" onClick={() => setActiveAction(null)}>
                  Cancel
                </Button>
              </div>
            </div>
          )}

          {activeAction === 'escalate' && (
            <div className="space-y-3">
              <label className="block text-sm font-medium">Escalation Reason</label>
              <textarea
                value={escalationReason}
                onChange={(e) => setEscalationReason(e.target.value)}
                className="w-full p-3 border rounded-lg resize-none"
                rows={3}
                placeholder="Explain why this request needs to be escalated..."
                required
              />
              <div className="flex space-x-2">
                <Button
                  onClick={() => onEscalate(escalationReason)}
                  disabled={!escalationReason.trim()}
                >
                  <Activity className="w-4 h-4 mr-2" />
                  Escalate Request
                </Button>
                <Button variant="outline" onClick={() => setActiveAction(null)}>
                  Cancel
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
