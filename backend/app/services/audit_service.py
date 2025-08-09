"""Audit logging service for security and compliance"""

from typing import Dict, Any, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text, and_
from datetime import datetime, timedelta
import json
import logging
from enum import Enum

from app.models.user import User
from app.core.redis import redis_service

logger = logging.getLogger(__name__)

class AuditEventType(str, Enum):
    """Audit event types"""
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    USER_CREATED = "user_created"
    USER_UPDATED = "user_updated"
    USER_DELETED = "user_deleted"
    JOB_CREATED = "job_created"
    JOB_UPDATED = "job_updated"
    JOB_DELETED = "job_deleted"
    UPGRADE_STARTED = "upgrade_started"
    UPGRADE_COMPLETED = "upgrade_completed"
    UPGRADE_FAILED = "upgrade_failed"
    PR_CREATED = "pr_created"
    PR_MERGED = "pr_merged"
    BULK_OPERATION = "bulk_operation"
    SECURITY_VIOLATION = "security_violation"
    PERMISSION_DENIED = "permission_denied"
    DATA_EXPORT = "data_export"
    CONFIG_CHANGED = "config_changed"

class AuditService:
    """Service for audit logging and security monitoring"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.redis = redis_service
    
    async def log_event(
        self,
        event_type: AuditEventType,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Dict[str, Any] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log an audit event"""
        
        event_data = {
            "event_type": event_type.value,
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "details": details or {},
            "ip_address": ip_address,
            "user_agent": user_agent
        }
        
        # Store in Redis for real-time monitoring
        await self.redis.lpush("audit:events", json.dumps(event_data))
        await self.redis.ltrim("audit:events", 0, 9999)  # Keep last 10k events
        
        # Store in database for long-term retention (would need audit_events table)
        # For now, just log to application logs
        logger.info(f"AUDIT: {event_type.value} - User: {user_id} - Resource: {resource_type}:{resource_id}")
        
        # Check for security violations
        await self._check_security_patterns(event_data)
    
    async def _check_security_patterns(self, event_data: Dict[str, Any]):
        """Check for suspicious patterns in audit events"""
        
        user_id = event_data.get("user_id")
        event_type = event_data.get("event_type")
        
        if not user_id:
            return
        
        # Check for rapid login attempts
        if event_type == AuditEventType.USER_LOGIN.value:
            await self._check_rapid_login_attempts(user_id, event_data.get("ip_address"))
        
        # Check for bulk operations by single user
        if event_type == AuditEventType.BULK_OPERATION.value:
            await self._check_bulk_operation_patterns(user_id)
        
        # Check for permission violations
        if event_type == AuditEventType.PERMISSION_DENIED.value:
            await self._check_permission_violations(user_id)
    
    async def _check_rapid_login_attempts(self, user_id: str, ip_address: str):
        """Check for rapid login attempts (potential brute force)"""
        
        # Get recent login events for this user/IP
        recent_events = await self.redis.lrange("audit:events", 0, 100)
        login_attempts = []
        
        for event_json in recent_events:
            try:
                event = json.loads(event_json)
                if (event.get("event_type") == AuditEventType.USER_LOGIN.value and
                    event.get("user_id") == user_id and
                    event.get("ip_address") == ip_address):
                    
                    event_time = datetime.fromisoformat(event["timestamp"])
                    if datetime.now() - event_time < timedelta(minutes=5):
                        login_attempts.append(event)
            except (json.JSONDecodeError, ValueError):
                continue
        
        # Alert if more than 5 attempts in 5 minutes
        if len(login_attempts) > 5:
            await self.log_event(
                AuditEventType.SECURITY_VIOLATION,
                user_id=user_id,
                details={
                    "violation_type": "rapid_login_attempts",
                    "attempt_count": len(login_attempts),
                    "ip_address": ip_address,
                    "time_window_minutes": 5
                },
                ip_address=ip_address
            )
    
    async def _check_bulk_operation_patterns(self, user_id: str):
        """Check for unusual bulk operation patterns"""
        
        # Get recent bulk operations for this user
        recent_events = await self.redis.lrange("audit:events", 0, 500)
        bulk_ops = []
        
        for event_json in recent_events:
            try:
                event = json.loads(event_json)
                if (event.get("event_type") == AuditEventType.BULK_OPERATION.value and
                    event.get("user_id") == user_id):
                    
                    event_time = datetime.fromisoformat(event["timestamp"])
                    if datetime.now() - event_time < timedelta(hours=1):
                        bulk_ops.append(event)
            except (json.JSONDecodeError, ValueError):
                continue
        
        # Alert if more than 10 bulk operations in 1 hour
        if len(bulk_ops) > 10:
            await self.log_event(
                AuditEventType.SECURITY_VIOLATION,
                user_id=user_id,
                details={
                    "violation_type": "excessive_bulk_operations",
                    "operation_count": len(bulk_ops),
                    "time_window_hours": 1
                }
            )
    
    async def _check_permission_violations(self, user_id: str):
        """Check for repeated permission violations"""
        
        # Get recent permission denied events for this user
        recent_events = await self.redis.lrange("audit:events", 0, 200)
        violations = []
        
        for event_json in recent_events:
            try:
                event = json.loads(event_json)
                if (event.get("event_type") == AuditEventType.PERMISSION_DENIED.value and
                    event.get("user_id") == user_id):
                    
                    event_time = datetime.fromisoformat(event["timestamp"])
                    if datetime.now() - event_time < timedelta(minutes=30):
                        violations.append(event)
            except (json.JSONDecodeError, ValueError):
                continue
        
        # Alert if more than 5 violations in 30 minutes
        if len(violations) > 5:
            await self.log_event(
                AuditEventType.SECURITY_VIOLATION,
                user_id=user_id,
                details={
                    "violation_type": "repeated_permission_violations",
                    "violation_count": len(violations),
                    "time_window_minutes": 30
                }
            )
    
    async def get_audit_events(
        self,
        limit: int = 100,
        event_type: Optional[AuditEventType] = None,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """Get audit events with filtering"""
        
        # Get events from Redis (recent events)
        events_data = await self.redis.lrange("audit:events", 0, limit * 2)  # Get more to filter
        events = []
        
        for event_json in events_data:
            try:
                event = json.loads(event_json)
                
                # Apply filters
                if event_type and event.get("event_type") != event_type.value:
                    continue
                if user_id and event.get("user_id") != user_id:
                    continue
                if resource_type and event.get("resource_type") != resource_type:
                    continue
                
                # Time filters
                event_time = datetime.fromisoformat(event["timestamp"])
                if start_time and event_time < start_time:
                    continue
                if end_time and event_time > end_time:
                    continue
                
                events.append(event)
                
                if len(events) >= limit:
                    break
                    
            except (json.JSONDecodeError, ValueError):
                continue
        
        return events
    
    async def get_security_summary(self, days: int = 7) -> Dict[str, Any]:
        """Get security summary for the specified period"""
        
        start_time = datetime.now() - timedelta(days=days)
        
        # Get all events in the time period
        all_events = await self.get_audit_events(
            limit=10000,
            start_time=start_time
        )
        
        # Count events by type
        event_counts = {}
        security_violations = []
        failed_logins = 0
        
        for event in all_events:
            event_type = event.get("event_type")
            event_counts[event_type] = event_counts.get(event_type, 0) + 1
            
            if event_type == AuditEventType.SECURITY_VIOLATION.value:
                security_violations.append(event)
            elif event_type == AuditEventType.USER_LOGIN.value:
                if event.get("details", {}).get("success") is False:
                    failed_logins += 1
        
        # Get unique users and IPs
        unique_users = set()
        unique_ips = set()
        
        for event in all_events:
            if event.get("user_id"):
                unique_users.add(event["user_id"])
            if event.get("ip_address"):
                unique_ips.add(event["ip_address"])
        
        return {
            "period_days": days,
            "total_events": len(all_events),
            "event_counts": event_counts,
            "security_violations": len(security_violations),
            "failed_logins": failed_logins,
            "unique_users": len(unique_users),
            "unique_ip_addresses": len(unique_ips),
            "recent_violations": security_violations[-10:] if security_violations else []
        }
    
    async def export_audit_log(
        self,
        user_id: str,
        start_time: datetime,
        end_time: datetime,
        format: str = "json"
    ) -> Dict[str, Any]:
        """Export audit log for compliance"""
        
        # Log the export request
        await self.log_event(
            AuditEventType.DATA_EXPORT,
            user_id=user_id,
            details={
                "export_type": "audit_log",
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "format": format
            }
        )
        
        # Get events in the specified time range
        events = await self.get_audit_events(
            limit=50000,  # Large limit for export
            start_time=start_time,
            end_time=end_time
        )
        
        export_data = {
            "export_metadata": {
                "generated_at": datetime.now().isoformat(),
                "generated_by": user_id,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "total_events": len(events),
                "format": format
            },
            "events": events
        }
        
        return export_data
