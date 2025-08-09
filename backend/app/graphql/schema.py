"""GraphQL schema definition"""

import strawberry
from typing import List, Optional
from datetime import datetime

from app.graphql.types import UserType
from app.graphql.resolvers import UserResolver, JobResolver
from app.graphql.job_types import JobType, JobsResponse, JobStatisticsType, JobFilterInput, JobCreateInput, JobUpdateInput

@strawberry.type
class Query:
    """GraphQL Query root"""
    
    # User queries
    users: List[UserType] = strawberry.field(resolver=UserResolver.get_users)
    user: Optional[UserType] = strawberry.field(resolver=UserResolver.get_user)
    me: Optional[UserType] = strawberry.field(resolver=UserResolver.get_current_user)
    
    # Job queries
    jobs: JobsResponse = strawberry.field(resolver=JobResolver.get_jobs)
    job: Optional[JobType] = strawberry.field(resolver=JobResolver.get_job)
    job_statistics: JobStatisticsType = strawberry.field(resolver=JobResolver.get_job_statistics)

@strawberry.type
class Mutation:
    """GraphQL Mutation root"""
    
    # User mutations
    create_user: UserType = strawberry.field(resolver=UserResolver.create_user)
    update_user: Optional[UserType] = strawberry.field(resolver=UserResolver.update_user)
    
    # Job mutations
    create_job: JobType = strawberry.field(resolver=JobResolver.create_job)
    update_job: Optional[JobType] = strawberry.field(resolver=JobResolver.update_job)

@strawberry.type
class Subscription:
    """GraphQL Subscription root (for future real-time features)"""
    
    @strawberry.subscription
    async def job_status_updates(self) -> str:
        """Subscribe to job status updates"""
        # Placeholder for Phase 4
        yield "Job status update placeholder"

# Create schema
schema = strawberry.Schema(
    query=Query,
    mutation=Mutation,
    subscription=Subscription
)
