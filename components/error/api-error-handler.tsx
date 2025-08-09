'use client'

import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { AlertCircle, RefreshCw } from 'lucide-react'

interface ApiErrorHandlerProps {
  error: any
  onRetry?: () => void
  className?: string
}

export function ApiErrorHandler({ error, onRetry, className }: ApiErrorHandlerProps) {
  const getErrorMessage = (error: any): string => {
    if (error?.response?.data?.detail) {
      return error.response.data.detail
    }
    if (error?.message) {
      return error.message
    }
    return 'An unexpected error occurred'
  }

  const getErrorCode = (error: any): string | null => {
    return error?.response?.status?.toString() || null
  }

  const isNetworkError = (error: any): boolean => {
    return error?.code === 'NETWORK_ERROR' || error?.message?.includes('Network Error')
  }

  const isAuthError = (error: any): boolean => {
    return error?.response?.status === 401 || error?.response?.status === 403
  }

  const errorCode = getErrorCode(error)
  const errorMessage = getErrorMessage(error)
  const isNetwork = isNetworkError(error)
  const isAuth = isAuthError(error)

  return (
    <Alert className={`border-red-200 bg-red-50 ${className}`}>
      <AlertCircle className="h-4 w-4 text-red-600" />
      <AlertDescription className="text-red-800">
        <div className="space-y-3">
          <div>
            <p className="font-medium flex items-center space-x-2">
              <span>Error</span>
              {errorCode && (
                <span className="text-xs bg-red-200 px-2 py-1 rounded">
                  {errorCode}
                </span>
              )}
            </p>
            <p className="text-sm mt-1">{errorMessage}</p>
          </div>

          {isNetwork && (
            <div className="text-sm">
              <p className="font-medium">Network Error</p>
              <p>Please check your internet connection and try again.</p>
            </div>
          )}

          {isAuth && (
            <div className="text-sm">
              <p className="font-medium">Authentication Error</p>
              <p>You may need to log in again or contact an administrator.</p>
            </div>
          )}

          <div className="flex items-center space-x-2">
            {onRetry && (
              <Button
                variant="outline"
                size="sm"
                onClick={onRetry}
                className="border-red-300 text-red-700 hover:bg-red-100"
              >
                <RefreshCw className="h-4 w-4 mr-2" />
                Retry
              </Button>
            )}
            
            {errorCode && (
              <Button
                variant="outline"
                size="sm"
                asChild
                className="border-red-300 text-red-700 hover:bg-red-100"
              >
                <a
                  href={`https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/${errorCode}`}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  <div className="h-4 w-4 mr-2">↗</div>
                  Learn More
                </a>
              </Button>
            )}
          </div>
        </div>
      </AlertDescription>
    </Alert>
  )
}
