"""Enhanced job service with repository management"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload

from app.models.job import Job
from app.models.user import User
from app.schemas.job import JobCreate, JobUpdate, JobFilter, JobStatistics
from app.services.repository_service import RepositoryService
from app.core.redis import redis_service

logger = logging.getLogger(__name__)

class JobService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository_service = RepositoryService()

    async def create(self, job_data: JobCreate, owner_id: Optional[str] = None) -> Job:
        """Create a new job with automatic repository detection"""
        
        # Create job instance
        job_dict = job_data.dict(exclude_unset=True)
        if owner_id:
            job_dict['owner_id'] = owner_id
        
        job = Job(**job_dict)
        
        # 🤖 AUTO-DETECT REPOSITORY if enabled and no manual repository provided
        if (job_data.auto_detect_repository and 
            not job_data.repository_url and 
            job_data.repository_detection_method in ['auto', 'hybrid']):
            
            logger.info(f"🤖 Auto-detecting repository for job: {job.name}")
            
            # Use job metadata for detection
            job_metadata = job_dict.get('metadata', {})
            detection_result = await self.repository_service.auto_detect_repository(job_metadata)
            
            if detection_result['detected']:
                job.repository_url = detection_result['repository_url']
                job.file_path = detection_result['file_path']
                job.repository_branch = detection_result['branch']
                job.repository_type = detection_result['repository_type']
                job.repository_detection_method = 'auto'
                job.repository_detection_confidence = self._map_confidence_to_level(detection_result['confidence'])
                job.repository_metadata = detection_result.get('metadata', {})
                
                # Validate detected repository
                if detection_result.get('validation', {}).get('valid'):
                    job.repository_status = 'valid'
                    job.repository_last_checked = datetime.utcnow()
                else:
                    job.repository_status = 'invalid'
                
                logger.info(f"✅ Repository auto-detected: {job.repository_url}")
            else:
                logger.info(f"⚠️ No repository auto-detected for job: {job.name}")
                job.repository_detection_method = 'auto_failed'
        
        # 🔍 VALIDATE MANUAL REPOSITORY if provided
        elif job_data.repository_url:
            logger.info(f"🔍 Validating manual repository: {job_data.repository_url}")
            
            validation_result = await self.repository_service.validate_repository_connection(
                job_data.repository_url,
                job_data.file_path,
                job_data.repository_branch or 'main'
            )
            
            job.repository_status = 'valid' if validation_result['valid'] else 'invalid'
            job.repository_last_checked = datetime.utcnow()
            job.repository_detection_method = 'manual'
            job.repository_detection_confidence = 'high' if validation_result['valid'] else 'low'
            job.repository_metadata = validation_result.get('metadata', {})
            
            if validation_result['valid']:
                logger.info(f"✅ Manual repository validated: {job_data.repository_url}")
            else:
                logger.warning(f"⚠️ Manual repository validation failed: {validation_result.get('error_message')}")
        
        # Save to database
        self.db.add(job)
        await self.db.commit()
        await self.db.refresh(job)
        
        logger.info(f"✅ Job created: {job.name} (ID: {job.id})")
        return job

    async def update(self, job_id: str, job_update: JobUpdate) -> Optional[Job]:
        """Update job with repository validation"""
        
        # Get existing job
        result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )
        job = result.scalar_one_or_none()
        
        if not job:
            return None
        
        # Update fields
        update_data = job_update.dict(exclude_unset=True)
        
        # 🔍 HANDLE REPOSITORY UPDATES
        repository_changed = any(field in update_data for field in [
            'repository_url', 'file_path', 'repository_branch', 'repository_type'
        ])
        
        if repository_changed:
            logger.info(f"🔍 Repository information changed for job: {job.name}")
            
            # Update repository fields
            for field, value in update_data.items():
                if hasattr(job, field):
                    setattr(job, field, value)
            
            # Validate new repository information
            if job.repository_url:
                validation_result = await self.repository_service.validate_repository_connection(
                    job.repository_url,
                    job.file_path,
                    job.repository_branch or 'main'
                )
                
                job.repository_status = 'valid' if validation_result['valid'] else 'invalid'
                job.repository_last_checked = datetime.utcnow()
                job.repository_metadata = validation_result.get('metadata', {})
                
                if not validation_result['valid']:
                    logger.warning(f"⚠️ Repository validation failed: {validation_result.get('error_message')}")
        else:
            # Update non-repository fields
            for field, value in update_data.items():
                if hasattr(job, field):
                    setattr(job, field, value)
        
        job.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(job)
        
        logger.info(f"✅ Job updated: {job.name}")
        return job

    async def get_by_id(self, job_id: str) -> Optional[Job]:
        """Get job by ID with owner relationship"""
        result = await self.db.execute(
            select(Job)
            .options(selectinload(Job.owner))
            .where(Job.id == job_id)
        )
        return result.scalar_one_or_none()

    async def get_all(
        self, 
        filters: Optional[JobFilter] = None,
        limit: int = 100,
        offset: int = 0,
        owner_id: Optional[str] = None
    ) -> List[Job]:
        """Get all jobs with filtering and repository status"""
        
        query = select(Job).options(selectinload(Job.owner))
        
        # Apply owner filter
        if owner_id:
            query = query.where(Job.owner_id == owner_id)
        
        # Apply filters
        if filters:
            if filters.status:
                query = query.where(Job.status.in_(filters.status))
            
            if filters.current_version:
                query = query.where(Job.current_version.in_(filters.current_version))
            
            if filters.target_version:
                query = query.where(Job.target_version.in_(filters.target_version))
            
            if filters.team:
                query = query.where(Job.team.in_(filters.team))
            
            if filters.project:
                query = query.where(Job.project.in_(filters.project))
            
            if filters.search:
                search_term = f"%{filters.search}%"
                query = query.where(
                    or_(
                        Job.name.ilike(search_term),
                        Job.description.ilike(search_term),
                        Job.repository_url.ilike(search_term)
                    )
                )
        
        # Apply pagination
        query = query.offset(offset).limit(limit)
        query = query.order_by(Job.updated_at.desc())
        
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_statistics(self) -> JobStatistics:
        """Get job statistics including repository status"""
        
        # Basic counts
        total_result = await self.db.execute(select(func.count(Job.id)))
        total_jobs = total_result.scalar()
        
        # Status distribution
        status_result = await self.db.execute(
            select(Job.status, func.count(Job.id))
            .group_by(Job.status)
        )
        status_counts = dict(status_result.all())
        
        # Version distribution
        version_result = await self.db.execute(
            select(Job.current_version, func.count(Job.id))
            .where(Job.current_version.isnot(None))
            .group_by(Job.current_version)
        )
        version_distribution = dict(version_result.all())
        
        # Team distribution
        team_result = await self.db.execute(
            select(Job.team, func.count(Job.id))
            .where(Job.team.isnot(None))
            .group_by(Job.team)
        )
        team_distribution = dict(team_result.all())
        
        return JobStatistics(
            total_jobs=total_jobs,
            discovered_jobs=status_counts.get('DISCOVERED', 0),
            ready_for_upgrade=status_counts.get('READY_FOR_UPGRADE', 0),
            upgrading=status_counts.get('UPGRADING', 0),
            completed=status_counts.get('COMPLETED', 0),
            failed=status_counts.get('FAILED', 0),
            version_distribution=version_distribution,
            team_distribution=team_distribution
        )

    async def delete(self, job_id: str) -> bool:
        """Delete job"""
        result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )
        job = result.scalar_one_or_none()
        
        if not job:
            return False
        
        await self.db.delete(job)
        await self.db.commit()
        
        # Clean up repository cache
        await redis_service.delete(f"job_repo_link:{job_id}")
        
        logger.info(f"✅ Job deleted: {job.name}")
        return True

    async def bulk_update_repository_status(self) -> Dict[str, int]:
        """Bulk update repository status for all jobs"""
        
        logger.info("🔄 Starting bulk repository status update...")
        
        # Get all jobs with repositories
        result = await self.db.execute(
            select(Job).where(Job.repository_url.isnot(None))
        )
        jobs = result.scalars().all()
        
        stats = {
            'total_checked': 0,
            'valid': 0,
            'invalid': 0,
            'errors': 0
        }
        
        for job in jobs:
            try:
                validation_result = await self.repository_service.validate_repository_connection(
                    job.repository_url,
                    job.file_path,
                    job.repository_branch or 'main'
                )
                
                job.repository_status = 'valid' if validation_result['valid'] else 'invalid'
                job.repository_last_checked = datetime.utcnow()
                job.repository_metadata = validation_result.get('metadata', {})
                
                if validation_result['valid']:
                    stats['valid'] += 1
                else:
                    stats['invalid'] += 1
                
                stats['total_checked'] += 1
                
            except Exception as e:
                logger.error(f"❌ Error validating repository for job {job.name}: {str(e)}")
                job.repository_status = 'error'
                job.repository_last_checked = datetime.utcnow()
                stats['errors'] += 1
        
        await self.db.commit()
        
        logger.info(f"✅ Bulk repository status update complete: {stats}")
        return stats

    async def get_jobs_without_repositories(self, limit: int = 50) -> List[Job]:
        """Get jobs that don't have repository links"""
        
        result = await self.db.execute(
            select(Job)
            .where(
                or_(
                    Job.repository_url.is_(None),
                    Job.repository_url == ''
                )
            )
            .limit(limit)
            .order_by(Job.created_at.desc())
        )
        
        return result.scalars().all()

    async def auto_detect_missing_repositories(self) -> Dict[str, int]:
        """Auto-detect repositories for jobs that don't have them"""
        
        logger.info("🤖 Starting auto-detection for jobs without repositories...")
        
        jobs_without_repos = await self.get_jobs_without_repositories()
        
        stats = {
            'total_processed': 0,
            'detected': 0,
            'failed': 0
        }
        
        for job in jobs_without_repos:
            try:
                detection_result = await self.repository_service.auto_detect_repository(
                    job.metadata or {}
                )
                
                if detection_result['detected']:
                    job.repository_url = detection_result['repository_url']
                    job.file_path = detection_result['file_path']
                    job.repository_branch = detection_result['branch']
                    job.repository_type = detection_result['repository_type']
                    job.repository_detection_method = 'auto_batch'
                    job.repository_detection_confidence = self._map_confidence_to_level(detection_result['confidence'])
                    job.repository_metadata = detection_result.get('metadata', {})
                    
                    # Validate detected repository
                    if detection_result.get('validation', {}).get('valid'):
                        job.repository_status = 'valid'
                    else:
                        job.repository_status = 'invalid'
                    
                    job.repository_last_checked = datetime.utcnow()
                    stats['detected'] += 1
                    
                    logger.info(f"✅ Repository detected for job {job.name}: {job.repository_url}")
                else:
                    stats['failed'] += 1
                
                stats['total_processed'] += 1
                
            except Exception as e:
                logger.error(f"❌ Error auto-detecting repository for job {job.name}: {str(e)}")
                stats['failed'] += 1
        
        await self.db.commit()
        
        logger.info(f"✅ Auto-detection complete: {stats}")
        return stats

    def _map_confidence_to_level(self, confidence: float) -> str:
        """Map confidence score to level"""
        if confidence >= 0.8:
            return 'high'
        elif confidence >= 0.5:
            return 'medium'
        else:
            return 'low'

    async def close(self):
        """Close repository service"""
        await self.repository_service.close()
