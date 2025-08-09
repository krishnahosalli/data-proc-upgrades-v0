'use client'

import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Checkbox } from '@/components/ui/checkbox'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { jobsApi } from '@/lib/api'
import { toast } from 'sonner'
import { Settings, CheckCircle } from 'lucide-react'

// Temporary icon replacements until lucide-react version is resolved
const GitBranch = Settings; 
const Link = Settings;
const AlertTriangle = Settings;
const ExternalLink = Settings;

interface RepositoryLinkDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  jobId: string
  currentRepository?: {
    url: string
    filePath: string
    branch: string
    status: string
  }
}

export function RepositoryLinkDialog({
  open,
  onOpenChange,
  jobId,
  currentRepository
}: RepositoryLinkDialogProps) {
  const queryClient = useQueryClient()
  const [repositoryUrl, setRepositoryUrl] = useState(currentRepository?.url || '')
  const [filePath, setFilePath] = useState(currentRepository?.filePath || '')
  const [branch, setBranch] = useState(currentRepository?.branch || 'main')
  const [validateConnection, setValidateConnection] = useState(true)
  const [validationResult, setValidationResult] = useState<any>(null)

  const linkRepositoryMutation = useMutation({
    mutationFn: (data: any) => jobsApi.linkJobRepository(jobId, data),
    onSuccess: () => {
      toast.success('Repository linked successfully')
      queryClient.invalidateQueries({ queryKey: ['job', jobId] })
      onOpenChange(false)
      resetForm()
    },
    onError: (error: any) => {
      toast.error(`Failed to link repository: ${error.message}`)
    }
  })

  const validateRepositoryMutation = useMutation({
    mutationFn: (data: any) => jobsApi.validateRepository(data.repository_url, data.file_path, data.branch),
    onSuccess: (result) => {
      setValidationResult(result)
      if (result.valid) {
        toast.success('Repository validation successful')
      } else {
        toast.error(`Repository validation failed: ${result.error_message}`)
      }
    },
    onError: (error: any) => {
      toast.error(`Validation failed: ${error.message}`)
      setValidationResult({ valid: false, error_message: error.message })
    }
  })

  const resetForm = () => {
    setRepositoryUrl('')
    setFilePath('')
    setBranch('main')
    setValidateConnection(true)
    setValidationResult(null)
  }

  const handleValidate = () => {
    if (!repositoryUrl.trim()) {
      toast.error('Repository URL is required')
      return
    }

    validateRepositoryMutation.mutate({
      repository_url: repositoryUrl,
      file_path: filePath,
      branch: branch
    })
  }

  const handleSubmit = () => {
    if (!repositoryUrl.trim()) {
      toast.error('Repository URL is required')
      return
    }

    linkRepositoryMutation.mutate({
      repository_url: repositoryUrl,
      file_path: filePath,
      branch: branch,
      validate_connection: validateConnection
    })
  }

  const getRepositoryType = (url: string) => {
    if (url.includes('github.com')) return 'GitHub'
    if (url.includes('gitlab.com')) return 'GitLab'
    if (url.includes('bitbucket.org')) return 'Bitbucket'
    if (url.startsWith('gs://')) return 'Google Cloud Storage'
    return 'Unknown'
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <div className="space-y-4">
          <div className="flex items-center space-x-2">
            <Link className="h-5 w-5" />
            <h2 className="text-lg font-semibold">{currentRepository ? 'Update' : 'Link'} Repository</h2>
          </div>
          <p className="text-sm text-muted-foreground">
            {currentRepository 
              ? 'Update the repository connection for this job'
              : 'Link this job to its source code repository for better tracking and automation'
            }
          </p>
        </div>

        <div className="space-y-6">
          {/* Repository URL */}
          <div className="space-y-2">
            <Label htmlFor="repository-url">Repository URL *</Label>
            <Input
              id="repository-url"
              placeholder="https://github.com/username/repository"
              value={repositoryUrl}
              onChange={(e) => setRepositoryUrl(e.target.value)}
            />
            {repositoryUrl && (
              <div className="flex items-center space-x-2">
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                  {getRepositoryType(repositoryUrl)}
                </span>
                {repositoryUrl.startsWith('http') && (
                  <a
                    href={repositoryUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-600 hover:text-blue-800 text-sm flex items-center space-x-1"
                  >
                    <ExternalLink className="h-3 w-3" />
                    <span>View Repository</span>
                  </a>
                )}
              </div>
            )}
          </div>

          {/* File Path */}
          <div className="space-y-2">
            <Label htmlFor="file-path">Main File Path (Optional)</Label>
            <Input
              id="file-path"
              placeholder="src/main.py or jobs/etl_job.py"
              value={filePath}
              onChange={(e) => setFilePath(e.target.value)}
            />
            <p className="text-sm text-gray-500">
              Path to the main job file within the repository
            </p>
          </div>

          {/* Branch */}
          <div className="space-y-2">
            <Label htmlFor="branch">Branch</Label>
            <div className="flex items-center space-x-2">
              <GitBranch className="h-4 w-4 text-gray-500" />
              <Select value={branch} onValueChange={setBranch}>
                <SelectTrigger className="flex-1">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="main">main</SelectItem>
                  <SelectItem value="master">master</SelectItem>
                  <SelectItem value="develop">develop</SelectItem>
                  <SelectItem value="staging">staging</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          {/* Validation Option */}
          <div className="flex items-center space-x-2">
            <Checkbox
              id="validate-connection"
              checked={validateConnection}
              onCheckedChange={(checked) => setValidateConnection(checked as boolean)}
            />
            <Label htmlFor="validate-connection" className="text-sm">
              Validate repository connection
            </Label>
          </div>

          {/* Validation Button */}
          <div className="flex justify-start">
            <Button
              variant="outline"
              onClick={handleValidate}
              disabled={!repositoryUrl.trim() || validateRepositoryMutation.isPending}
            >
              {validateRepositoryMutation.isPending ? 'Validating...' : 'Test Connection'}
            </Button>
          </div>

          {/* Validation Results */}
          {validationResult && (
            <Alert className={validationResult.valid ? 'border-green-200 bg-green-50' : 'border-red-200 bg-red-50'}>
              <div className="flex items-center space-x-2">
                {validationResult.valid ? (
                  <CheckCircle className="h-4 w-4 text-green-600" />
                ) : (
                  <AlertTriangle className="h-4 w-4 text-red-600" />
                )}
                <AlertDescription className={validationResult.valid ? 'text-green-800' : 'text-red-800'}>
                  {validationResult.valid ? (
                    <div>
                      <p className="font-medium">Repository connection successful!</p>
                      {validationResult.metadata && (
                        <div className="mt-2 space-y-1 text-sm">
                          {validationResult.metadata.name && (
                            <p>Repository: {validationResult.metadata.name}</p>
                          )}
                          {validationResult.metadata.description && (
                            <p>Description: {validationResult.metadata.description}</p>
                          )}
                          {validationResult.file_exists !== undefined && (
                            <p>File exists: {validationResult.file_exists ? 'Yes' : 'No'}</p>
                          )}
                        </div>
                      )}
                    </div>
                  ) : (
                    <div>
                      <p className="font-medium">Repository validation failed</p>
                      <p className="mt-1">{validationResult.error_message}</p>
                    </div>
                  )}
                </AlertDescription>
              </div>
            </Alert>
          )}
        </div>

        <div className="flex space-x-2 pt-4">
          <Button
            variant="outline"
            onClick={() => {
              onOpenChange(false)
              resetForm()
            }}
          >
            Cancel
          </Button>
          <Button
            onClick={handleSubmit}
            disabled={!repositoryUrl.trim() || linkRepositoryMutation.isPending}
          >
            {linkRepositoryMutation.isPending ? 'Linking...' : 'Link Repository'}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  )
}
