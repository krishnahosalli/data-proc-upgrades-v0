"""Enhanced job execution API with progress tracking"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.schemas.execution import (
    StartUpgradeRequest, UpgradeRunResponse, UpgradeRunFilter,
    ExecutionStatistics
)
from app.services.execution_service import ExecutionService

execution_router = APIRouter()

@execution_router.post("/{job_id}/start", response_model=UpgradeRunResponse)
async def start_upgrade(
    job_id: str,
    request: StartUpgradeRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:execute"]))
):
    """Start an upgrade for a job with enhanced options"""
    execution_service = ExecutionService(db)
    
    try:
        options = {
            "validate_before_deploy": request.validate_before_deploy,
            "auto_deploy": request.auto_deploy,
            "create_pull_request": request.create_pull_request,
            "job_criticality": request.job_criticality,
            "notification_settings": request.notification_settings or {}
        }
        
        upgrade_run = await execution_service.start_upgrade(
            job_id=job_id,
            target_version=request.target_version,
            user_id=str(current_user.id),
            options=options
        )
        
        return UpgradeRunResponse.model_validate(upgrade_run)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start upgrade: {str(e)}"
        )

@execution_router.get("/runs/{run_id}", response_model=UpgradeRunResponse)
async def get_upgrade_run(
    run_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get upgrade run details"""
    execution_service = ExecutionService(db)
    
    upgrade_run = await execution_service.get_upgrade_run(run_id)
    if not upgrade_run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upgrade run not found"
        )
    
    # Check permissions
    if not current_user.is_superuser and upgrade_run.initiated_by != current_user.id:
        # Also check if user owns the job
        if upgrade_run.job.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this upgrade run"
            )
    
    return UpgradeRunResponse.model_validate(upgrade_run)

@execution_router.get("/runs/{run_id}/progress")
async def get_upgrade_progress(
    run_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get real-time upgrade progress"""
    execution_service = ExecutionService(db)
    
    # Check permissions first
    upgrade_run = await execution_service.get_upgrade_run(run_id)
    if not upgrade_run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upgrade run not found"
        )
    
    if not current_user.is_superuser and upgrade_run.initiated_by != current_user.id:
        if upgrade_run.job.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this upgrade run"
            )
    
    # Get progress
    progress = await execution_service.get_upgrade_progress(run_id)
    return progress

@execution_router.get("/{job_id}/runs", response_model=List[UpgradeRunResponse])
async def get_job_upgrade_runs(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all upgrade runs for a job"""
    execution_service = ExecutionService(db)
    
    # TODO: Add permission check for job access
    
    upgrade_runs = await execution_service.get_job_upgrade_runs(job_id)
    return [UpgradeRunResponse.model_validate(run) for run in upgrade_runs]

@execution_router.post("/runs/{run_id}/cancel")
async def cancel_upgrade_run(
    run_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:execute"]))
):
    """Cancel a running upgrade"""
    execution_service = ExecutionService(db)
    
    success = await execution_service.cancel_upgrade_run(run_id, str(current_user.id))
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel upgrade run (not found or not cancellable)"
        )
    
    return {"message": "Upgrade run cancelled successfully"}

@execution_router.get("/statistics", response_model=ExecutionStatistics)
async def get_execution_statistics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:read"]))
):
    """Get execution statistics"""
    # TODO: Implement statistics calculation
    return ExecutionStatistics(
        total_runs=0,
        pending_runs=0,
        running_runs=0,
        completed_runs=0,
        failed_runs=0,
        cancelled_runs=0,
        success_rate=0.0,
        average_duration_minutes=None
    )
