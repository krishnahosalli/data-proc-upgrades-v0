"""SCM-related Pydantic schemas"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime

class PRCreateRequest(BaseModel):
    """Request to create a pull request"""
    run_id: str = Field(..., description="Upgrade run ID")
    repository: str = Field(..., description="Repository name (owner/repo)")
    base_branch: str = Field(default="main", description="Base branch for PR")
    auto_merge: bool = Field(default=False, description="Auto-merge if validation passes")

class PRResponse(BaseModel):
    """Pull request response"""
    id: str
    run_id: str
    repository: str
    branch: str
    pr_number: Optional[int]
    pr_url: Optional[str]
    status: str
    title: Optional[str]
    description: Optional[str]
    diff_summary: Optional[str]
    rationale: Optional[str]
    created_at: datetime
    updated_at: datetime

class PRUpdateRequest(BaseModel):
    """Request to update a pull request"""
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None

class RepositoryInfo(BaseModel):
    """Repository information"""
    name: str
    full_name: str
    description: Optional[str]
    private: bool
    default_branch: str
    branches: List[str]
    has_access: bool

class PRValidationUpdate(BaseModel):
    """Update PR with validation results"""
    validation_results: Dict[str, Any]

class PRCloseRequest(BaseModel):
    """Request to close a pull request"""
    reason: Optional[str] = None
