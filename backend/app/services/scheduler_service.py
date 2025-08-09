"""Scheduler service for managing background tasks and scheduled jobs"""

import logging
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime, timedelta
import asyncio
import uuid

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import settings
from app.services.notification_service import NotificationService
from app.services.dataproc_service import DataprocService

logger = logging.getLogger(__name__)

class SchedulerService:
    """Service for managing scheduled tasks and background jobs"""
    
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.notification_service = NotificationService()
        self.dataproc_service = None  # Initialize lazily when needed
        self._jobs = {}
        self._started = False

    async def start(self):
        """Start the scheduler"""
        if not self._started:
            self.scheduler.start()
            self._started = True
            logger.info("Scheduler service started")

    async def stop(self):
        """Stop the scheduler"""
        if self._started:
            self.scheduler.shutdown()
            self._started = False
            logger.info("Scheduler service stopped")

    def schedule_discovery_job(
        self,
        interval_hours: int = 6,
        name: str = "dataproc_discovery"
    ) -> str:
        """Schedule a recurring discovery job"""
        job_id = f"{name}_{uuid.uuid4().hex[:8]}"
        
        trigger = IntervalTrigger(hours=interval_hours)
        
        self.scheduler.add_job(
            func=self._run_discovery_job,
            trigger=trigger,
            id=job_id,
            name=f"Discovery Job - {name}",
            max_instances=1,
            replace_existing=True
        )
        
        self._jobs[job_id] = {
            "type": "discovery",
            "name": name,
            "interval_hours": interval_hours,
            "created_at": datetime.utcnow()
        }
        
        logger.info(f"Scheduled discovery job: {job_id} (every {interval_hours} hours)")
        return job_id

    async def _run_discovery_job(self):
        """Execute the discovery job"""
        try:
            logger.info("Starting scheduled discovery job")
            
            # Initialize dataproc service if needed
            if self.dataproc_service is None:
                from app.core.database import get_db
                db = next(get_db())
                self.dataproc_service = DataprocService(db)
            
            # Run discovery
            discovered_jobs = await self.dataproc_service.discover_upgrade_candidates()
            
            # Notify completion
            await self.notification_service.notify_discovery_completed(
                job_count=len(discovered_jobs),
                high_priority_count=len([j for j in discovered_jobs if j.get("priority") == "HIGH"]),
                critical_count=len([j for j in discovered_jobs if j.get("priority") == "CRITICAL"])
            )
            
            logger.info(f"Discovery completed: {len(discovered_jobs)} jobs discovered")
            
        except Exception as e:
            logger.error(f"Scheduled discovery failed: {str(e)}")
            
            # Notify failure
            await self.notification_service.notify_discovery_failed(
                error=str(e)
            )

    def schedule_maintenance_job(
        self,
        cron_expression: str = "0 2 * * 0",  # Weekly at 2 AM on Sunday
        name: str = "system_maintenance"
    ) -> str:
        """Schedule a maintenance job"""
        job_id = f"{name}_{uuid.uuid4().hex[:8]}"
        
        trigger = CronTrigger.from_crontab(cron_expression)
        
        self.scheduler.add_job(
            func=self._run_maintenance_job,
            trigger=trigger,
            id=job_id,
            name=f"Maintenance Job - {name}",
            max_instances=1,
            replace_existing=True
        )
        
        self._jobs[job_id] = {
            "type": "maintenance",
            "name": name,
            "cron_expression": cron_expression,
            "created_at": datetime.utcnow()
        }
        
        logger.info(f"Scheduled maintenance job: {job_id} ({cron_expression})")
        return job_id

    async def _run_maintenance_job(self):
        """Execute maintenance tasks"""
        try:
            logger.info("Starting scheduled maintenance job")
            
            # Clean up old records
            await self._cleanup_old_records()
            
            # Update cluster information
            await self._refresh_cluster_data()
            
            # Generate health reports
            await self._generate_health_reports()
            
            logger.info("Maintenance job completed successfully")
            
        except Exception as e:
            logger.error(f"Scheduled maintenance failed: {str(e)}")

    async def _cleanup_old_records(self):
        """Clean up old job records and logs"""
        # Implementation for cleanup
        pass

    async def _refresh_cluster_data(self):
        """Refresh cluster data from BigQuery"""
        try:
            # Initialize dataproc service if needed
            if self.dataproc_service is None:
                from app.core.database import get_db
                db = next(get_db())
                self.dataproc_service = DataprocService(db)
                
            await self.dataproc_service.refresh_cluster_data()
        except Exception as e:
            logger.error(f"Failed to refresh cluster data: {str(e)}")

    async def _generate_health_reports(self):
        """Generate system health reports"""
        # Implementation for health reports
        pass

    def get_scheduled_jobs(self) -> List[Dict[str, Any]]:
        """Get list of all scheduled jobs"""
        jobs = []
        for job in self.scheduler.get_jobs():
            job_info = self._jobs.get(job.id, {})
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": job.next_run_time,
                "trigger": str(job.trigger),
                "type": job_info.get("type", "unknown"),
                "created_at": job_info.get("created_at")
            })
        return jobs

    async def get_scheduler_status(self) -> Dict[str, Any]:
        """Get the current status of the scheduler"""
        return {
            "running": self._started,
            "job_count": len(self.scheduler.get_jobs()) if self._started else 0,
            "scheduled_jobs": self.get_scheduled_jobs() if self._started else []
        }

    def remove_job(self, job_id: str) -> bool:
        """Remove a scheduled job"""
        try:
            self.scheduler.remove_job(job_id)
            if job_id in self._jobs:
                del self._jobs[job_id]
            logger.info(f"Removed scheduled job: {job_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to remove job {job_id}: {str(e)}")
            return False

    def pause_job(self, job_id: str) -> bool:
        """Pause a scheduled job"""
        try:
            self.scheduler.pause_job(job_id)
            logger.info(f"Paused scheduled job: {job_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to pause job {job_id}: {str(e)}")
            return False

    def resume_job(self, job_id: str) -> bool:
        """Resume a paused job"""
        try:
            self.scheduler.resume_job(job_id)
            logger.info(f"Resumed scheduled job: {job_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to resume job {job_id}: {str(e)}")
            return False

# Global scheduler service instance
scheduler_service = SchedulerService()
