'use client'

import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Progress } from '@/components/ui/progress'
import { jobsApi } from '@/lib/api'
import { toast } from 'sonner'
import { Search, CheckCircle, AlertCircle, Zap, GitBranch, XCircle, AlertTriangle } from 'lucide-react'

interface AutoDetectDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  jobId: string
  jobName: string
}

export function AutoDetectDialog({
  open,
  onOpenChange,
  jobId,
  jobName
}: AutoDetectDialogProps) {
  const queryClient = useQueryClient()
  const [detectionResult, setDetectionResult] = useState<any>(null)

  const autoDetectMutation = useMutation({
    mutationFn: () => jobsApi.autoDetectJobRepository(jobId),
    onSuccess: (result) => {
      setDetectionResult(result)
      if (result.detection_result?.detected) {
        toast.success('Repository auto-detected and linked successfully!')
        queryClient.invalidateQueries({ queryKey: ['job', jobId] })
      } else {
        toast.info('No repository could be auto-detected')
      }
    },
    onError: (error: any) => {
      toast.error(`Auto-detection failed: ${error.message}`)
      setDetectionResult({
        detection_result: {
          detected: false,
          error: error.message
        }
      })
    }
  })

  const handleAutoDetect = () => {
    setDetectionResult(null)
    autoDetectMutation.mutate()
  }

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'text-green-600'
    if (confidence >= 0.6) return 'text-yellow-600'
    return 'text-red-600'
  }

  const getConfidenceLabel = (confidence: number) => {
    if (confidence >= 0.8) return 'High'
    if (confidence >= 0.6) return 'Medium'
    return 'Low'
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle className="flex items-center space-x-2">
            <Zap className="h-5 w-5" />
            <span>Auto-Detect Repository</span>
          </DialogTitle>
          <DialogDescription>
            Automatically detect and link the repository for "{jobName}" based on job metadata and configuration.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {/* Detection Process */}
          {autoDetectMutation.isPending && (
            <div className="space-y-4">
              <div className="flex items-center space-x-2">
                <Search className="h-4 w-4 animate-spin" />
                <span className="text-sm">Analyzing job metadata...</span>
              </div>
              <Progress value={65} className="w-full" />
              <div className="text-xs text-gray-500 space-y-1">
                <p>✓ Checking file URIs</p>
                <p>✓ Analyzing job labels</p>
                <p>→ Examining environment variables</p>
                <p>  Validating repository connections</p>
              </div>
            </div>
          )}

          {/* Detection Results */}
          {detectionResult && (
            <div className="space-y-4">
              {detectionResult.detection_result?.detected ? (
                <Alert className="border-green-200 bg-green-50">
                  <CheckCircle className="h-4 w-4 text-green-600" />
                  <AlertDescription className="text-green-800">
                    <div className="space-y-3">
                      <p className="font-medium">Repository successfully detected and linked!</p>
                      
                      <div className="grid grid-cols-2 gap-4 text-sm">
                        <div>
                          <p className="font-medium">Repository URL:</p>
                          <p className="font-mono text-xs bg-white p-2 rounded border">
                            {detectionResult.detection_result.repository_url}
                          </p>
                        </div>
                        
                        {detectionResult.detection_result.file_path && (
                          <div>
                            <p className="font-medium">File Path:</p>
                            <p className="font-mono text-xs bg-white p-2 rounded border">
                              {detectionResult.detection_result.file_path}
                            </p>
                          </div>
                        )}
                        
                        <div>
                          <p className="font-medium">Branch:</p>
                          <div className="flex items-center space-x-1">
                            <GitBranch className="h-3 w-3" />
                            <span>{detectionResult.detection_result.branch}</span>
                          </div>
                        </div>
                        
                        <div>
                          <p className="font-medium">Repository Type:</p>
                          <Badge variant="outline">
                            {detectionResult.detection_result.repository_type}
                          </Badge>
                        </div>
                      </div>

                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium">Detection Confidence:</p>
                          <div className="flex items-center space-x-2">
                            <Progress 
                              value={detectionResult.detection_result.confidence * 100} 
                              className="w-24 h-2" 
                            />
                            <span className={`text-sm font-medium ${getConfidenceColor(detectionResult.detection_result.confidence)}`}>
                              {getConfidenceLabel(detectionResult.detection_result.confidence)} 
                              ({(detectionResult.detection_result.confidence * 100).toFixed(0)}%)
                            </span>
                          </div>
                        </div>
                        
                        <Badge variant="outline">
                          Method: {detectionResult.detection_result.detection_method}
                        </Badge>
                      </div>

                      {detectionResult.detection_result.validation && (
                        <div>
                          <p className="font-medium">Validation Status:</p>
                          <div className="flex items-center space-x-2 mt-1">
                            {detectionResult.detection_result.validation.accessible ? (
                              <>
                                <CheckCircle className="h-4 w-4 text-green-600" />
                                <span className="text-sm">Repository is accessible</span>
                              </>
                            ) : (
                              <>
                                <XCircle className="h-4 w-4 text-red-600" />
                                <span className="text-sm">Repository access issues detected</span>
                              </>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  </AlertDescription>
                </Alert>
              ) : (
                <Alert className="border-yellow-200 bg-yellow-50">
                  <AlertTriangle className="h-4 w-4 text-yellow-600" />
                  <AlertDescription className="text-yellow-800">
                    <div className="space-y-2">
                      <p className="font-medium">No repository could be auto-detected</p>
                      <p className="text-sm">
                        {detectionResult.detection_result?.error || 
                         'The job metadata does not contain sufficient information to automatically detect a repository.'}
                      </p>
                      <div className="mt-3">
                        <p className="text-sm font-medium">Suggestions:</p>
                        <ul className="text-sm list-disc list-inside space-y-1 mt-1">
                          <li>Manually link the repository using the "Link Repository" option</li>
                          <li>Ensure job labels include repository information</li>
                          <li>Check that file URIs point to repository locations</li>
                          <li>Verify environment variables contain repository references</li>
                        </ul>
                      </div>
                    </div>
                  </AlertDescription>
                </Alert>
              )}
            </div>
          )}

          {/* Initial State */}
          {!autoDetectMutation.isPending && !detectionResult && (
            <div className="text-center py-8">
              <Search className="h-16 w-16 mx-auto text-gray-400 mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">Ready to Auto-Detect</h3>
              <p className="text-gray-500 mb-4">
                We'll analyze the job metadata to automatically find and link the source repository.
              </p>
              <div className="text-sm text-gray-500 space-y-1">
                <p>Detection methods include:</p>
                <ul className="list-disc list-inside space-y-1">
                  <li>File URI analysis</li>
                  <li>Job label inspection</li>
                  <li>Environment variable scanning</li>
                  <li>Naming pattern recognition</li>
                </ul>
              </div>
            </div>
          )}
        </div>

        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => onOpenChange(false)}
          >
            Close
          </Button>
          {!detectionResult?.detection_result?.detected && (
            <Button
              onClick={handleAutoDetect}
              disabled={autoDetectMutation.isPending}
            >
              {autoDetectMutation.isPending ? 'Detecting...' : 'Start Auto-Detection'}
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
