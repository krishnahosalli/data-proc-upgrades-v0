"""Bulk operations service for managing multiple jobs at once"""

from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_, or_
from sqlalchemy.orm import selectinload
import asyncio
import uuid
from datetime import datetime
import logging

from app.models.job import Job, UpgradeRun
from app.models.user import User
from app.services.execution_service import ExecutionService
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

class BulkOperationsService:
    """Service for bulk operations on jobs"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.execution_service = ExecutionService(db)
        self.notification_service = NotificationService()
    
    async def bulk_upgrade_jobs(
        self,
        job_ids: List[str],
        target_version: str,
        user_id: str,
        options: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Start bulk upgrade for multiple jobs"""
        
        options = options or {}
        batch_id = str(uuid.uuid4())
        
        # Validate jobs
        jobs_query = select(Job).where(Job.id.in_(job_ids))
        jobs_result = await self.db.execute(jobs_query)
        jobs = list(jobs_result.scalars().all())
        
        if len(jobs) != len(job_ids):
            found_ids = [job.id for job in jobs]
            missing_ids = [jid for jid in job_ids if jid not in found_ids]
            return {
                "success": False,
                "error": f"Jobs not found: {missing_ids}",
                "batch_id": batch_id
            }
        
        # Check if jobs can be upgraded
        invalid_jobs = []
        for job in jobs:
            if job.status not in ["DISCOVERED", "READY_FOR_UPGRADE"]:
                invalid_jobs.append({"id": job.id, "name": job.name, "status": job.status})
        
        if invalid_jobs:
            return {
                "success": False,
                "error": "Some jobs cannot be upgraded",
                "invalid_jobs": invalid_jobs,
                "batch_id": batch_id
            }
        
        # Start upgrades
        upgrade_runs = []
        failed_starts = []
        
        for job in jobs:
            try:
                upgrade_run = await self.execution_service.start_upgrade(
                    job_id=job.id,
                    target_version=target_version,
                    user_id=user_id,
                    options={**options, "batch_id": batch_id}
                )
                upgrade_runs.append(upgrade_run)
                
                # Add small delay to prevent overwhelming the system
                if options.get("stagger_starts", True):
                    await asyncio.sleep(0.5)
                    
            except Exception as e:
                logger.error(f"Failed to start upgrade for job {job.id}: {str(e)}")
                failed_starts.append({"job_id": job.id, "job_name": job.name, "error": str(e)})
        
        # Send notification
        await self.notification_service.send_bulk_operation_notification(
            operation="bulk_upgrade",
            batch_id=batch_id,
            total_jobs=len(job_ids),
            successful_starts=len(upgrade_runs),
            failed_starts=len(failed_starts),
            user_id=user_id
        )
        
        return {
            "success": True,
            "batch_id": batch_id,
            "total_jobs": len(job_ids),
            "started_upgrades": len(upgrade_runs),
            "failed_starts": failed_starts,
            "upgrade_run_ids": [run.id for run in upgrade_runs]
        }
    
    async def bulk_update_jobs(
        self,
        job_ids: List[str],
        updates: Dict[str, Any],
        user_id: str
    ) -> Dict[str, Any]:
        """Bulk update job properties"""
        
        batch_id = str(uuid.uuid4())
        
        # Validate updates
        allowed_fields = ["team", "project", "target_version", "description"]
        invalid_fields = [field for field in updates.keys() if field not in allowed_fields]
        
        if invalid_fields:
            return {
                "success": False,
                "error": f"Invalid fields for bulk update: {invalid_fields}",
                "batch_id": batch_id
            }
        
        # Perform bulk update
        try:
            update_query = (
                update(Job)
                .where(Job.id.in_(job_ids))
                .values(**updates, updated_at=datetime.now())
            )
            
            result = await self.db.execute(update_query)
            await self.db.commit()
            
            updated_count = result.rowcount
            
            # Send notification
            await self.notification_service.send_bulk_operation_notification(
                operation="bulk_update",
                batch_id=batch_id,
                total_jobs=len(job_ids),
                successful_updates=updated_count,
                user_id=user_id
            )
            
            return {
                "success": True,
                "batch_id": batch_id,
                "total_jobs": len(job_ids),
                "updated_jobs": updated_count,
                "updates_applied": updates
            }
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Bulk update failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "batch_id": batch_id
            }
    
    async def bulk_delete_jobs(
        self,
        job_ids: List[str],
        user_id: str,
        force: bool = False
    ) -> Dict[str, Any]:
        """Bulk delete jobs"""
        
        batch_id = str(uuid.uuid4())
        
        # Get jobs with their upgrade runs
        jobs_query = (
            select(Job)
            .options(selectinload(Job.upgrade_runs))
            .where(Job.id.in_(job_ids))
        )
        jobs_result = await self.db.execute(jobs_query)
        jobs = list(jobs_result.scalars().all())
        
        if len(jobs) != len(job_ids):
            found_ids = [job.id for job in jobs]
            missing_ids = [jid for jid in job_ids if jid not in found_ids]
            return {
                "success": False,
                "error": f"Jobs not found: {missing_ids}",
                "batch_id": batch_id
            }
        
        # Check for active upgrade runs
        jobs_with_active_runs = []
        for job in jobs:
            active_runs = [run for run in job.upgrade_runs if run.status in ["PENDING", "RUNNING"]]
            if active_runs and not force:
                jobs_with_active_runs.append({
                    "id": job.id,
                    "name": job.name,
                    "active_runs": len(active_runs)
                })
        
        if jobs_with_active_runs:
            return {
                "success": False,
                "error": "Some jobs have active upgrade runs",
                "jobs_with_active_runs": jobs_with_active_runs,
                "batch_id": batch_id,
                "suggestion": "Use force=true to delete anyway or wait for runs to complete"
            }
        
        # Perform deletion
        try:
            deleted_count = 0
            for job in jobs:
                await self.db.delete(job)
                deleted_count += 1
            
            await self.db.commit()
            
            # Send notification
            await self.notification_service.send_bulk_operation_notification(
                operation="bulk_delete",
                batch_id=batch_id,
                total_jobs=len(job_ids),
                deleted_jobs=deleted_count,
                user_id=user_id
            )
            
            return {
                "success": True,
                "batch_id": batch_id,
                "total_jobs": len(job_ids),
                "deleted_jobs": deleted_count
            }
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Bulk delete failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "batch_id": batch_id
            }
    
    async def get_batch_status(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a bulk operation batch"""
        
        # Get upgrade runs for this batch
        runs_query = (
            select(UpgradeRun)
            .options(selectinload(UpgradeRun.job))
            .where(UpgradeRun.execution_logs.op('->>')('batch_id') == batch_id)
        )
        runs_result = await self.db.execute(runs_query)
        runs = list(runs_result.scalars().all())
        
        if not runs:
            return None
        
        # Calculate status summary
        status_counts = {}
        for run in runs:
            status = run.status
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Calculate progress
        completed_statuses = ["SUCCESS", "FAILED", "CANCELLED"]
        completed_count = sum(status_counts.get(status, 0) for status in completed_statuses)
        total_count = len(runs)
        progress_percentage = (completed_count / total_count * 100) if total_count > 0 else 0
        
        return {
            "batch_id": batch_id,
            "total_jobs": total_count,
            "status_counts": status_counts,
            "progress_percentage": round(progress_percentage, 1),
            "is_complete": completed_count == total_count,
            "runs": [
                {
                    "id": run.id,
                    "job_id": run.job_id,
                    "job_name": run.job.name,
                    "status": run.status,
                    "stage": run.stage,
                    "created_at": run.created_at.isoformat(),
                    "updated_at": run.updated_at.isoformat()
                }
                for run in runs
            ]
        }
    
    async def cancel_batch_operations(self, batch_id: str, user_id: str) -> Dict[str, Any]:
        """Cancel all running operations in a batch"""
        
        # Get running upgrade runs for this batch
        runs_query = (
            select(UpgradeRun)
            .where(
                and_(
                    UpgradeRun.execution_logs.op('->>')('batch_id') == batch_id,
                    UpgradeRun.status.in_(["PENDING", "RUNNING"])
                )
            )
        )
        runs_result = await self.db.execute(runs_query)
        runs = list(runs_result.scalars().all())
        
        cancelled_count = 0
        for run in runs:
            success = await self.execution_service.cancel_upgrade_run(run.id, user_id)
            if success:
                cancelled_count += 1
        
        return {
            "success": True,
            "batch_id": batch_id,
            "total_running": len(runs),
            "cancelled_count": cancelled_count
        }
