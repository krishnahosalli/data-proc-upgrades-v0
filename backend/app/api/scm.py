"""SCM (Source Code Management) API endpoints"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.scm import (
    PRCreateRequest, PRResponse, PRUpdateRequest, RepositoryInfo,
    PRValidationUpdate, PRCloseRequest
)
from app.services.pr_service import PRService
from app.services.scm_service import SCMService

router = APIRouter()

@router.post("/pull-requests", response_model=PRResponse)
async def create_pull_request(
    request: PRCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a pull request for an upgrade run"""
    
    pr_service = PRService(db)
    
    pr_record = await pr_service.create_upgrade_pr(
        run_id=request.run_id,
        repository=request.repository,
        base_branch=request.base_branch,
        auto_merge=request.auto_merge
    )
    
    if not pr_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create pull request"
        )
    
    return PRResponse(
        id=str(pr_record.id),
        run_id=str(pr_record.run_id),
        repository=pr_record.repository,
        branch=pr_record.branch,
        pr_number=pr_record.pr_number,
        pr_url=pr_record.pr_url,
        status=pr_record.status,
        title=pr_record.title,
        description=pr_record.description,
        diff_summary=pr_record.diff_summary,
        rationale=pr_record.rationale,
        created_at=pr_record.created_at,
        updated_at=pr_record.updated_at
    )

@router.get("/pull-requests/{pr_id}", response_model=PRResponse)
async def get_pull_request(
    pr_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get pull request details"""
    
    pr_service = PRService(db)
    pr_record = await pr_service.get_pr_by_id(pr_id)
    
    if not pr_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pull request not found"
        )
    
    return PRResponse(
        id=str(pr_record.id),
        run_id=str(pr_record.run_id),
        repository=pr_record.repository,
        branch=pr_record.branch,
        pr_number=pr_record.pr_number,
        pr_url=pr_record.pr_url,
        status=pr_record.status,
        title=pr_record.title,
        description=pr_record.description,
        diff_summary=pr_record.diff_summary,
        rationale=pr_record.rationale,
        created_at=pr_record.created_at,
        updated_at=pr_record.updated_at
    )

@router.put("/pull-requests/{pr_id}", response_model=PRResponse)
async def update_pull_request(
    pr_id: str,
    request: PRUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update pull request"""
    
    pr_service = PRService(db)
    pr_record = await pr_service.get_pr_by_id(pr_id)
    
    if not pr_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pull request not found"
        )
    
    # Update fields
    if request.title:
        pr_record.title = request.title
    if request.description:
        pr_record.description = request.description
    if request.status:
        pr_record.status = request.status
    
    await db.commit()
    await db.refresh(pr_record)
    
    return PRResponse(
        id=str(pr_record.id),
        run_id=str(pr_record.run_id),
        repository=pr_record.repository,
        branch=pr_record.branch,
        pr_number=pr_record.pr_number,
        pr_url=pr_record.pr_url,
        status=pr_record.status,
        title=pr_record.title,
        description=pr_record.description,
        diff_summary=pr_record.diff_summary,
        rationale=pr_record.rationale,
        created_at=pr_record.created_at,
        updated_at=pr_record.updated_at
    )

@router.post("/pull-requests/{pr_id}/validation")
async def update_pr_validation(
    pr_id: str,
    request: PRValidationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update PR with validation results"""
    
    pr_service = PRService(db)
    success = await pr_service.update_pr_with_validation(
        pr_id=pr_id,
        validation_results=request.validation_results
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update PR with validation results"
        )
    
    return {"message": "PR updated with validation results"}

@router.post("/pull-requests/{pr_id}/close")
async def close_pull_request(
    pr_id: str,
    request: PRCloseRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Close a pull request"""
    
    pr_service = PRService(db)
    success = await pr_service.close_pr(pr_id, request.reason)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to close pull request"
        )
    
    return {"message": "Pull request closed"}

@router.post("/pull-requests/{pr_id}/sync")
async def sync_pull_request(
    pr_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Sync PR status with GitHub"""
    
    pr_service = PRService(db)
    success = await pr_service.sync_pr_status(pr_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to sync PR status"
        )
    
    return {"message": "PR status synced"}

@router.get("/runs/{run_id}/pull-requests", response_model=List[PRResponse])
async def get_run_pull_requests(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all pull requests for an upgrade run"""
    
    pr_service = PRService(db)
    pr_records = await pr_service.get_run_pull_requests(run_id)
    
    return [
        PRResponse(
            id=str(pr.id),
            run_id=str(pr.run_id),
            repository=pr.repository,
            branch=pr.branch,
            pr_number=pr.pr_number,
            pr_url=pr.pr_url,
            status=pr.status,
            title=pr.title,
            description=pr.description,
            diff_summary=pr.diff_summary,
            rationale=pr.rationale,
            created_at=pr.created_at,
            updated_at=pr.updated_at
        )
        for pr in pr_records
    ]

@router.get("/jobs/{job_id}/pull-requests", response_model=List[PRResponse])
async def get_job_pull_requests(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all pull requests for a job"""
    
    pr_service = PRService(db)
    pr_records = await pr_service.get_job_pull_requests(job_id)
    
    return [
        PRResponse(
            id=str(pr.id),
            run_id=str(pr.run_id),
            repository=pr.repository,
            branch=pr.branch,
            pr_number=pr.pr_number,
            pr_url=pr.pr_url,
            status=pr.status,
            title=pr.title,
            description=pr.description,
            diff_summary=pr.diff_summary,
            rationale=pr.rationale,
            created_at=pr.created_at,
            updated_at=pr.updated_at
        )
        for pr in pr_records
    ]

@router.get("/repositories/{repository}/info", response_model=RepositoryInfo)
async def get_repository_info(
    repository: str,
    current_user: User = Depends(get_current_user)
):
    """Get repository information"""
    
    scm_service = SCMService()
    
    # Get repository info
    repo_info = await scm_service.get_repository_info(repository)
    if not repo_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Repository not found or access denied"
        )
    
    # Get branches
    branches = await scm_service.list_repository_branches(repository)
    
    # Check access
    has_access = await scm_service.validate_repository_access(repository)
    
    return RepositoryInfo(
        name=repo_info["name"],
        full_name=repo_info["full_name"],
        description=repo_info.get("description"),
        private=repo_info["private"],
        default_branch=repo_info["default_branch"],
        branches=branches,
        has_access=has_access
    )
