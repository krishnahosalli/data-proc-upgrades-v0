"""Pipeline management API endpoints"""

from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from datetime import datetime
import uuid

# Database and authentication imports
from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User

# Service imports
from app.services.pipeline_orchestrator import PipelineOrchestrator

router = APIRouter()

# Request/Response models
class PipelineStartRequest(BaseModel):
    cluster_id: str
    upgrade_type: str
    config: Optional[Dict[str, Any]] = None

class PipelineStatusResponse(BaseModel):
    id: str
    status: str
    current_stage: str
    progress: float
    created_at: datetime
    updated_at: datetime
    metadata: Optional[Dict[str, Any]] = None

class PipelineListResponse(BaseModel):
    pipelines: List[PipelineStatusResponse]
    total: int
    page: int
    size: int

class PipelineLogsResponse(BaseModel):
    logs: List[Dict[str, Any]]
    total: int

class PipelineStatsResponse(BaseModel):
    total_pipelines: int
    running_pipelines: int
    completed_pipelines: int
    failed_pipelines: int
    average_duration: float

@router.post("/start", response_model=Dict[str, str])
async def start_pipeline(
    request: PipelineStartRequest,
    background_tasks: BackgroundTasks,
    db = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Start a new upgrade pipeline"""
    require_permissions(current_user, ["pipelines:create"])
    
    try:
        orchestrator = PipelineOrchestrator(db)
        pipeline_id = await orchestrator.start_pipeline(
            cluster_id=request.cluster_id,
            upgrade_type=request.upgrade_type,
            config=request.config
        )
        
        return {
            "pipeline_id": pipeline_id,
            "status": "started",
            "message": f"Pipeline {pipeline_id} started successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start pipeline: {str(e)}")

@router.get("/{pipeline_id}/status", response_model=PipelineStatusResponse)
async def get_pipeline_status(
    pipeline_id: str,
    db = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get the status of a specific pipeline"""
    require_permissions(current_user, ["pipelines:read"])
    
    try:
        orchestrator = PipelineOrchestrator(db)
        status = await orchestrator.get_pipeline_status(pipeline_id)
        
        if not status:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        
        return status
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get pipeline status: {str(e)}")

@router.get("/", response_model=PipelineListResponse)
async def list_pipelines(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    status: Optional[str] = Query(None),
    db = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List all pipelines with optional filtering"""
    require_permissions(current_user, ["pipelines:read"])
    
    try:
        orchestrator = PipelineOrchestrator(db)
        pipelines = await orchestrator.list_pipelines(
            skip=skip,
            limit=limit,
            status_filter=status
        )
        
        return pipelines
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list pipelines: {str(e)}")

@router.post("/{pipeline_id}/pause")
async def pause_pipeline(
    pipeline_id: str,
    db = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Pause a running pipeline"""
    require_permissions(current_user, ["pipelines:update"])
    
    try:
        orchestrator = PipelineOrchestrator(db)
        success = await orchestrator.pause_pipeline(pipeline_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Pipeline not found or cannot be paused")
        
        return {"status": "paused", "message": f"Pipeline {pipeline_id} paused successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to pause pipeline: {str(e)}")

@router.post("/{pipeline_id}/resume")
async def resume_pipeline(
    pipeline_id: str,
    db = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Resume a paused pipeline"""
    require_permissions(current_user, ["pipelines:update"])
    
    try:
        orchestrator = PipelineOrchestrator(db)
        success = await orchestrator.resume_pipeline(pipeline_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Pipeline not found or cannot be resumed")
        
        return {"status": "resumed", "message": f"Pipeline {pipeline_id} resumed successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to resume pipeline: {str(e)}")

@router.post("/{pipeline_id}/cancel")
async def cancel_pipeline(
    pipeline_id: str,
    reason: Optional[str] = Query(None),
    db = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Cancel a pipeline"""
    require_permissions(current_user, ["pipelines:delete"])
    
    try:
        orchestrator = PipelineOrchestrator(db)
        success = await orchestrator.cancel_pipeline(pipeline_id, reason)
        
        if not success:
            raise HTTPException(status_code=404, detail="Pipeline not found or cannot be cancelled")
        
        return {"status": "cancelled", "message": f"Pipeline {pipeline_id} cancelled successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to cancel pipeline: {str(e)}")

@router.get("/{pipeline_id}/logs", response_model=PipelineLogsResponse)
async def get_pipeline_logs(
    pipeline_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get logs for a specific pipeline"""
    require_permissions(current_user, ["pipelines:read"])
    
    try:
        orchestrator = PipelineOrchestrator(db)
        logs = await orchestrator.get_pipeline_logs(
            pipeline_id=pipeline_id,
            skip=skip,
            limit=limit
        )
        
        return logs
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get pipeline logs: {str(e)}")

@router.get("/stats", response_model=PipelineStatsResponse)
async def get_pipeline_stats(
    db = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get pipeline statistics"""
    require_permissions(current_user, ["pipelines:read"])
    
    try:
        orchestrator = PipelineOrchestrator(db)
        stats = await orchestrator.get_pipeline_stats()
        
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get pipeline stats: {str(e)}")
