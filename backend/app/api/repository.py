"""Repository management API endpoints"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.schemas.job import RepositoryLinkRequest, RepositoryValidationResponse
from app.services.repository_service import RepositoryService
from app.services.job_service import JobService

repository_router = APIRouter()

@repository_router.post("/{job_id}/link", response_model=dict)
async def link_job_to_repository(
    job_id: str,
    link_request: RepositoryLinkRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:update"]))
):
    """🔗 Manually link a job to a Git repository"""
    
    # Verify job exists and user has permission
    job_service = JobService(db)
    job = await job_service.get_by_id(job_id)
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    if not current_user.is_superuser and job.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to modify this job"
        )
    
    # Link repository
    repo_service = RepositoryService()
    
    try:
        result = await repo_service.link_job_to_repository(
            job_id=job_id,
            repository_url=link_request.repository_url,
            file_path=link_request.file_path,
            branch=link_request.branch,
            validate=link_request.validate_connection
        )
        
        if result['success']:
            # Update job with repository information
            from app.schemas.job import JobUpdate
            job_update = JobUpdate(
                repository_url=link_request.repository_url,
                file_path=link_request.file_path,
                repository_branch=link_request.branch,
                repository_type=repo_service._detect_repository_type(link_request.repository_url)
            )
            
            await job_service.update(job_id, job_update)
            
            return {
                "message": "Repository linked successfully",
                "job_id": job_id,
                "repository_url": link_request.repository_url,
                "validation": result.get('validation', {})
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get('error_message', 'Failed to link repository')
            )
    
    finally:
        await repo_service.close()

@repository_router.post("/validate", response_model=RepositoryValidationResponse)
async def validate_repository(
    repository_url: str,
    file_path: Optional[str] = None,
    branch: str = "main",
    current_user: User = Depends(require_permissions(["jobs:read"]))
):
    """🔍 Validate repository connection and accessibility"""
    
    repo_service = RepositoryService()
    
    try:
        validation_result = await repo_service.validate_repository_connection(
            repository_url=repository_url,
            file_path=file_path,
            branch=branch
        )
        
        return RepositoryValidationResponse(**validation_result)
    
    finally:
        await repo_service.close()

@repository_router.post("/{job_id}/auto-detect", response_model=dict)
async def auto_detect_repository(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:update"]))
):
    """🤖 Auto-detect repository for a job"""
    
    # Verify job exists and user has permission
    job_service = JobService(db)
    job = await job_service.get_by_id(job_id)
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    if not current_user.is_superuser and job.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to modify this job"
        )
    
    # Auto-detect repository
    repo_service = RepositoryService()
    
    try:
        detection_result = await repo_service.auto_detect_repository(job.metadata)
        
        if detection_result['detected']:
            # Update job with detected repository information
            from app.schemas.job import JobUpdate
            job_update = JobUpdate(
                repository_url=detection_result['repository_url'],
                file_path=detection_result['file_path'],
                repository_branch=detection_result['branch'],
                repository_type=detection_result['repository_type']
            )
            
            await job_service.update(job_id, job_update)
            
            return {
                "message": "Repository auto-detected and linked",
                "job_id": job_id,
                "detection_result": detection_result
            }
        else:
            return {
                "message": "No repository could be auto-detected",
                "job_id": job_id,
                "detection_result": detection_result
            }
    
    finally:
        await repo_service.close()

@repository_router.get("/{job_id}/info", response_model=dict)
async def get_job_repository_info(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """📋 Get repository information for a job"""
    
    # Verify job exists and user has permission
    job_service = JobService(db)
    job = await job_service.get_by_id(job_id)
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    if not current_user.is_superuser and job.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this job"
        )
    
    # Get repository information
    repo_service = RepositoryService()
    
    try:
        repo_info = await repo_service.get_repository_info(job_id)
        
        return {
            "job_id": job_id,
            "repository_info": repo_info,
            "job_repository_url": job.repository_url,
            "job_file_path": job.file_path
        }
    
    finally:
        await repo_service.close()
