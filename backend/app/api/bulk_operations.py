"""Bulk operations API routes"""

from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.services.bulk_operations_service import BulkOperationsService

bulk_router = APIRouter()

class BulkUpgradeRequest(BaseModel):
    job_ids: List[str]
    target_version: str
    validate_before_deploy: bool = True
    auto_deploy: bool = False
    stagger_starts: bool = True
    notification_settings: Dict[str, Any] = {}

class BulkUpdateRequest(BaseModel):
    job_ids: List[str]
    updates: Dict[str, Any]

class BulkDeleteRequest(BaseModel):
    job_ids: List[str]
    force: bool = False

@bulk_router.post("/upgrade")
async def bulk_upgrade_jobs(
    request: BulkUpgradeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:execute"]))
):
    """Start bulk upgrade for multiple jobs"""
    bulk_service = BulkOperationsService(db)
    
    options = {
        "validate_before_deploy": request.validate_before_deploy,
        "auto_deploy": request.auto_deploy,
        "stagger_starts": request.stagger_starts,
        "notification_settings": request.notification_settings
    }
    
    result = await bulk_service.bulk_upgrade_jobs(
        job_ids=request.job_ids,
        target_version=request.target_version,
        user_id=str(current_user.id),
        options=options
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return result

@bulk_router.post("/update")
async def bulk_update_jobs(
    request: BulkUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:update"]))
):
    """Bulk update job properties"""
    bulk_service = BulkOperationsService(db)
    
    result = await bulk_service.bulk_update_jobs(
        job_ids=request.job_ids,
        updates=request.updates,
        user_id=str(current_user.id)
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return result

@bulk_router.post("/delete")
async def bulk_delete_jobs(
    request: BulkDeleteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:delete"]))
):
    """Bulk delete jobs"""
    bulk_service = BulkOperationsService(db)
    
    result = await bulk_service.bulk_delete_jobs(
        job_ids=request.job_ids,
        user_id=str(current_user.id),
        force=request.force
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return result

@bulk_router.get("/batch/{batch_id}")
async def get_batch_status(
    batch_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get status of a bulk operation batch"""
    bulk_service = BulkOperationsService(db)
    
    status_info = await bulk_service.get_batch_status(batch_id)
    if not status_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Batch not found"
        )
    
    return status_info

@bulk_router.post("/batch/{batch_id}/cancel")
async def cancel_batch_operations(
    batch_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:execute"]))
):
    """Cancel all running operations in a batch"""
    bulk_service = BulkOperationsService(db)
    
    result = await bulk_service.cancel_batch_operations(batch_id, str(current_user.id))
    return result
