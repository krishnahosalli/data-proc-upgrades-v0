"""GraphQL types for jobs"""

import strawberry
from typing import List, Optional
from datetime import datetime
import uuid

@strawberry.type
class JobType:
    id: uuid.UUID
    name: str
    description: Optional[str]
    current_version: Optional[str]
    target_version: Optional[str]
    status: str
    team: Optional[str]
    project: Optional[str]
    repository_url: Optional[str]
    file_path: Optional[str]
    dependencies: List[str]  # JSON serialized
    metadata: str  # JSON serialized
    last_run_time: Optional[datetime]
    created_at: datetime
    updated_at: datetime

@strawberry.type
class JobStatisticsType:
    total_jobs: int
    discovered_jobs: int
    ready_for_upgrade: int
    upgrading: int
    completed: int
    failed: int
    version_distribution: str  # JSON serialized
    team_distribution: str  # JSON serialized

@strawberry.type
class JobsResponse:
    jobs: List[JobType]
    total: int
    limit: int
    offset: int

@strawberry.input
class JobFilterInput:
    status: Optional[List[str]] = None
    current_version: Optional[List[str]] = None
    target_version: Optional[List[str]] = None
    team: Optional[List[str]] = None
    project: Optional[List[str]] = None
    search: Optional[str] = None

@strawberry.input
class JobCreateInput:
    name: str
    description: Optional[str] = None
    current_version: Optional[str] = None
    target_version: Optional[str] = None
    team: Optional[str] = None
    project: Optional[str] = None
    repository_url: Optional[str] = None
    file_path: Optional[str] = None
    status: Optional[str] = "DISCOVERED"

@strawberry.input
class JobUpdateInput:
    name: Optional[str] = None
    description: Optional[str] = None
    current_version: Optional[str] = None
    target_version: Optional[str] = None
    status: Optional[str] = None
    team: Optional[str] = None
    project: Optional[str] = None
    repository_url: Optional[str] = None
    file_path: Optional[str] = None
