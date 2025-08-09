"""Discovery API routes for Dataproc clusters and upgrade candidates"""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.services.dataproc_service import DataprocService

discovery_router = APIRouter()

@discovery_router.get("/clusters")
async def get_clusters(
    project_filter: Optional[List[str]] = Query(None),
    region_filter: Optional[List[str]] = Query(None),
    version_filter: Optional[List[str]] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["discovery:read"]))
):
    """Get paginated list of Dataproc clusters with filtering"""
    dataproc_service = DataprocService(db)
    return await dataproc_service.get_clusters_list(
        project_filter=project_filter,
        region_filter=region_filter,
        version_filter=version_filter,
        limit=limit,
        offset=offset
    )

@discovery_router.get("/clusters/{cluster_id}")
async def get_cluster_details(
    cluster_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["discovery:read"]))
):
    """Get detailed information about a specific cluster"""
    dataproc_service = DataprocService(db)
    cluster = await dataproc_service.get_cluster_details(cluster_id)
    
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    return cluster

@discovery_router.get("/upgrade-candidates")
async def discover_upgrade_candidates(
    force_refresh: bool = Query(False),
    max_candidates: int = Query(100, ge=1, le=1000),
    min_priority_score: int = Query(0, ge=0, le=100),
    project_filter: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["discovery:read"]))
):
    """Discover clusters that are candidates for upgrades"""
    dataproc_service = DataprocService(db)
    return await dataproc_service.discover_upgrade_candidates(
        force_refresh=force_refresh,
        max_candidates=max_candidates,
        min_priority_score=min_priority_score,
        project_filter=project_filter
    )

@discovery_router.get("/dashboard")
async def get_discovery_dashboard(
    force_refresh: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["discovery:read"]))
):
    """Get comprehensive dashboard data for discovery insights"""
    dataproc_service = DataprocService(db)
    return await dataproc_service.get_dashboard_summary(force_refresh=force_refresh)

@discovery_router.post("/refresh")
async def refresh_cluster_data(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["discovery:write"]))
):
    """Manually refresh cluster data from BigQuery"""
    dataproc_service = DataprocService(db)
    return await dataproc_service.refresh_cluster_data()

@discovery_router.post("/create-jobs")
async def create_jobs_from_clusters(
    cluster_ids: List[str],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:create"]))
):
    """Create upgrade jobs from selected clusters"""
    dataproc_service = DataprocService(db)
    return await dataproc_service.create_jobs_from_clusters(
        cluster_ids=cluster_ids,
        user_id=str(current_user.id)
    )

@discovery_router.get("/statistics")
async def get_discovery_statistics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["discovery:read"]))
):
    """Get discovery statistics for admin dashboard"""
    dataproc_service = DataprocService(db)
    
    # Get summary data
    summary = await dataproc_service.get_dashboard_summary()
    
    # Get upgrade candidates
    candidates = await dataproc_service.discover_upgrade_candidates(max_candidates=1000)
    
    return {
        "cluster_statistics": summary["cluster_overview"],
        "cost_analysis": summary["cost_analysis"],
        "efficiency_distribution": summary["efficiency_distribution"],
        "upgrade_candidates": {
            "total": candidates["summary"]["candidates_found"],
            "critical": candidates["summary"]["critical_upgrades"],
            "high_priority": candidates["summary"]["high_priority"],
            "medium_priority": candidates["summary"]["medium_priority"],
            "low_priority": candidates["summary"]["low_priority"]
        },
        "version_distribution": summary["version_distribution"],
        "potential_savings": candidates["summary"]["potential_savings"],
        "total_cost_impact": candidates["summary"]["total_cost_impact"]
    }
