"""Enhanced execution-related Pydantic schemas"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

class UpgradeRunBase(BaseModel):
    target_version: str = Field(..., min_length=1, max_length=50)
    stage: str = "INITIATED"
    status: str = "PENDING"

class UpgradeRunCreate(UpgradeRunBase):
    job_id: uuid.UUID
    options: Optional[Dict[str, Any]] = Field(default_factory=dict)

class UpgradeRunResponse(UpgradeRunBase):
    id: uuid.UUID
    job_id: uuid.UUID
    initiated_by: uuid.UUID
    llm_upgrade_summary: Optional[str]
    original_code: Optional[str]
    upgraded_code: Optional[str]
    code_diff: Optional[str]
    rationale: Optional[str]
    execution_logs: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class StartUpgradeRequest(BaseModel):
    target_version: str = Field(..., min_length=1, max_length=50)
    validate_before_deploy: bool = True
    auto_deploy: bool = False
    create_pull_request: bool = True
    job_criticality: Optional[str] = Field("medium", description="Job criticality level: low, medium, high, critical")
    notification_settings: Optional[Dict[str, Any]] = None

class UpgradeRunFilter(BaseModel):
    status: Optional[List[str]] = None
    stage: Optional[List[str]] = None
    job_id: Optional[uuid.UUID] = None
    initiated_by: Optional[uuid.UUID] = None

class ExecutionStatistics(BaseModel):
    total_runs: int
    pending_runs: int
    running_runs: int
    completed_runs: int
    failed_runs: int
    cancelled_runs: int
    success_rate: float
    average_duration_minutes: Optional[float]

class UpgradeProgressResponse(BaseModel):
    """Real-time upgrade progress response"""
    run_id: str
    status: str
    stage: str
    overall_progress: int = Field(..., ge=0, le=100)
    current_stage: str
    current_message: str
    stages: Dict[str, Any]
    started_at: Optional[str]
    estimated_completion: Optional[str]
    multi_model_used: bool = False
    
class StageProgress(BaseModel):
    """Individual stage progress"""
    status: str  # pending, running, completed, failed
    progress: int = Field(..., ge=0, le=100)
    message: str = ""
    updated_at: str
