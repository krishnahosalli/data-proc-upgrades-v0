"use client";

import React, { useState, useEffect } from 'react';
import { Card, CardContent } from '@mui/material';
import { formatScore } from '@/utils/formatScore';
import { useParityReport } from '@/hooks/useParityReport';
import Progress from '@/components/Progress';

interface PageProps {
  params: Promise<{
    id: string;
    runId: string;
    reportId: string;
  }>;
}

export default function ParityReportPage({ params }: PageProps) {
  const [resolvedParams, setResolvedParams] = useState<{
    id: string;
    runId: string;
    reportId: string;
  } | null>(null);

  useEffect(() => {
    params.then(setResolvedParams);
  }, [params]);

  const { parityReport, validationSummary, isLoading, isError } = useParityReport(
    resolvedParams?.id || '',
    resolvedParams?.runId || '',
    resolvedParams?.reportId || ''
  );

  if (!resolvedParams || isLoading) {
    return (
      <div className="text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
        <div className="mt-4 text-gray-600">Loading parity report...</div>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="text-center py-8 text-gray-500">
        <div>Error loading parity report</div>
      </div>
    );
  }

  const { id, runId, reportId } = resolvedParams;

  return (
    <div className="flex flex-col space-y-4">
      <div className="text-center">
        <div className="text-2xl font-bold text-blue-600">
          {formatScore(validationSummary.overall_score)}
        </div>
        <span className="text-sm text-gray-500">Overall Score</span>
      </div>
      <div className="text-center">
        <div className="text-2xl font-bold text-red-600">
          {validationSummary.total_errors}
        </div>
        <span className="text-sm text-gray-500">Errors</span>
      </div>
      <div className="text-center">
        <div className="text-2xl font-bold text-yellow-600">
          {validationSummary.total_warnings}
        </div>
        <span className="text-sm text-gray-500">Warnings</span>
      </div>
      <div className="text-center">
        <div className="text-2xl font-bold text-green-600">
          {validationSummary.recommendations_count}
        </div>
        <span className="text-sm text-gray-500">Recommendations</span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-8">
        <Card>
          <CardContent>
            <h3 className="text-lg font-semibold mb-4">Data Accuracy</h3>
            <div className="flex justify-between items-center mb-2">
              <span>Score:</span>
              <span className="font-mono">{formatScore(validationSummary.data_score || 0)}</span>
            </div>
            <Progress value={(validationSummary.data_score || 0) * 100} />
          </CardContent>
        </Card>

        <Card>
          <CardContent>
            <h3 className="text-lg font-semibold mb-4">Performance</h3>
            <div className="flex justify-between items-center mb-2">
              <span>Score:</span>
              <span className="font-mono">{formatScore(validationSummary.performance_score || 0)}</span>
            </div>
            <Progress value={(validationSummary.performance_score || 0) * 100} />
          </CardContent>
        </Card>

        <Card>
          <CardContent>
            <h3 className="text-lg font-semibold mb-4">Schema Compliance</h3>
            <div className="flex justify-between items-center mb-2">
              <span>Score:</span>
              <span className="font-mono">{formatScore(validationSummary.schema_score || 0)}</span>
            </div>
            <Progress value={(validationSummary.schema_score || 0) * 100} />
          </CardContent>
        </Card>

        <Card>
          <CardContent>
            <h3 className="text-lg font-semibold mb-4">Business Logic</h3>
            <div className="flex justify-between items-center mb-2">
              <span>Score:</span>
              <span className="font-mono">{formatScore(validationSummary.business_logic_score || 0)}</span>
            </div>
            <Progress value={(validationSummary.business_logic_score || 0) * 100} />
          </CardContent>
        </Card>
      </div>

      <div className="mt-8">
        <Card>
          <CardContent>
            <h3 className="text-lg font-semibold mb-4">Report Details</h3>
            <div className="space-y-2">
              <div className="flex justify-between">
                <span>Report ID:</span>
                <span className="font-mono">{reportId}</span>
              </div>
              <div className="flex justify-between">
                <span>Job ID:</span>
                <span className="font-mono">{id}</span>
              </div>
              <div className="flex justify-between">
                <span>Run ID:</span>
                <span className="font-mono">{runId}</span>
              </div>
              <div className="flex justify-between">
                <span>Status:</span>
                <span className="px-2 py-1 bg-green-100 text-green-800 rounded-full text-sm">
                  {parityReport?.status || 'Completed'}
                </span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
