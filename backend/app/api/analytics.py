"""Analytics API routes"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.services.analytics_service import AnalyticsService

analytics_router = APIRouter()

@analytics_router.get("/overview")
async def get_platform_overview(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["analytics:read"]))
):
    """Get platform overview metrics"""
    analytics_service = AnalyticsService(db)
    return await analytics_service.get_platform_overview()

@analytics_router.get("/trends")
async def get_usage_trends(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["analytics:read"]))
):
    """Get usage trends over time"""
    analytics_service = AnalyticsService(db)
    return await analytics_service.get_usage_trends(days)

@analytics_router.get("/jobs")
async def get_job_statistics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["analytics:read"]))
):
    """Get detailed job statistics"""
    analytics_service = AnalyticsService(db)
    return await analytics_service.get_job_statistics()

@analytics_router.get("/users")
async def get_user_activity(
    user_id: Optional[str] = Query(None),
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["analytics:read"]))
):
    """Get user activity metrics"""
    analytics_service = AnalyticsService(db)
    return await analytics_service.get_user_activity(user_id, days)

@analytics_router.get("/performance")
async def get_performance_metrics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["analytics:read"]))
):
    """Get system performance metrics"""
    analytics_service = AnalyticsService(db)
    return await analytics_service.get_performance_metrics()

@analytics_router.post("/track")
async def track_user_action(
    action: str,
    metadata: dict = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Track user action for analytics"""
    analytics_service = AnalyticsService(db)
    await analytics_service.track_user_action(
        user_id=str(current_user.id),
        action=action,
        metadata=metadata
    )
    return {"message": "Action tracked successfully"}

@analytics_router.get("/actions")
async def get_recent_actions(
    limit: int = Query(50, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["analytics:read"]))
):
    """Get recent user actions"""
    analytics_service = AnalyticsService(db)
    actions = await analytics_service.get_recent_actions(limit)
    return {"actions": actions}

@analytics_router.post("/reports/{report_type}")
async def generate_report(
    report_type: str,
    params: dict = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["analytics:read"]))
):
    """Generate comprehensive reports"""
    analytics_service = AnalyticsService(db)
    
    try:
        report = await analytics_service.generate_report(report_type, params or {})
        return report
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
