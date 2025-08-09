interface RepositoryStatusBadgeProps {
  status: string
  className?: string
}

export function RepositoryStatusBadge({ status, className }: RepositoryStatusBadgeProps) {
  const getStatusConfig = (status: string) => {
    switch (status) {
      case 'valid':
        return {
          icon: '✓',
          label: 'Valid',
          className: 'bg-green-100 text-green-800 border-green-200'
        }
      case 'invalid':
        return {
          icon: '✗',
          label: 'Invalid',
          className: 'bg-red-100 text-red-800 border-red-200'
        }
      case 'validating':
        return {
          icon: '⏳',
          label: 'Validating',
          className: 'bg-yellow-100 text-yellow-800 border-yellow-200'
        }
      case 'warning':
        return {
          icon: '⚠️',
          label: 'Warning',
          className: 'bg-orange-100 text-orange-800 border-orange-200'
        }
      case 'unknown':
      default:
        return {
          icon: '?',
          label: 'Unknown',
          className: 'bg-gray-100 text-gray-800 border-gray-200'
        }
    }
  }

  const config = getStatusConfig(status)

  return (
    <div className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${config.className} ${className}`}>
      <span className="mr-1">{config.icon}</span>
      {config.label}
    </div>
  )
}
