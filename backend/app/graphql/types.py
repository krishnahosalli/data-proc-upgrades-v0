"""GraphQL types definition"""

import strawberry
from typing import List, Optional
from datetime import datetime
import uuid

@strawberry.type
class UserType:
    id: uuid.UUID
    email: str
    username: str
    first_name: Optional[str]
    last_name: Optional[str]
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: datetime
    full_name: str

@strawberry.type
class RoleType:
    id: uuid.UUID
    name: str
    description: Optional[str]
    permissions: List[str]
    created_at: datetime
    updated_at: datetime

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
    created_at: datetime
    updated_at: datetime

@strawberry.type
class UpgradeRunType:
    id: uuid.UUID
    target_version: str
    stage: str
    status: str
    llm_upgrade_summary: Optional[str]
    created_at: datetime
    updated_at: datetime

@strawberry.input
class UserCreateInput:
    email: str
    username: str
    password: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None

@strawberry.input
class UserUpdateInput:
    email: Optional[str] = None
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    is_active: Optional[bool] = None
