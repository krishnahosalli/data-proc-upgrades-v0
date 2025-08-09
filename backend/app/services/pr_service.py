"""Pull Request management service"""

from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
import uuid
from datetime import datetime
import logging

from app.models.job import Job, UpgradeRun, PullRequest
from app.services.scm_service import SCMService
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

class PRService:
    """Service for managing pull requests"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.scm_service = SCMService()
        self.notification_service = NotificationService()
    
    async def create_upgrade_pr(
        self,
        run_id: str,
        repository: str,
        base_branch: str = "main",
        auto_merge: bool = False
    ) -> Optional[PullRequest]:
        """Create a pull request for an upgrade run"""
        
        # Get the upgrade run with job details
        result = await self.db.execute(
            select(UpgradeRun)
            .options(selectinload(UpgradeRun.job))
            .where(UpgradeRun.id == run_id)
        )
        upgrade_run = result.scalar_one_or_none()
        
        if not upgrade_run:
            logger.error(f"Upgrade run {run_id} not found")
            return None
        
        if not upgrade_run.upgraded_code:
            logger.error(f"No upgraded code available for run {run_id}")
            return None
        
        job = upgrade_run.job
        
        # Generate branch name
        branch_name = f"dataproc-upgrade-{job.name}-{upgrade_run.target_version}-{uuid.uuid4().hex[:8]}"
        
        # Prepare files to update
        files_to_update = {}
        if job.file_path:
            files_to_update[job.file_path] = upgrade_run.upgraded_code
        
        # Generate PR title and description
        pr_title = f"Upgrade {job.name} to {upgrade_run.target_version}"
        pr_description = self.scm_service.generate_pr_description(
            job_name=job.name,
            current_version=job.current_version or "unknown",
            target_version=upgrade_run.target_version,
            changes_summary=upgrade_run.llm_upgrade_summary or "Automated code transformation",
            validation_results=None  # Will be added later if validation exists
        )
        
        # Create the pull request
        pr_result = await self.scm_service.create_pull_request(
            repository=repository,
            title=pr_title,
            description=pr_description,
            head_branch=branch_name,
            base_branch=base_branch,
            files_to_update=files_to_update
        )
        
        if not pr_result.get("success"):
            logger.error(f"Failed to create PR: {pr_result.get('error')}")
            return None
        
        # Create PR record in database
        pr_record = PullRequest(
            run_id=upgrade_run.id,
            repository=repository,
            branch=branch_name,
            pr_number=pr_result["pr_number"],
            pr_url=pr_result["pr_url"],
            status="OPEN",
            title=pr_title,
            description=pr_description,
            diff_summary=upgrade_run.code_diff,
            rationale=upgrade_run.rationale
        )
        
        self.db.add(pr_record)
        await self.db.commit()
        await self.db.refresh(pr_record)
        
        # Send notification
        await self.notification_service.send_pr_created_notification(
            job_name=job.name,
            pr_url=pr_result["pr_url"],
            pr_number=pr_result["pr_number"]
        )
        
        logger.info(f"Created PR #{pr_result['pr_number']} for upgrade run {run_id}")
        return pr_record
    
    async def update_pr_with_validation(
        self,
        pr_id: str,
        validation_results: Dict[str, Any]
    ) -> bool:
        """Update PR with validation results"""
        
        pr_record = await self.get_pr_by_id(pr_id)
        if not pr_record:
            return False
        
        # Update PR description with validation results
        updated_description = self.scm_service.generate_pr_description(
            job_name=pr_record.run.job.name,
            current_version=pr_record.run.job.current_version or "unknown",
            target_version=pr_record.run.target_version,
            changes_summary=pr_record.run.llm_upgrade_summary or "Automated code transformation",
            validation_results=validation_results
        )
        
        # Update PR on GitHub
        success = await self.scm_service.update_pull_request(
            repository=pr_record.repository,
            pr_number=pr_record.pr_number,
            description=updated_description
        )
        
        if success:
            # Update local record
            pr_record.description = updated_description
            await self.db.commit()
            
            # Add validation comment
            validation_comment = self._generate_validation_comment(validation_results)
            await self.scm_service.add_pr_comment(
                repository=pr_record.repository,
                pr_number=pr_record.pr_number,
                comment=validation_comment
            )
        
        return success
    
    async def get_pr_by_id(self, pr_id: str) -> Optional[PullRequest]:
        """Get pull request by ID"""
        
        result = await self.db.execute(
            select(PullRequest)
            .options(
                selectinload(PullRequest.run).selectinload(UpgradeRun.job)
            )
            .where(PullRequest.id == pr_id)
        )
        return result.scalar_one_or_none()
    
    async def get_run_pull_requests(self, run_id: str) -> List[PullRequest]:
        """Get all pull requests for an upgrade run"""
        
        result = await self.db.execute(
            select(PullRequest)
            .where(PullRequest.run_id == run_id)
            .order_by(PullRequest.created_at.desc())
        )
        return list(result.scalars().all())
    
    async def sync_pr_status(self, pr_id: str) -> bool:
        """Sync PR status with GitHub"""
        
        pr_record = await self.get_pr_by_id(pr_id)
        if not pr_record:
            return False
        
        # Get current PR status from GitHub
        github_pr = await self.scm_service.get_pull_request(
            repository=pr_record.repository,
            pr_number=pr_record.pr_number
        )
        
        if not github_pr:
            return False
        
        # Update status
        old_status = pr_record.status
        new_status = github_pr["state"].upper()
        
        if old_status != new_status:
            pr_record.status = new_status
            await self.db.commit()
            
            # Send notification if merged
            if new_status == "MERGED":
                await self.notification_service.send_pr_merged_notification(
                    job_name=pr_record.run.job.name,
                    pr_url=pr_record.pr_url,
                    pr_number=pr_record.pr_number
                )
        
        return True
    
    async def close_pr(self, pr_id: str, reason: str = None) -> bool:
        """Close a pull request"""
        
        pr_record = await self.get_pr_by_id(pr_id)
        if not pr_record:
            return False
        
        # Close PR on GitHub
        success = await self.scm_service.update_pull_request(
            repository=pr_record.repository,
            pr_number=pr_record.pr_number,
            state="closed"
        )
        
        if success:
            pr_record.status = "CLOSED"
            await self.db.commit()
            
            # Add closing comment if reason provided
            if reason:
                await self.scm_service.add_pr_comment(
                    repository=pr_record.repository,
                    pr_number=pr_record.pr_number,
                    comment=f"🤖 **Closed by Dataproc Upgrade Platform**\n\nReason: {reason}"
                )
        
        return success
    
    async def get_job_pull_requests(self, job_id: str) -> List[PullRequest]:
        """Get all pull requests for a job"""
        
        result = await self.db.execute(
            select(PullRequest)
            .join(UpgradeRun)
            .where(UpgradeRun.job_id == job_id)
            .order_by(PullRequest.created_at.desc())
        )
        return list(result.scalars().all())
    
    def _generate_validation_comment(self, validation_results: Dict[str, Any]) -> str:
        """Generate validation results comment"""
        
        overall_score = validation_results.get("overall_score", 0)
        
        comment = f"""🤖 **Automated Validation Results**

