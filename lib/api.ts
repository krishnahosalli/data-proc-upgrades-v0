/**
 * API client for job and repository operations
 */

// Base API configuration
const API_BASE = '/api';

// Helper function for API requests
async function apiRequest(endpoint: string, options: RequestInit = {}) {
  const url = `${API_BASE}${endpoint}`;
  
  const config: RequestInit = {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  };

  const response = await fetch(url, config);
  
  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`API Error ${response.status}: ${errorText}`);
  }
  
  return response.json();
}

// Jobs API
export const jobsApi = {
  // Repository operations
  linkJobRepository: async (jobId: string, data: {
    repository_url: string;
    file_path?: string;
    branch?: string;
    validate_connection?: boolean;
  }) => {
    return apiRequest(`/jobs/${jobId}/repository/link`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  autoDetectJobRepository: async (jobId: string) => {
    return apiRequest(`/jobs/${jobId}/repository/auto-detect`, {
      method: 'POST',
    });
  },

  validateRepository: async (repositoryUrl: string, filePath?: string, branch: string = 'main') => {
    const params = new URLSearchParams({
      repository_url: repositoryUrl,
      branch,
    });
    
    if (filePath) {
      params.append('file_path', filePath);
    }
    
    return apiRequest(`/jobs/repository/validate?${params}`, {
      method: 'POST',
    });
  },

  // Job operations
  getJob: async (jobId: string) => {
    return apiRequest(`/jobs/${jobId}`);
  },

  createJob: async (jobData: any) => {
    return apiRequest('/jobs', {
      method: 'POST',
      body: JSON.stringify(jobData),
    });
  },

  updateJob: async (jobId: string, jobData: any) => {
    return apiRequest(`/jobs/${jobId}`, {
      method: 'PUT',
      body: JSON.stringify(jobData),
    });
  },

  // Discovery operations
  discoverJobs: async (params: Record<string, string> = {}) => {
    const queryParams = new URLSearchParams(params);
    return apiRequest(`/jobs/discover?${queryParams}`);
  },

  createJobsFromClusters: async (clusterIds: string[]) => {
    return apiRequest('/jobs/create-from-clusters', {
      method: 'POST',
      body: JSON.stringify({ cluster_ids: clusterIds }),
    });
  },

  // Repository status operations
  getRepositoryStatus: async () => {
    return apiRequest('/jobs/repository/status');
  },

  bulkValidateRepositories: async () => {
    return apiRequest('/jobs/repository/bulk-validate', {
      method: 'POST',
    });
  },

  autoDetectMissingRepositories: async () => {
    return apiRequest('/jobs/repository/auto-detect-missing', {
      method: 'POST',
    });
  },
};

// Repository API (direct endpoints)
export const repositoryApi = {
  linkJobToRepository: async (jobId: string, data: any) => {
    return apiRequest(`/repository/${jobId}/link`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  validateRepository: async (repositoryUrl: string, filePath?: string, branch: string = 'main') => {
    const params = new URLSearchParams({
      repository_url: repositoryUrl,
      branch,
    });
    
    if (filePath) {
      params.append('file_path', filePath);
    }
    
    return apiRequest(`/repository/validate?${params}`, {
      method: 'POST',
    });
  },

  autoDetectRepository: async (jobId: string) => {
    return apiRequest(`/repository/${jobId}/auto-detect`, {
      method: 'POST',
    });
  },

  getJobRepositoryInfo: async (jobId: string) => {
    return apiRequest(`/repository/${jobId}/info`);
  },
};

export default { jobsApi, repositoryApi };
