"""Admin API routes for platform configuration and management"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.services.dataproc_service import DataprocService
from app.services.job_service import JobService
from app.services.analytics_service import AnalyticsService

admin_router = APIRouter()

class JobPriorityConfig(BaseModel):
    version_priority_weights: Dict[str, int]  # e.g., {"CRITICAL": 50, "HIGH": 35, "MEDIUM": 20, "LOW": 10}
    efficiency_weights: Dict[str, int]  # e.g., {"VERY-POOR": 20, "POOR": 15, "INEFFICIENT": 10}
    cost_thresholds: Dict[str, int]  # e.g., {"high": 100, "medium": 50, "low": 10}
    cluster_type_weights: Dict[str, int]  # e.g., {"CRITICAL-JOB": 15, "RECURRING-JOB": 10}
    auto_create_threshold: int  # Minimum priority score for auto job creation
    
class SystemConfiguration(BaseModel):
    discovery_schedule: str  # Cron expression
    max_concurrent_jobs: int
    default_job_timeout: int  # Minutes
    enable_auto_pr_creation: bool
    enable_scheduled_discovery: bool
    bigquery_sync_interval: int  # Hours

@admin_router.get("/dashboard")
async def get_admin_dashboard(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:read"]))
):
    """Get comprehensive admin dashboard data"""
    dataproc_service = DataprocService(db)
    job_service = JobService(db)
    analytics_service = AnalyticsService(db)
    
    # Get discovery statistics
    discovery_stats = await dataproc_service.get_dashboard_summary()
    
    # Get job statistics
    job_stats = await job_service.get_statistics()
    
    # Get platform analytics
    platform_overview = await analytics_service.get_platform_overview()
    
    # Get recent activities
    recent_actions = await analytics_service.get_recent_actions(limit=20)
    
    return {
        "discovery": {
            "cluster_overview": discovery_stats["cluster_overview"],
            "efficiency_distribution": discovery_stats["efficiency_distribution"],
            "upgrade_candidates": discovery_stats["upgrade_candidates"],
            "version_distribution": discovery_stats["version_distribution"]
        },
        "jobs": {
            "total_jobs": job_stats.get("total_jobs", 0),
            "active_jobs": job_stats.get("active_jobs", 0),
            "completed_jobs": job_stats.get("completed_jobs", 0),
            "failed_jobs": job_stats.get("failed_jobs", 0),
            "success_rate": job_stats.get("success_rate", 0)
        },
        "platform": platform_overview,
        "recent_activities": recent_actions,
        "system_health": {
            "last_discovery_run": discovery_stats.get("summary_timestamp"),
            "clusters_synced": discovery_stats["cluster_overview"]["total_clusters"],
            "data_freshness": "Recent"  # Could be calculated based on last_refreshed_at
        }
    }

@admin_router.get("/job-priority-config")
async def get_job_priority_config(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:read"]))
):
    """Get current job priority configuration"""
    # In a real implementation, this would be stored in a configuration table
    # For now, returning the current algorithm's weights
    return JobPriorityConfig(
        version_priority_weights={
            "CRITICAL": 50,
            "HIGH": 35,
            "MEDIUM": 20,
            "LOW": 10
        },
        efficiency_weights={
            "VERY-POOR": 20,
            "POOR": 15,
            "INEFFICIENT": 10,
            "OPTIMAL": 5,
            "EFFICIENT": 0
        },
        cost_thresholds={
            "high": 100,
            "medium": 50,
            "low": 10
        },
        cluster_type_weights={
            "CRITICAL-JOB": 15,
            "RECURRING-JOB": 10,
            "SCHEDULED-JOB": 8,
            "SINGLE-JOB": 5
        },
        auto_create_threshold=70
    )

@admin_router.put("/job-priority-config")
async def update_job_priority_config(
    config: JobPriorityConfig,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:write"]))
):
    """Update job priority configuration"""
    # In a real implementation, this would update the configuration in the database
    # and potentially restart the discovery service with new weights
    
    # Log the configuration change
    await db.execute(
        "INSERT INTO admin_actions (user_id, action, details, timestamp) VALUES (:user_id, :action, :details, :timestamp)",
        {
            "user_id": str(current_user.id),
            "action": "UPDATE_PRIORITY_CONFIG",
            "details": config.dict(),
            "timestamp": datetime.utcnow()
        }
    )
    
    return {
        "message": "Job priority configuration updated successfully",
        "config": config,
        "updated_by": current_user.username,
        "updated_at": datetime.utcnow().isoformat()
    }

@admin_router.get("/clusters/management")
async def get_cluster_management_view(
    show_only_upgrade_candidates: bool = Query(False),
    priority_filter: Optional[str] = Query(None),
    efficiency_filter: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:read"]))
):
    """Get cluster management view with administrative controls"""
    dataproc_service = DataprocService(db)
    
    if show_only_upgrade_candidates:
        # Get upgrade candidates
        candidates_data = await dataproc_service.discover_upgrade_candidates(max_candidates=500)
        clusters = candidates_data["candidates"]
        
        # Apply additional filters
        if priority_filter:
            clusters = [c for c in clusters if c["upgrade_priority"] == priority_filter]
        if efficiency_filter:
            clusters = [c for c in clusters if c["efficiency_opinion"] == efficiency_filter]
            
        return {
            "clusters": clusters,
            "summary": candidates_data["summary"],
            "filters_applied": {
                "upgrade_candidates_only": True,
                "priority_filter": priority_filter,
                "efficiency_filter": efficiency_filter
            }
        }
    else:
        # Get all clusters with pagination
        return await dataproc_service.get_clusters_list(limit=500)

@admin_router.post("/clusters/{cluster_id}/override-priority")
async def override_cluster_priority(
    cluster_id: str,
    new_priority: str,
    reason: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:write"]))
):
    """Override the priority of a specific cluster for job creation"""
    # In a real implementation, this would create an override record
    # that the discovery service would respect
    
    override_data = {
        "cluster_id": cluster_id,
        "original_priority": "AUTO_CALCULATED",
        "override_priority": new_priority,
        "reason": reason,
        "created_by": str(current_user.id),
        "created_at": datetime.utcnow()
    }
    
    return {
        "message": f"Priority override applied to cluster {cluster_id}",
        "override": override_data
    }

@admin_router.get("/system-config")
async def get_system_configuration(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:read"]))
):
    """Get current system configuration"""
    return SystemConfiguration(
        discovery_schedule="0 */6 * * *",  # Every 6 hours
        max_concurrent_jobs=10,
        default_job_timeout=120,  # 2 hours
        enable_auto_pr_creation=False,
        enable_scheduled_discovery=True,
        bigquery_sync_interval=6
    )

@admin_router.put("/system-config")
async def update_system_configuration(
    config: SystemConfiguration,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:write"]))
):
    """Update system configuration"""
    # Log the configuration change
    await db.execute(
        "INSERT INTO admin_actions (user_id, action, details, timestamp) VALUES (:user_id, :action, :details, :timestamp)",
        {
            "user_id": str(current_user.id),
            "action": "UPDATE_SYSTEM_CONFIG",
            "details": config.dict(),
            "timestamp": datetime.utcnow()
        }
    )
    
    return {
        "message": "System configuration updated successfully",
        "config": config,
        "updated_by": current_user.username,
        "updated_at": datetime.utcnow().isoformat()
    }

@admin_router.post("/schedule-discovery")
async def schedule_discovery(
    interval_hours: int = Query(6, ge=1, le=24),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:write"]))
):
    """Schedule periodic discovery and BigQuery sync"""
    dataproc_service = DataprocService(db)
    return await dataproc_service.schedule_discovery(interval_hours=interval_hours)

@admin_router.get("/sync-status")
async def get_sync_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:read"]))
):
    """Get BigQuery sync and discovery status"""
    dataproc_service = DataprocService(db)
    return await dataproc_service.get_sync_status()

@admin_router.post("/trigger-discovery")
async def trigger_manual_discovery(
    force_refresh: bool = Query(True),
    max_candidates: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:write"]))
):
    """Manually trigger discovery and BigQuery refresh"""
    dataproc_service = DataprocService(db)
    
    # First refresh from BigQuery
    refresh_result = await dataproc_service.refresh_cluster_data()
    
    # Then run discovery
    discovery_result = await dataproc_service.discover_upgrade_candidates(
        force_refresh=force_refresh,
        max_candidates=max_candidates
    )
    
    return {
        "message": "Manual discovery completed",
        "bigquery_refresh": refresh_result,
        "discovery_results": discovery_result,
        "timestamp": datetime.utcnow().isoformat()
    }

@admin_router.get("/bigquery-status")
async def get_bigquery_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:read"]))
):
    """Get BigQuery connection and configuration status"""
    dataproc_service = DataprocService(db)
    return await dataproc_service.bigquery_service.get_sync_status()

@admin_router.post("/validate-bigquery")
async def validate_bigquery_connection(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:write"]))
):
    """Validate BigQuery connection and permissions"""
    dataproc_service = DataprocService(db)
    return await dataproc_service.bigquery_service.validate_bigquery_connection()

@admin_router.get("/users/activity")
async def get_user_activity_summary(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:read"]))
):
    """Get user activity summary for admin monitoring"""
    analytics_service = AnalyticsService(db)
    
    # Get user activity metrics
    user_activity = await analytics_service.get_user_activity(days=days)
    
    return {
        "period_days": days,
        "activity_summary": user_activity,
        "generated_at": datetime.utcnow().isoformat()
    }
