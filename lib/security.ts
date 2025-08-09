interface RateLimitConfig {
  windowMs: number
  maxRequests: number
  keyGenerator?: (req: any) => string
}

class RateLimiter {
  private requests: Map<string, { count: number; resetTime: number }> = new Map()

  constructor(private config: RateLimitConfig) {}

  isAllowed(key: string): boolean {
    const now = Date.now()
    const record = this.requests.get(key)

    if (!record || now > record.resetTime) {
      this.requests.set(key, {
        count: 1,
        resetTime: now + this.config.windowMs
      })
      return true
    }

    if (record.count >= this.config.maxRequests) {
      return false
    }

    record.count++
    return true
  }

  getRemainingRequests(key: string): number {
    const record = this.requests.get(key)
    if (!record || Date.now() > record.resetTime) {
      return this.config.maxRequests
    }
    return Math.max(0, this.config.maxRequests - record.count)
  }

  getResetTime(key: string): number {
    const record = this.requests.get(key)
    if (!record || Date.now() > record.resetTime) {
      return Date.now() + this.config.windowMs
    }
    return record.resetTime
  }
}

// Rate limiters for different endpoints
export const apiRateLimiter = new RateLimiter({
  windowMs: 60 * 1000, // 1 minute
  maxRequests: 100
})

export const deploymentRateLimiter = new RateLimiter({
  windowMs: 60 * 1000, // 1 minute
  maxRequests: 10
})

export const authRateLimiter = new RateLimiter({
  windowMs: 15 * 60 * 1000, // 15 minutes
  maxRequests: 5
})

// Audit logging
export interface AuditEvent {
  userId: string
  action: string
  resource: string
  resourceId?: string
  metadata?: Record<string, any>
  timestamp: Date
  ipAddress?: string
  userAgent?: string
}

class AuditLogger {
  private events: AuditEvent[] = []

  log(event: Omit<AuditEvent, 'timestamp'>): void {
    this.events.push({
      ...event,
      timestamp: new Date()
    })

    // In a real implementation, this would send to a logging service
    console.log('Audit Event:', event)
  }

  getEvents(userId?: string, action?: string): AuditEvent[] {
    return this.events.filter(event => {
      if (userId && event.userId !== userId) return false
      if (action && event.action !== action) return false
      return true
    })
  }
}

export const auditLogger = new AuditLogger()

// Security validation functions
export function validateDeploymentPermissions(
  userRoles: string[],
  requiredPermissions: string[]
): boolean {
  // Check if user has required permissions
  const hasPermission = requiredPermissions.some(permission => 
    userRoles.includes(permission) || userRoles.includes('admin')
  )
  
  return hasPermission
}

export function sanitizeInput(input: string): string {
  // Basic input sanitization
  return input
    .replace(/<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '')
    .replace(/javascript:/gi, '')
    .replace(/on\w+\s*=/gi, '')
    .trim()
}

export function validateJobAccess(
  jobOwnerId: string,
  currentUserId: string,
  userRoles: string[]
): boolean {
  // Job owner can always access
  if (jobOwnerId === currentUserId) return true
  
  // Admins can access all jobs
  if (userRoles.includes('admin') || userRoles.includes('superuser')) return true
  
  // Team members can access team jobs (would need team membership check)
  return false
}
