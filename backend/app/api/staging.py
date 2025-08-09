"""Staging environment API routes"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.models.job import Job, UpgradeRun
from app.services.staging_environment_service import StagingEnvironmentService
from app.services.execution_service import ExecutionService

staging_router = APIRouter()

@staging_router.post("/jobs/{job_id}/runs/{run_id}/staging/create")
async def create_staging_environment(
    job_id: str,
    run_id: str,
    staging_config: dict,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:deploy"]))
):
    """Create a new staging environment for testing"""
    
    execution_service = ExecutionService(db)
    staging_service = StagingEnvironmentService(db)
    
    # Get upgrade run
    upgrade_run = await execution_service.get_upgrade_run(run_id)
    if not upgrade_run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upgrade run not found"
        )
    
    if str(upgrade_run.job.id) != job_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job ID mismatch"
        )
    
    try:
        environment = await staging_service.create_staging_environment(
            upgrade_run.job, upgrade_run, staging_config
        )
        
        return {
            "environment_id": environment["environment_id"],
            "status": environment["status"],
            "config": environment["config"],
            "infrastructure": environment["infrastructure"],
            "expires_at": environment["expires_at"]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create staging environment: {str(e)}"
        )

@staging_router.post("/staging/{environment_id}/deploy")
async def deploy_to_staging(
    environment_id: str,
    deployment_config: dict,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:deploy"]))
):
    """Deploy both original and upgraded versions to staging"""
    
    staging_service = StagingEnvironmentService(db)
    
    try:
        deployment = await staging_service.deploy_to_staging(environment_id, deployment_config)
        
        return {
            "deployment_id": deployment["deployment_id"],
            "environment_id": environment_id,
            "status": deployment["status"],
            "original_deployment": deployment["original_deployment"],
            "upgraded_deployment": deployment["upgraded_deployment"],
            "deployed_at": deployment["deployed_at"]
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to deploy to staging: {str(e)}"
        )

@staging_router.post("/staging/{environment_id}/test")
async def run_staging_tests(
    environment_id: str,
    test_config: dict,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:validate"]))
):
    """Run comprehensive tests in staging environment"""
    
    staging_service = StagingEnvironmentService(db)
    
    try:
        test_results = await staging_service.run_staging_tests(environment_id, test_config)
        
        return {
            "test_run_id": test_results["test_run_id"],
            "environment_id": environment_id,
            "status": test_results["status"],
            "overall_passed": test_results.get("overall_passed"),
            "overall_score": test_results.get("overall_score"),
            "tests": test_results["tests"]
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Staging tests failed: {str(e)}"
        )

@staging_router.get("/staging/{environment_id}")
async def get_staging_environment(
    environment_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get staging environment details"""
    
    staging_service = StagingEnvironmentService(db)
    
    environment = await staging_service.get_staging_environment(environment_id)
    if not environment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staging environment not found"
        )
    
    return environment

@staging_router.get("/staging/{environment_id}/health")
async def get_staging_environment_health(
    environment_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get staging environment health status"""
    
    staging_service = StagingEnvironmentService(db)
    
    try:
        health = await staging_service.get_staging_environment_health(environment_id)
        return health
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get health status: {str(e)}"
        )

@staging_router.get("/staging")
async def list_staging_environments(
    job_id: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List staging environments with optional filters"""
    
    staging_service = StagingEnvironmentService(db)
    
    try:
        environments = await staging_service.list_staging_environments(job_id, status)
        return {"environments": environments}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list staging environments: {str(e)}"
        )

@staging_router.delete("/staging/{environment_id}")
async def cleanup_staging_environment(
    environment_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:deploy"]))
):
    """Clean up staging environment and all resources"""
    
    staging_service = StagingEnvironmentService(db)
    
    try:
        success = await staging_service.cleanup_staging_environment(environment_id)
        if success:
            return {"message": "Staging environment cleaned up successfully"}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Staging environment not found"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cleanup staging environment: {str(e)}"
        )
