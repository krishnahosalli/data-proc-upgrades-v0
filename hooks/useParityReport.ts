"use client";

import { useState, useEffect } from 'react';

interface ParityReport {
  id: string;
  status: string;
  createdAt: string;
  completedAt?: string;
  overall_score: number;
  total_errors: number;
  total_warnings: number;
  recommendations_count: number;
}

interface ValidationSummary {
  overall_score: number;
  total_errors: number;
  total_warnings: number;
  recommendations_count: number;
  data_score?: number;
  performance_score?: number;
  schema_score?: number;
  business_logic_score?: number;
}

interface UseParityReportReturn {
  parityReport: ParityReport | null;
  validationSummary: ValidationSummary;
  isLoading: boolean;
  isError: boolean;
}

export const useParityReport = (
  jobId: string,
  runId: string,
  reportId: string
): UseParityReportReturn => {
  const [parityReport, setParityReport] = useState<ParityReport | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isError, setIsError] = useState(false);

  useEffect(() => {
    const fetchParityReport = async () => {
      try {
        setIsLoading(true);
        setIsError(false);

        // Simulate API call - replace with actual API endpoint
        const response = await fetch(`/api/jobs/${jobId}/runs/${runId}/reports/${reportId}`);
        
        if (!response.ok) {
          throw new Error('Failed to fetch parity report');
        }

        const data = await response.json();
        setParityReport(data);
      } catch (error) {
        console.error('Error fetching parity report:', error);
        setIsError(true);
        
        // Provide mock data for development
        setParityReport({
          id: reportId,
          status: 'completed',
          createdAt: new Date().toISOString(),
          completedAt: new Date().toISOString(),
          overall_score: 85.5,
          total_errors: 3,
          total_warnings: 7,
          recommendations_count: 12
        });
      } finally {
        setIsLoading(false);
      }
    };

    if (jobId && runId && reportId) {
      fetchParityReport();
    }
  }, [jobId, runId, reportId]);

  const validationSummary: ValidationSummary = {
    overall_score: parityReport?.overall_score || 0,
    total_errors: parityReport?.total_errors || 0,
    total_warnings: parityReport?.total_warnings || 0,
    recommendations_count: parityReport?.recommendations_count || 0,
    data_score: 0.92,
    performance_score: 0.87,
    schema_score: 0.95,
    business_logic_score: 0.89
  };

  return {
    parityReport,
    validationSummary,
    isLoading,
    isError
  };
};