**Overall Score:** {overall_score:.1%}

"""
        
        # Data validation
        data_val = validation_results.get("data_validation", {})
        if data_val:
            status = "✅ Passed" if data_val.get("passed") else "❌ Failed"
            comment += f"**Data Validation:** {status}\n"
            if data_val.get("score"):
                comment += f"- Score: {data_val['score']:.1%}\n"
        
        # Performance validation
        perf_val = validation_results.get("performance_validation", {})
        if perf_val:
            status = "✅ Passed" if perf_val.get("passed") else "❌ Failed"
            comment += f"**Performance Validation:** {status}\n"
            if perf_val.get("score"):
                comment += f"- Score: {perf_val['score']:.1%}\n"
        
        # Schema validation
        schema_val = validation_results.get("schema_validation", {})
        if schema_val:
            status = "✅ Passed" if schema_val.get("passed") else "❌ Failed"
            comment += f"**Schema Validation:** {status}\n"
            if schema_val.get("score"):
                comment += f"- Score: {schema_val['score']:.1%}\n"
        
        # Recommendations
        recommendations = validation_results.get("recommendations", [])
        if recommendations:
            comment += "\n**Recommendations:**\n"
            for rec in recommendations[:3]:  # Limit to top 3
                comment += f"- {rec}\n"
        
        comment += f"\n*Generated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*"
        
        return comment
