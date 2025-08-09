"""Data validation API routes"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.models.job import Job, UpgradeRun
from app.services.data_validation_service import DataValidationService
from app.services.test_data_service import TestDataService
from app.services.staging_service import StagingService
from app.services.execution_service import ExecutionService

data_validation_router = APIRouter()

@data_validation_router.post("/jobs/{job_id}/runs/{run_id}/validate-data")
async def run_data_validation(
    job_id: str,
    run_id: str,
    validation_config: dict,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:validate"]))
):
    """Run comprehensive data validation for an upgrade run"""
    
    execution_service = ExecutionService(db)
    data_validation_service = DataValidationService(db)
    
    # Get upgrade run
    upgrade_run = await execution_service.get_upgrade_run(run_id)
    if not upgrade_run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upgrade run not found"
        )
    
    if upgrade_run.job.id != job_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job ID mismatch"
        )
    
    try:
        # Run comprehensive validation
        validation_results = await data_validation_service.run_comprehensive_validation(
            upgrade_run.job, upgrade_run, validation_config
        )
        
        return {
            "run_id": run_id,
            "validation_started": True,
            "validation_results": {
                name: {
                    "passed": result.passed,
                    "score": result.score,
                    "errors": result.errors,
                    "warnings": result.warnings,
                    "execution_time_seconds": result.execution_time_seconds
                }
                for name, result in validation_results.items()
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Data validation failed: {str(e)}"
        )

@data_validation_router.post("/jobs/{job_id}/test-datasets")
async def create_test_dataset(
    job_id: str,
    dataset_config: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:write"]))
):
    """Create a new test dataset for a job"""
    
    test_data_service = TestDataService(db)
    
    try:
        dataset = await test_data_service.create_test_dataset(job_id, dataset_config)
        return dataset
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create test dataset: {str(e)}"
        )

@data_validation_router.get("/jobs/{job_id}/test-datasets")
async def get_job_test_datasets(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all test datasets for a job"""
    
    test_data_service = TestDataService(db)
    
    try:
        datasets = await test_data_service.get_job_test_datasets(job_id)
        return {"job_id": job_id, "datasets": datasets}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get test datasets: {str(e)}"
        )

@data_validation_router.delete("/jobs/{job_id}/test-datasets/{dataset_id}")
async def delete_test_dataset(
    job_id: str,
    dataset_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:write"]))
):
    """Delete a test dataset"""
    
    test_data_service = TestDataService(db)
    
    try:
        success = await test_data_service.delete_test_dataset(dataset_id, job_id)
        if success:
            return {"message": "Test dataset deleted successfully"}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test dataset not found"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete test dataset: {str(e)}"
        )

@data_validation_router.post("/jobs/{job_id}/runs/{run_id}/deploy-staging")
async def deploy_to_staging(
    job_id: str,
    run_id: str,
    staging_config: dict,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:deploy"]))
):
    """Deploy upgrade run to staging environment"""
    
    execution_service = ExecutionService(db)
    staging_service = StagingService(db)
    
    # Get upgrade run
    upgrade_run = await execution_service.get_upgrade_run(run_id)
    if not upgrade_run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upgrade run not found"
        )
    
    try:
        deployment = await staging_service.deploy_to_staging(
            upgrade_run.job, upgrade_run, staging_config
        )
        
        return {
            "deployment_id": deployment["deployment_id"],
            "status": "deployed",
            "staging_environment": deployment["staging_environment"],
            "message": "Successfully deployed to staging environment"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to deploy to staging: {str(e)}"
        )

@data_validation_router.post("/staging/{deployment_id}/test")
async def run_staging_tests(
    deployment_id: str,
    test_config: dict,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:validate"]))
):
    """Run tests in staging environment"""
    
    staging_service = StagingService(db)
    
    try:
        test_results = await staging_service.run_staging_tests(deployment_id, test_config)
        
        return {
            "deployment_id": deployment_id,
            "test_results": test_results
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

@data_validation_router.get("/staging/{deployment_id}")
async def get_staging_deployment(
    deployment_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get staging deployment details"""
    
    staging_service = StagingService(db)
    
    deployment = await staging_service.get_staging_deployment(deployment_id)
    if not deployment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staging deployment not found"
        )
    
    return deployment

@data_validation_router.delete("/staging/{deployment_id}")
async def cleanup_staging_deployment(
    deployment_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:deploy"]))
):
    """Clean up staging deployment"""
    
    staging_service = StagingService(db)
    
    try:
        success = await staging_service.cleanup_staging_deployment(deployment_id)
        if success:
            return {"message": "Staging deployment cleaned up successfully"}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Staging deployment not found"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cleanup staging deployment: {str(e)}"
        )

@data_validation_router.get("/staging")
async def list_staging_deployments(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List all active staging deployments"""
    
    staging_service = StagingService(db)
    
    try:
        deployments = await staging_service.list_active_staging_deployments()
        return {"deployments": deployments}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list staging deployments: {str(e)}"
        )
