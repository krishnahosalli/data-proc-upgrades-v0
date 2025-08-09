"""Job-related Pydantic schemas with enhanced repository support"""

from pydantic import BaseModel, Field, HttpUrl, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

class JobBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    current_version: Optional[str] = Field(None, max_length=50)
    target_version: Optional[str] = Field(None, max_length=50)
    team: Optional[str] = Field(None, max_length=100)
    project: Optional[str] = Field(None, max_length=100)
    
    # 🔗 REPOSITORY LINKING FIELDS
    repository_url: Optional[str] = Field(None, max_length=500, description="Git repository URL")
    file_path: Optional[str] = Field(None, max_length=500, description="Path to main job file in repository")
    repository_branch: Optional[str] = Field(None, max_length=100, description="Git branch (default: main)")
    repository_type: Optional[str] = Field(None, max_length=50, description="Repository type (github, gitlab, bitbucket, gcs)")
    
    dependencies: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    
    @validator('repository_url')
    def validate_repository_url(cls, v):
        if v and not any(platform in v.lower() for platform in ['github.com', 'gitlab.com', 'bitbucket.org', 'gs://', 'source.developers.google.com']):
            raise ValueError('Repository URL must be from a supported platform (GitHub, GitLab, Bitbucket, GCS, or Google Source)')
        return v

class JobCreate(JobBase):
    status: Optional[str] = "DISCOVERED"
    
    # 🎯 REPOSITORY DETECTION PREFERENCES
    auto_detect_repository: Optional[bool] = Field(True, description="Automatically detect repository from job metadata")
    repository_detection_method: Optional[str] = Field("auto", description="Detection method: auto, manual, or hybrid")

class JobUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    current_version: Optional[str] = Field(None, max_length=50)
    target_version: Optional[str] = Field(None, max_length=50)
    status: Optional[str] = None
    team: Optional[str] = Field(None, max_length=100)
    project: Optional[str] = Field(None, max_length=100)
    
    # 🔗 REPOSITORY UPDATE FIELDS
    repository_url: Optional[str] = Field(None, max_length=500)
    file_path: Optional[str] = Field(None, max_length=500)
    repository_branch: Optional[str] = Field(None, max_length=100)
    repository_type: Optional[str] = Field(None, max_length=50)
    
    dependencies: Optional[List[Dict[str, Any]]] = None
    metadata: Optional[Dict[str, Any]] = None

class JobResponse(JobBase):
    id: uuid.UUID
    status: str
    owner_id: Optional[uuid.UUID]
    last_run_time: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    
    # 🔍 REPOSITORY STATUS FIELDS
    repository_status: Optional[str] = Field(None, description="Repository connection status")
    repository_last_checked: Optional[datetime] = Field(None, description="Last time repository was validated")
    repository_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional repository metadata")
    
    class Config:
        from_attributes = True

class JobFilter(BaseModel):
    status: Optional[List[str]] = None
    current_version: Optional[List[str]] = None
    target_version: Optional[List[str]] = None
    team: Optional[List[str]] = None
    project: Optional[List[str]] = None
    search: Optional[str] = None

class JobStatistics(BaseModel):
    total_jobs: int
    discovered_jobs: int
    ready_for_upgrade: int
    upgrading: int
    completed: int
    failed: int
    version_distribution: Dict[str, int]
    team_distribution: Dict[str, int]

class DependencyAnalysis(BaseModel):
    language: str
    dependencies: List[Dict[str, Any]]
    compatibility_issues: List[Dict[str, Any]]
    upgrade_recommendations: List[Dict[str, Any]]
    analysis_timestamp: datetime

class RepositoryLinkRequest(BaseModel):
    """Request model for manually linking a job to a repository"""
    repository_url: str = Field(..., description="Git repository URL")
    file_path: str = Field(..., description="Path to main job file")
    branch: Optional[str] = Field("main", description="Git branch")
    validate_connection: Optional[bool] = Field(True, description="Validate repository connection")
    
class RepositoryValidationResponse(BaseModel):
    """Response model for repository validation"""
    valid: bool
    repository_type: str
    accessible: bool
    file_exists: bool
    metadata: Dict[str, Any]
    error_message: Optional[str] = None
