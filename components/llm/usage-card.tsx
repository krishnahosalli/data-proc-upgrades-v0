"use client";

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Activity, Clock, CheckCircle, AlertCircle } from 'lucide-react';

interface LLMUsageCardProps {
  providerName: string;
  totalCost: number;
  totalTokens: number;
  totalRequests: number;
  successRate: number;
  averageResponseTime: number;
  isEnabled: boolean;
  isPrimary: boolean;
  isSecondary: boolean;
}

export default function LLMUsageCard({
  providerName,
  totalCost,
  totalTokens,
  totalRequests,
  successRate,
  averageResponseTime,
  isEnabled,
  isPrimary,
  isSecondary
}: LLMUsageCardProps) {
  
  const getStatusBadge = () => {
    if (!isEnabled) {
      return <span className="px-2 py-1 bg-gray-200 text-gray-800 rounded text-xs">Disabled</span>;
    }
    if (isPrimary) {
      return <span className="px-2 py-1 bg-green-500 text-white rounded text-xs">Primary</span>;
    }
    if (isSecondary) {
      return <span className="px-2 py-1 bg-blue-500 text-white rounded text-xs">Secondary</span>;
    }
    return <span className="px-2 py-1 border border-gray-300 text-gray-700 rounded text-xs">Available</span>;
  };

  const getHealthIcon = () => {
    if (!isEnabled) {
      return <AlertCircle className="w-4 h-4 text-gray-400" />;
    }
    if (successRate >= 0.95) {
      return <CheckCircle className="w-4 h-4 text-green-500" />;
    }
    if (successRate >= 0.8) {
      return <CheckCircle className="w-4 h-4 text-yellow-500" />;
    }
    return <AlertCircle className="w-4 h-4 text-red-500" />;
  };

  return (
    <Card className="w-full">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg capitalize">{providerName}</CardTitle>
          <div className="flex items-center space-x-2">
            {getHealthIcon()}
            {getStatusBadge()}
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 gap-4">
          {/* Cost Section */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Total Cost</span>
              <span className="font-semibold">${totalCost.toFixed(2)}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Tokens</span>
              <span className="text-sm">{totalTokens.toLocaleString()}</span>
            </div>
          </div>

          {/* Performance Section */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Requests</span>
              <span className="text-sm">{totalRequests.toLocaleString()}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Success Rate</span>
              <span className={`text-sm font-medium ${successRate >= 0.95 ? 'text-green-600' : successRate >= 0.8 ? 'text-yellow-600' : 'text-red-600'}`}>
                {(successRate * 100).toFixed(1)}%
              </span>
            </div>
          </div>
        </div>

        {/* Response Time */}
        <div className="mt-4 pt-3 border-t">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <Clock className="w-4 h-4 text-gray-400" />
              <span className="text-sm text-gray-600">Avg Response Time</span>
            </div>
            <span className="text-sm font-medium">{averageResponseTime.toFixed(1)}s</span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}