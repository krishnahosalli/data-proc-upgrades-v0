import { z } from 'zod'

// Job validation schemas
export const jobCreateSchema = z.object({
  name: z.string().min(1, 'Job name is required').max(100, 'Job name too long'),
  description: z.string().max(500, 'Description too long').optional(),
  current_version: z.string().optional(),
  target_version: z.string().optional(),
  project: z.string().min(1, 'Project is required'),
  team: z.string().optional(),
  repository_url: z.string().url('Invalid repository URL').optional().or(z.literal('')),
  file_path: z.string().optional(),
  repository_branch: z.string().optional(),
  dependencies: z.array(z.string()).optional(),
  metadata: z.record(z.string(), z.any()).optional(),
})

export const jobUpdateSchema = jobCreateSchema.partial()

// Repository validation schemas
export const repositoryLinkSchema = z.object({
  repository_url: z.string().url('Invalid repository URL'),
  file_path: z.string().optional(),
  branch: z.string().min(1, 'Branch is required').default('main'),
  validate_connection: z.boolean().default(true),
})

// Deployment validation schemas
export const deploymentConfigSchema = z.object({
  strategy: z.enum(['blue_green', 'canary', 'rolling', 'immediate']),
  canary_percentage: z.number().min(1).max(100).optional(),
  rollout_duration_minutes: z.number().min(1).max(1440).optional(),
  health_check_timeout_minutes: z.number().min(1).max(60).default(10),
  auto_promote: z.boolean().default(false),
  rollback_on_failure: z.boolean().default(true),
})

// Staging validation schemas
export const stagingConfigSchema = z.object({
  environment_type: z.enum(['isolated', 'shared']).default('isolated'),
  resource_quota: z.object({
    cpu: z.string().default('2'),
    memory: z.string().default('4Gi'),
    storage: z.string().default('10Gi'),
  }).optional(),
  ttl_hours: z.number().min(1).max(168).default(24),
  auto_cleanup: z.boolean().default(true),
})

// Validation result types
export type JobCreateInput = z.infer<typeof jobCreateSchema>
export type JobUpdateInput = z.infer<typeof jobUpdateSchema>
export type RepositoryLinkInput = z.infer<typeof repositoryLinkSchema>
export type DeploymentConfigInput = z.infer<typeof deploymentConfigSchema>
export type StagingConfigInput = z.infer<typeof stagingConfigSchema>

// Validation helper functions
export function validateJobCreate(data: unknown): JobCreateInput {
  return jobCreateSchema.parse(data)
}

export function validateJobUpdate(data: unknown): JobUpdateInput {
  return jobUpdateSchema.parse(data)
}

export function validateRepositoryLink(data: unknown): RepositoryLinkInput {
  return repositoryLinkSchema.parse(data)
}

export function validateDeploymentConfig(data: unknown): DeploymentConfigInput {
  return deploymentConfigSchema.parse(data)
}

export function validateStagingConfig(data: unknown): StagingConfigInput {
  return stagingConfigSchema.parse(data)
}

// Form validation helpers
export function getFieldError(error: z.ZodError, field: string): string | undefined {
  const fieldError = error.issues.find(err => err.path.includes(field))
  return fieldError?.message
}

export function hasFieldError(error: z.ZodError | null, field: string): boolean {
  if (!error) return false
  return error.issues.some(err => err.path.includes(field))
}
