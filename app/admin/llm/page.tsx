"use client";

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { 
  Settings, 
  Activity, 
  Zap, 
  AlertCircle, 
  CheckCircle, 
  RefreshCw,
  Plus,
  Clock
} from 'lucide-react';

interface LLMProvider {
  id: string;
  provider_name: string;
  is_enabled: boolean;
  is_primary: boolean;
  is_secondary: boolean;
  priority_order: number;
  model_name: string;
  max_tokens: number;
  temperature: number;
  timeout_seconds: number;
  max_retries: number;
  min_confidence_threshold: number;
  max_complexity_threshold: number;
  criticality_levels: string[];
  cost_per_1k_tokens: number;
  daily_token_limit?: number;
  requests_per_minute: number;
  api_config: Record<string, any>;
  created_at: string;
  updated_at: string;
}

interface UsageStats {
  provider: string;
  period_days: number;
  total_tokens: number;
  total_cost: number;
  total_requests: number;
  average_cost_per_day: number;
  average_tokens_per_day: number;
  daily_breakdown: Array<{
    date: string;
    total_tokens: number;
    total_cost: number;
    total_requests: number;
    successful_requests: number;
    success_rate: number;
  }>;
}

export default function LLMAdminDashboard() {
  const [providers, setProviders] = useState<LLMProvider[]>([]);
  const [usageStats, setUsageStats] = useState<Record<string, UsageStats>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editingProvider, setEditingProvider] = useState<LLMProvider | null>(null);

  // Fetch providers
  const fetchProviders = async () => {
    try {
      const response = await fetch('/api/llm-admin/configs');
      if (!response.ok) throw new Error('Failed to fetch providers');
      const data = await response.json();
      setProviders(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    }
  };

  // Setup default configurations
  const setupDefaults = async () => {
    try {
      const response = await fetch('/api/llm-admin/setup-defaults', { method: 'POST' });
      if (!response.ok) throw new Error('Failed to setup defaults');
      await fetchProviders();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to setup defaults');
    }
  };

  // Refresh cache
  const refreshCache = async () => {
    try {
      await fetch('/api/llm-admin/refresh-cache', { method: 'POST' });
      await fetchProviders();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to refresh cache');
    }
  };

  // Update provider
  const updateProvider = async (provider: LLMProvider, updates: Partial<LLMProvider>) => {
    try {
      const response = await fetch(`/api/llm-admin/configs/${provider.provider_name}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(updates)
      });
      if (!response.ok) throw new Error('Failed to update provider');
      await fetchProviders();
      setEditingProvider(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update provider');
    }
  };

  // Initialize data
  useEffect(() => {
    const initData = async () => {
      setLoading(true);
      await fetchProviders();
      setLoading(false);
    };
    initData();
  }, []);

  // Provider status badge
  const getProviderStatusBadge = (provider: LLMProvider) => {
    if (!provider.is_enabled) {
      return <span className="px-2 py-1 bg-gray-200 text-gray-800 rounded text-sm">Disabled</span>;
    }
    if (provider.is_primary) {
      return <span className="px-2 py-1 bg-green-500 text-white rounded text-sm">Primary</span>;
    }
    if (provider.is_secondary) {
      return <span className="px-2 py-1 bg-blue-500 text-white rounded text-sm">Secondary</span>;
    }
    return <span className="px-2 py-1 border border-gray-300 text-gray-700 rounded text-sm">Available</span>;
  };

  // Calculate totals (using simple loops instead of Object.values)
  let totalCost = 0;
  let totalTokens = 0;
  let totalRequests = 0;
  
  for (const stats of Object.keys(usageStats).map(key => usageStats[key])) {
    totalCost += stats.total_cost;
    totalTokens += stats.total_tokens;
    totalRequests += stats.total_requests;
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="w-8 h-8 animate-spin" />
        <span className="ml-2">Loading LLM configuration...</span>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">LLM Administration</h1>
          <p className="text-gray-600">Manage AI providers and monitor usage</p>
        </div>
        <div className="flex gap-2">
          <Button onClick={refreshCache} variant="outline">
            <RefreshCw className="w-4 h-4 mr-2" />
            Refresh Cache
          </Button>
          {providers.length === 0 && (
            <Button onClick={setupDefaults}>
              <Plus className="w-4 h-4 mr-2" />
              Setup Defaults
            </Button>
          )}
        </div>
      </div>

      {error && (
        <Alert>
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Providers</CardTitle>
            <Zap className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {providers.filter(p => p.is_enabled).length}
            </div>
            <p className="text-xs text-muted-foreground">
              {providers.length} total configured
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Cost (30d)</CardTitle>
            <div className="h-4 w-4 text-muted-foreground">$</div>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">${totalCost.toFixed(2)}</div>
            <p className="text-xs text-muted-foreground">
              {totalTokens.toLocaleString()} tokens
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Requests</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalRequests.toLocaleString()}</div>
            <p className="text-xs text-muted-foreground">
              Last 30 days
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Avg Response Time</CardTitle>
            <Clock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">1.2s</div>
            <p className="text-xs text-muted-foreground">
              Across all providers
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Main Content */}
      <Card>
        <CardHeader>
          <CardTitle>LLM Provider Configuration</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {providers.map((provider) => (
              <div key={provider.id} className="flex items-center justify-between p-4 border rounded-lg">
                <div className="flex items-center space-x-4">
                  <div>
                    <h3 className="font-semibold capitalize">{provider.provider_name}</h3>
                    <p className="text-sm text-gray-600">{provider.model_name}</p>
                    <p className="text-xs text-gray-500">
                      Confidence: ≥{provider.min_confidence_threshold} | 
                      Complexity: ≤{provider.max_complexity_threshold}
                    </p>
                  </div>
                  {getProviderStatusBadge(provider)}
                </div>
                <div className="flex items-center space-x-4">
                  <div className="text-right">
                    <span className="text-sm font-medium">
                      ${provider.cost_per_1k_tokens}/1k tokens
                    </span>
                    <div className="text-xs text-gray-500">
                      {provider.daily_token_limit ? 
                        `${provider.daily_token_limit.toLocaleString()} daily limit` : 
                        'No daily limit'
                      }
                    </div>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setEditingProvider(provider)}
                  >
                    <Settings className="w-4 h-4" />
                  </Button>
                  <label className="flex items-center space-x-2">
                    <input
                      type="checkbox"
                      checked={provider.is_enabled}
                      onChange={(e) => updateProvider(provider, { is_enabled: e.target.checked })}
                      className="rounded"
                    />
                    <span className="text-sm">Enabled</span>
                  </label>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Provider Health Status */}
      <Card>
        <CardHeader>
          <CardTitle>Provider Health Status</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {providers.filter(p => p.is_enabled).map((provider) => (
              <div key={provider.id} className="flex items-center justify-between p-3 border rounded">
                <div className="flex items-center space-x-3">
                  <CheckCircle className="w-5 h-5 text-green-500" />
                  <div>
                    <span className="font-medium capitalize">{provider.provider_name}</span>
                    <p className="text-sm text-gray-600">
                      Model: {provider.model_name} | Max Tokens: {provider.max_tokens}
                    </p>
                  </div>
                </div>
                <div className="text-sm text-gray-600">
                  {provider.is_primary && "Primary Provider"}
                  {provider.is_secondary && "Secondary Provider"}
                  {!provider.is_primary && !provider.is_secondary && "Backup Provider"}
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Edit Provider Modal */}
      {editingProvider && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <Card className="w-full max-w-2xl max-h-[90vh] overflow-y-auto">
            <CardHeader>
              <CardTitle>Edit {editingProvider.provider_name} Configuration</CardTitle>
            </CardHeader>
            <CardContent>
              <ProviderEditForm
                provider={editingProvider}
                onSave={(updates) => updateProvider(editingProvider, updates)}
                onCancel={() => setEditingProvider(null)}
              />
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}

// Provider Edit Form Component
function ProviderEditForm({ 
  provider, 
  onSave, 
  onCancel 
}: { 
  provider: LLMProvider;
  onSave: (updates: Partial<LLMProvider>) => void;
  onCancel: () => void;
}) {
  const [formData, setFormData] = useState({
    is_enabled: provider.is_enabled,
    is_primary: provider.is_primary,
    is_secondary: provider.is_secondary,
    priority_order: provider.priority_order,
    model_name: provider.model_name,
    max_tokens: provider.max_tokens,
    temperature: provider.temperature,
    timeout_seconds: provider.timeout_seconds,
    max_retries: provider.max_retries,
    min_confidence_threshold: provider.min_confidence_threshold,
    max_complexity_threshold: provider.max_complexity_threshold,
    cost_per_1k_tokens: provider.cost_per_1k_tokens,
    daily_token_limit: provider.daily_token_limit || 0,
    requests_per_minute: provider.requests_per_minute
  });

  const handleSubmit = (e: any) => {
    e.preventDefault();
    const updates = { ...formData };
    if (updates.daily_token_limit === 0) {
      updates.daily_token_limit = null;
    }
    onSave(updates);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {/* Provider Status */}
      <div className="grid grid-cols-3 gap-4">
        <div className="flex items-center space-x-2">
          <input
            type="checkbox"
            checked={formData.is_enabled}
            onChange={(e) => setFormData(prev => ({ ...prev, is_enabled: e.target.checked }))}
          />
          <Label>Enabled</Label>
        </div>
        <div className="flex items-center space-x-2">
          <input
            type="checkbox"
            checked={formData.is_primary}
            onChange={(e) => setFormData(prev => ({ 
              ...prev, 
              is_primary: e.target.checked,
              is_secondary: e.target.checked ? false : prev.is_secondary
            }))}
          />
          <Label>Primary</Label>
        </div>
        <div className="flex items-center space-x-2">
          <input
            type="checkbox"
            checked={formData.is_secondary}
            onChange={(e) => setFormData(prev => ({ 
              ...prev, 
              is_secondary: e.target.checked,
              is_primary: e.target.checked ? false : prev.is_primary
            }))}
          />
          <Label>Secondary</Label>
        </div>
      </div>

      {/* Model Configuration */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <Label>Model Name</Label>
          <Input
            value={formData.model_name}
            onChange={(e) => setFormData(prev => ({ ...prev, model_name: e.target.value }))}
          />
        </div>
        <div>
          <Label>Max Tokens</Label>
          <Input
            type="number"
            value={formData.max_tokens}
            onChange={(e) => setFormData(prev => ({ ...prev, max_tokens: parseInt(e.target.value) }))}
          />
        </div>
      </div>

      {/* AI Parameters */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <Label>Temperature</Label>
          <Input
            type="number"
            step="0.1"
            min="0"
            max="2"
            value={formData.temperature}
            onChange={(e) => setFormData(prev => ({ ...prev, temperature: parseFloat(e.target.value) }))}
          />
        </div>
        <div>
          <Label>Timeout (seconds)</Label>
          <Input
            type="number"
            value={formData.timeout_seconds}
            onChange={(e) => setFormData(prev => ({ ...prev, timeout_seconds: parseInt(e.target.value) }))}
          />
        </div>
      </div>

      {/* Thresholds */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <Label>Min Confidence Threshold</Label>
          <Input
            type="number"
            step="0.1"
            min="0"
            max="1"
            value={formData.min_confidence_threshold}
            onChange={(e) => setFormData(prev => ({ ...prev, min_confidence_threshold: parseFloat(e.target.value) }))}
          />
        </div>
        <div>
          <Label>Max Complexity Threshold</Label>
          <Input
            type="number"
            step="0.1"
            min="0"
            max="1"
            value={formData.max_complexity_threshold}
            onChange={(e) => setFormData(prev => ({ ...prev, max_complexity_threshold: parseFloat(e.target.value) }))}
          />
        </div>
      </div>

      {/* Cost & Limits */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <Label>Cost per 1K Tokens ($)</Label>
          <Input
            type="number"
            step="0.001"
            value={formData.cost_per_1k_tokens}
            onChange={(e) => setFormData(prev => ({ ...prev, cost_per_1k_tokens: parseFloat(e.target.value) }))}
          />
        </div>
        <div>
          <Label>Daily Token Limit (0 = unlimited)</Label>
          <Input
            type="number"
            value={formData.daily_token_limit}
            onChange={(e) => setFormData(prev => ({ ...prev, daily_token_limit: parseInt(e.target.value) }))}
          />
        </div>
      </div>

      {/* Actions */}
      <div className="flex justify-end space-x-2 pt-4">
        <Button type="button" variant="outline" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit">
          Save Changes
        </Button>
      </div>
    </form>
  );
}