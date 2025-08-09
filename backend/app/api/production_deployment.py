"""Production deployment API routes"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.services.production_deployment_service import ProductionDeploymentService

production_deployment_router = APIRouter()

@production_deployment_router.post("/runs/{run_id}/deploy")
async def start_production_deployment(
    run_id: str,
    deployment_config: dict,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["deployments:create"]))
):
    """Start production deployment with specified strategy"""
    
    deployment_service = ProductionDeploymentService(db)
    
    try:
        deployment = await deployment_service.start_production_deployment(
            run_id=run_id,
            deployment_config=deployment_config,
            user_id=str(current_user.id)
        )
        
        return {
            "deployment_id": deployment["deployment_id"],
            "strategy": deployment["strategy"],
            "phase": deployment["phase"],
            "status": deployment["status"],
            "started_at": deployment["started_at"]
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start production deployment: {str(e)}"
        )

@production_deployment_router.get("/deployments/{deployment_id}")
async def get_deployment_status(
    deployment_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get deployment status and current metrics"""
    
    deployment_service = ProductionDeploymentService(db)
    
    deployment = await deployment_service.get_deployment_status(deployment_id)
    if not deployment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deployment not found"
        )
    
    return deployment

@production_deployment_router.get("/deployments/{deployment_id}/metrics")
async def get_deployment_metrics(
    deployment_id: str,
    time_range_hours: int = Query(24, ge=1, le=168),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get detailed deployment metrics"""
    
    deployment_service = ProductionDeploymentService(db)
    
    try:
        metrics = await deployment_service.get_deployment_metrics(
            deployment_id, time_range_hours
        )
        return metrics
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get deployment metrics: {str(e)}"
        )

@production_deployment_router.post("/deployments/{deployment_id}/promote")
async def promote_deployment(
    deployment_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["deployments:promote"]))
):
    """Promote canary or blue-green deployment to full production"""
    
    deployment_service = ProductionDeploymentService(db)
    
    try:
        result = await deployment_service.promote_deployment(
            deployment_id, str(current_user.id)
        )
        return result
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to promote deployment: {str(e)}"
        )

@production_deployment_router.post("/deployments/{deployment_id}/rollback")
async def rollback_deployment(
    deployment_id: str,
    rollback_request: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["deployments:rollback"]))
):
    """Rollback production deployment to previous version"""
    
    deployment_service = ProductionDeploymentService(db)
    
    try:
        result = await deployment_service.rollback_deployment(
            deployment_id=deployment_id,
            user_id=str(current_user.id),
            reason=rollback_request.get("reason", "Manual rollback requested")
        )
        return result
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to rollback deployment: {str(e)}"
        )

@production_deployment_router.get("/deployments")
async def list_active_deployments(
    job_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List all active production deployments"""
    
    deployment_service = ProductionDeploymentService(db)
    
    try:
        deployments = await deployment_service.list_active_deployments(job_id)
        return {"deployments": deployments}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list deployments: {str(e)}"
        )
