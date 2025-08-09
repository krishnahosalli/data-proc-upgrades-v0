"""Audit API routes"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from pydantic import BaseModel

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.services.audit_service import AuditService, AuditEventType

audit_router = APIRouter()

class AuditExportRequest(BaseModel):
    start_time: datetime
    end_time: datetime
    format: str = "json"

@audit_router.get("/events")
async def get_audit_events(
    limit: int = Query(100, ge=1, le=1000),
    event_type: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    resource_type: Optional[str] = Query(None),
    start_time: Optional[datetime] = Query(None),
    end_time: Optional[datetime] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["audit:read"]))
):
    """Get audit events with filtering"""
    audit_service = AuditService(db)
    
    # Convert string to enum if provided
    event_type_enum = None
    if event_type:
        try:
            event_type_enum = AuditEventType(event_type)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid event type: {event_type}"
            )
    
    events = await audit_service.get_audit_events(
        limit=limit,
        event_type=event_type_enum,
        user_id=user_id,
        resource_type=resource_type,
        start_time=start_time,
        end_time=end_time
    )
    
    return {"events": events, "total": len(events)}

@audit_router.get("/security-summary")
async def get_security_summary(
    days: int = Query(7, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["audit:read"]))
):
    """Get security summary for the specified period"""
    audit_service = AuditService(db)
    summary = await audit_service.get_security_summary(days)
    return summary

@audit_router.post("/export")
async def export_audit_log(
    request: AuditExportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["audit:export"]))
):
    """Export audit log for compliance"""
    audit_service = AuditService(db)
    
    # Validate time range
    if request.end_time <= request.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="End time must be after start time"
        )
    
    # Limit export range to 1 year
    max_days = 365
    if (request.end_time - request.start_time).days > max_days:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Export range cannot exceed {max_days} days"
        )
    
    export_data = await audit_service.export_audit_log(
        user_id=str(current_user.id),
        start_time=request.start_time,
        end_time=request.end_time,
        format=request.format
    )
    
    return export_data

@audit_router.get("/event-types")
async def get_audit_event_types(
    current_user: User = Depends(require_permissions(["audit:read"]))
):
    """Get available audit event types"""
    return {
        "event_types": [event_type.value for event_type in AuditEventType]
    }
