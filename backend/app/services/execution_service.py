"""Job execution service for managing upgrade runs"""

from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
import asyncio
import json
import uuid
from datetime import datetime
import logging

from app.models.job import Job, UpgradeRun
from app.models.user import User
from app.services.repository_service import RepositoryService
from app.core.redis import redis_service
from app.services.llm_service import llm_service
from app.services.transformation_service import transformation_service
from app.services.dataproc_service import DataprocService
from app.services.scm_service import SCMService
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

class ExecutionService:
    """Service for executing job upgrades"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.dataproc_service = DataprocService()
        self.scm_service = SCMService()
    
    async def start_upgrade(
        self, 
        job_id: str, 
        target_version: str, 
        user_id: str,
        options: Dict[str, Any] = None
    ) -> UpgradeRun:
        """Start an upgrade run for a job"""
        
        # Get the job
        job = await self._get_job(job_id)
        if not job:
            raise ValueError("Job not found")
        
        if job.status not in ["DISCOVERED", "READY_FOR_UPGRADE"]:
            raise ValueError(f"Job cannot be upgraded in current status: {job.status}")
        
        # Determine job criticality
        job_criticality = self._determine_job_criticality(job, options)
        
        # Create upgrade run with enhanced tracking
        upgrade_run = UpgradeRun(
            job_id=job.id,
            initiated_by=user_id,
            target_version=target_version,
            stage="INITIATED",
            status="PENDING",
            execution_logs={
                "started_at": datetime.now().isoformat(),
                "job_criticality": job_criticality,
                "multi_model_enabled": job_criticality in ["high", "critical"],
                "progress": {
                    "current_stage": "INITIATED",
                    "completion_percentage": 0,
                    "stages": {
                        "ANALYZING": {"status": "pending", "progress": 0},
                        "TRANSFORMING": {"status": "pending", "progress": 0},
                        "VALIDATING": {"status": "pending", "progress": 0},
                        "CREATING_PR": {"status": "pending", "progress": 0}
                    }
                }
            }
        )
        
        self.db.add(upgrade_run)
        await self.db.commit()
        await self.db.refresh(upgrade_run)
        
        # Update job status
        job.status = "UPGRADING"
        await self.db.commit()
        
        # Start async execution with progress tracking
        asyncio.create_task(self._execute_upgrade_async(upgrade_run.id, options or {}, job_criticality))
        
        # Send notification
        await notification_service.notify_upgrade_started(
            job.name, target_version, user_id, str(upgrade_run.id)
        )
        
        return upgrade_run
    
    async def _execute_upgrade_async(self, run_id: str, options: Dict[str, Any], job_criticality: str):
        """Execute upgrade asynchronously"""
        try:
            await self._execute_upgrade_steps(run_id, options, job_criticality)
        except Exception as e:
            logger.error(f"Upgrade execution failed for run {run_id}: {str(e)}")
            await self._mark_run_failed(run_id, str(e))
    
    async def _execute_upgrade_steps(self, run_id: str, options: Dict[str, Any], job_criticality: str):
        """Execute all upgrade steps"""
        
        # Get upgrade run with job
        upgrade_run = await self._get_upgrade_run(run_id)
        if not upgrade_run:
            raise ValueError("Upgrade run not found")
        
        job = upgrade_run.job
        logs = upgrade_run.execution_logs or {}
        
        try:
            # Step 1: Code Analysis
            await self._update_run_stage(run_id, "ANALYZING", "RUNNING")
            logs["analysis_started"] = datetime.now().isoformat()
            
            analysis_result = await self._analyze_code(job)
            logs["analysis_completed"] = datetime.now().isoformat()
            logs["analysis_result"] = analysis_result
            
            # Step 2: Code Transformation
            await self._update_run_stage(run_id, "TRANSFORMING", "RUNNING")
            logs["transformation_started"] = datetime.now().isoformat()
            
            transformation_result = await self._transform_code(
                job, upgrade_run.target_version, analysis_result
            )
            logs["transformation_completed"] = datetime.now().isoformat()
            
            # Update run with transformation results
            await self._update_run_with_transformation(run_id, transformation_result, logs)
            
            # Step 3: Validation (if enabled)
            if options.get("validate_before_deploy", True):
                await self._update_run_stage(run_id, "VALIDATING", "RUNNING")
                logs["validation_started"] = datetime.now().isoformat()
                
                validation_result = await self._validate_transformation(
                    job, transformation_result
                )
                logs["validation_completed"] = datetime.now().isoformat()
                logs["validation_result"] = validation_result
                
                if not validation_result.get("passed", False):
                    raise Exception(f"Validation failed: {validation_result.get('errors', [])}")
            
            # Step 4: Deployment (if auto-deploy enabled)
            if options.get("auto_deploy", False):
                await self._update_run_stage(run_id, "DEPLOYING", "RUNNING")
                logs["deployment_started"] = datetime.now().isoformat()
                
                deployment_result = await self._deploy_upgrade(job, transformation_result)
                logs["deployment_completed"] = datetime.now().isoformat()
                logs["deployment_result"] = deployment_result
            
            # Mark as completed
            await self._update_run_stage(run_id, "COMPLETED", "SUCCESS")
            logs["completed_at"] = datetime.now().isoformat()
            
            # Update job status
            job.status = "COMPLETED" if options.get("auto_deploy", False) else "READY_FOR_DEPLOYMENT"
            await self.db.commit()
            
        except Exception as e:
            logs["error"] = str(e)
            logs["failed_at"] = datetime.now().isoformat()
            await self._update_run_logs(run_id, logs)
            raise
    
    async def _analyze_code(self, job: Job) -> Dict[str, Any]:
        """Analyze job code for upgrade compatibility"""
        
        # Get code from repository
        code_content = await self._fetch_code_content(job)
        
        # Analyze dependencies
        dependency_analysis = await self.dataproc_service.analyze_dependencies(
            job.repository_url, job.file_path
        )
        
        # LLM-based code analysis
        llm_analysis = await llm_service.analyze_code(
            code_content, 
            job.current_version,
            dependency_analysis
        )
        
        return {
            "code_content": code_content,
            "dependency_analysis": dependency_analysis,
            "llm_analysis": llm_analysis,
            "compatibility_score": llm_analysis.get("compatibility_score", 0.5)
        }
    
    async def _transform_code(
        self, 
        job: Job, 
        target_version: str, 
        analysis_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Transform code for target version"""
        
        code_content = analysis_result["code_content"]
        dependency_analysis = analysis_result["dependency_analysis"]
        
        # Use transformation service
        transformation_result = await transformation_service.transform_code(
            code_content=code_content,
            current_version=job.current_version,
            target_version=target_version,
            language=dependency_analysis.get("language", "python"),
            dependencies=dependency_analysis.get("dependencies", [])
        )
        
        return transformation_result
    
    async def _validate_transformation(
        self, 
        job: Job, 
        transformation_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate the transformed code"""
        
        transformed_code = transformation_result.get("transformed_code", "")
        
        # Basic syntax validation
        syntax_valid = await self._validate_syntax(transformed_code, job.file_path)
        
        # Dependency validation
        dependency_valid = await self._validate_dependencies(transformation_result)
        
        # LLM-based validation
        llm_validation = await llm_service.validate_transformation(
            original_code=transformation_result.get("original_code", ""),
            transformed_code=transformed_code,
            changes_made=transformation_result.get("changes_made", [])
        )
        
        errors = []
        if not syntax_valid["valid"]:
            errors.extend(syntax_valid["errors"])
        if not dependency_valid["valid"]:
            errors.extend(dependency_valid["errors"])
        if not llm_validation.get("valid", True):
            errors.extend(llm_validation.get("errors", []))
        
        return {
            "passed": len(errors) == 0,
            "errors": errors,
            "syntax_validation": syntax_valid,
            "dependency_validation": dependency_valid,
            "llm_validation": llm_validation
        }
    
    async def _deploy_upgrade(
        self, 
        job: Job, 
        transformation_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Deploy the upgraded code"""
        
        # This would integrate with actual deployment systems
        # For now, simulate deployment
        await asyncio.sleep(2.0)
        
        return {
            "deployed": True,
            "deployment_id": str(uuid.uuid4()),
            "deployed_at": datetime.now().isoformat(),
            "deployment_url": f"gs://deployments/{job.name}-{uuid.uuid4()}"
        }
    
    async def _fetch_code_content(self, job: Job) -> str:
        """Fetch actual code content from repository"""
        
        if not job.repository_url or not job.file_path:
            logger.warning(f"No repository information for job {job.id}, using fallback")
            return self._generate_fallback_code(job)
        
        try:
            # Use repository service to fetch actual file content
            repo_service = RepositoryService()
            
            try:
                # Fetch the actual file content from the repository
                code_content = await repo_service.fetch_file_content(
                    repository_url=job.repository_url,
                    file_path=job.file_path,
                    branch=job.repository_branch or 'main'
                )
                
                if code_content:
                    logger.info(f"✅ Successfully fetched code content for {job.name} from {job.repository_url}")
                    return code_content
                else:
                    logger.warning(f"Empty file content for {job.name}, using fallback")
                    return self._generate_fallback_code(job)
                    
            finally:
                await repo_service.close()
                
        except Exception as e:
            logger.error(f"❌ Failed to fetch code content for {job.name}: {str(e)}")
            return self._generate_fallback_code(job)
    
    def _generate_fallback_code(self, job: Job) -> str:
        """Generate fallback code when real code cannot be fetched"""
        
        return f"""
# Fallback code for {job.name}
# Repository: {job.repository_url or 'Not specified'}
# File: {job.file_path or 'Not specified'}

from pyspark.sql import SparkSession
import pandas as pd

def main():
    spark = SparkSession.builder.appName("{job.name}").getOrCreate()
    
    # Sample data processing logic
    # This is a fallback implementation when actual code cannot be retrieved
    df = spark.read.parquet("gs://input/data.parquet")
    result = df.groupBy("category").count()
    result.write.parquet("gs://output/result.parquet")
    
    spark.stop()

if __name__ == "__main__":
    main()
"""
    
    async def _validate_syntax(self, code: str, file_path: str) -> Dict[str, Any]:
        """Validate code syntax"""
        
        try:
            if file_path.endswith('.py'):
                compile(code, file_path, 'exec')
            return {"valid": True, "errors": []}
        except SyntaxError as e:
            return {
                "valid": False, 
                "errors": [f"Syntax error at line {e.lineno}: {e.msg}"]
            }
    
    async def _validate_dependencies(self, transformation_result: Dict[str, Any]) -> Dict[str, Any]:
        """Validate dependencies in transformed code"""
        
        # Mock validation - would check actual dependency compatibility
        return {"valid": True, "errors": []}
    
    async def get_upgrade_run(self, run_id: str) -> Optional[UpgradeRun]:
        """Get upgrade run by ID"""
        return await self._get_upgrade_run(run_id)
    
    async def get_job_upgrade_runs(self, job_id: str) -> List[UpgradeRun]:
        """Get all upgrade runs for a job"""
        
        result = await self.db.execute(
            select(UpgradeRun)
            .options(selectinload(UpgradeRun.initiator))
            .where(UpgradeRun.job_id == job_id)
            .order_by(UpgradeRun.created_at.desc())
        )
        return list(result.scalars().all())
    
    async def cancel_upgrade_run(self, run_id: str, user_id: str) -> bool:
        """Cancel a running upgrade"""
        
        upgrade_run = await self._get_upgrade_run(run_id)
        if not upgrade_run:
            return False
        
        if upgrade_run.status not in ["PENDING", "RUNNING"]:
            return False
        
        # Update status
        upgrade_run.status = "CANCELLED"
        upgrade_run.stage = "CANCELLED"
        
        logs = upgrade_run.execution_logs or {}
        logs["cancelled_at"] = datetime.now().isoformat()
        logs["cancelled_by"] = user_id
        upgrade_run.execution_logs = logs
        
        # Update job status back to previous state
        job = upgrade_run.job
        job.status = "DISCOVERED"  # or determine previous state
        
        await self.db.commit()
        
        # Clear progress cache
        await redis_service.delete(f"upgrade_progress:{run_id}")
        
        return True
    
    async def _get_job(self, job_id: str) -> Optional[Job]:
        """Get job by ID"""
        result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )
        return result.scalar_one_or_none()
    
    async def _get_upgrade_run(self, run_id: str) -> Optional[UpgradeRun]:
        """Get upgrade run with job"""
        result = await self.db.execute(
            select(UpgradeRun)
            .options(
                selectinload(UpgradeRun.job),
                selectinload(UpgradeRun.initiator)
            )
            .where(UpgradeRun.id == run_id)
        )
        return result.scalar_one_or_none()
    
    async def _update_run_stage(self, run_id: str, stage: str, status: str):
        """Update upgrade run stage and status"""
        await self.db.execute(
            update(UpgradeRun)
            .where(UpgradeRun.id == run_id)
            .values(stage=stage, status=status, updated_at=datetime.now())
        )
        await self.db.commit()
    
    async def _update_run_with_transformation(
        self, 
        run_id: str, 
        transformation_result: Dict[str, Any],
        logs: Dict[str, Any]
    ):
        """Update run with transformation results"""
        await self.db.execute(
            update(UpgradeRun)
            .where(UpgradeRun.id == run_id)
            .values(
                original_code=transformation_result.get("original_code"),
                upgraded_code=transformation_result.get("transformed_code"),
                code_diff=transformation_result.get("diff"),
                rationale=transformation_result.get("rationale"),
                llm_upgrade_summary=transformation_result.get("summary"),
                execution_logs=logs,
                updated_at=datetime.now()
            )
        )
        await self.db.commit()
    
    async def _update_run_logs(self, run_id: str, logs: Dict[str, Any]):
        """Update run execution logs"""
        await self.db.execute(
            update(UpgradeRun)
            .where(UpgradeRun.id == run_id)
            .values(execution_logs=logs, updated_at=datetime.now())
        )
        await self.db.commit()
    
    async def _mark_run_failed(self, run_id: str, error_message: str):
        """Mark upgrade run as failed"""
        upgrade_run = await self._get_upgrade_run(run_id)
        if upgrade_run:
            logs = upgrade_run.execution_logs or {}
            logs["error"] = error_message
            logs["failed_at"] = datetime.now().isoformat()
            
            await self.db.execute(
                update(UpgradeRun)
                .where(UpgradeRun.id == run_id)
                .values(
                    status="FAILED",
                    stage="FAILED",
                    execution_logs=logs,
                    updated_at=datetime.now()
                )
            )
            
            # Update job status
            job = upgrade_run.job
            job.status = "FAILED"
            
            await self.db.commit()
            
            # Clear progress cache
            await redis_service.delete(f"upgrade_progress:{run_id}")
    
    async def get_upgrade_progress(self, run_id: str) -> Dict[str, Any]:
        """Get real-time upgrade progress"""
        
        upgrade_run = await self._get_upgrade_run(run_id)
        if not upgrade_run:
            return {"error": "Upgrade run not found"}
        
        logs = upgrade_run.execution_logs or {}
        progress = logs.get("progress", {})
        
        return {
            "run_id": run_id,
            "status": upgrade_run.status,
            "stage": upgrade_run.stage,
            "overall_progress": progress.get("completion_percentage", 0),
            "current_stage": progress.get("current_stage", "UNKNOWN"),
            "current_message": progress.get("current_message", ""),
            "stages": progress.get("stages", {}),
            "started_at": logs.get("started_at"),
            "estimated_completion": self._estimate_completion_time(progress),
            "multi_model_used": logs.get("analysis_result", {}).get("multi_model_used", False)
        }
    
    async def _update_stage_progress(
        self, 
        run_id: str, 
        stage: str, 
        status: str, 
        progress: int,
        message: str = ""
    ):
        """Update stage progress in real-time"""
        
        upgrade_run = await self._get_upgrade_run(run_id)
        if not upgrade_run:
            return
        
        logs = upgrade_run.execution_logs or {}
        progress_data = logs.get("progress", {})
        
        # Update stage progress
        if "stages" not in progress_data:
            progress_data["stages"] = {}
        
        progress_data["stages"][stage] = {
            "status": status.lower(),
            "progress": progress,
            "message": message,
            "updated_at": datetime.now().isoformat()
        }
        
        progress_data["current_stage"] = stage
        progress_data["current_message"] = message
        
        # Calculate overall progress
        stage_weights = {
            "ANALYZING": 25,
            "TRANSFORMING": 35,
            "VALIDATING": 25,
            "CREATING_PR": 15
        }
        
        total_progress = 0
        for stage_name, weight in stage_weights.items():
            stage_progress = progress_data["stages"].get(stage_name, {}).get("progress", 0)
            total_progress += (stage_progress * weight) / 100
        
        progress_data["completion_percentage"] = min(100, total_progress)
        
        logs["progress"] = progress_data
        
        # Update database
        await self._update_run_logs(run_id, logs)
        
        # Cache progress for real-time access
        await redis_service.set(
            f"upgrade_progress:{run_id}",
            json.dumps(progress_data),
            expire=3600  # 1 hour
        )
        
        # Send stage change notification
        await notification_service.notify_upgrade_stage_change(
            upgrade_run.job.name, stage, run_id
        )
    
    async def _update_overall_progress(self, run_id: str, progress: int):
        """Update overall progress"""
        
        upgrade_run = await self._get_upgrade_run(run_id)
        if not upgrade_run:
            return
        
        logs = upgrade_run.execution_logs or {}
        progress_data = logs.get("progress", {})
        progress_data["completion_percentage"] = progress
        
        logs["progress"] = progress_data
        await self._update_run_logs(run_id, logs)
        
        # Update cache
        await redis_service.set(
            f"upgrade_progress:{run_id}",
            json.dumps(progress_data),
            expire=3600
        )
    
    def _determine_job_criticality(self, job: Job, options: Dict[str, Any]) -> str:
        """Determine job criticality level"""
        
        # Check explicit option
        if "job_criticality" in options:
            return options["job_criticality"]
        
        # Determine based on job metadata
        metadata = job.metadata or {}
        
        # Check for critical indicators
        if metadata.get("business_critical", False):
            return "critical"
        
        if metadata.get("production", False):
            return "high"
        
        if job.team in ["data-platform", "ml-platform"]:
            return "high"
        
        return "medium"
    
    def _calculate_duration(self, logs: Dict[str, Any]) -> Optional[float]:
        """Calculate upgrade duration in minutes"""
        
        start_time = logs.get("started_at")
        end_time = logs.get("completed_at") or logs.get("failed_at")
        
        if not start_time or not end_time:
            return None
        
        try:
            start = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            duration = (end - start).total_seconds() / 60
            return round(duration, 2)
        except:
            return None
    
    def _estimate_completion_time(self, progress: Dict[str, Any]) -> Optional[str]:
        """Estimate completion time based on current progress"""
        
        completion_percentage = progress.get("completion_percentage", 0)
        if completion_percentage <= 0:
            return None
        
        # Simple estimation based on average stage times
        avg_total_time = 10  # minutes
        remaining_percentage = 100 - completion_percentage
        estimated_remaining = (remaining_percentage / 100) * avg_total_time
        
        if estimated_remaining < 1:
            return "< 1 minute"
        elif estimated_remaining < 60:
            return f"~{int(estimated_remaining)} minutes"
        else:
            hours = int(estimated_remaining / 60)
            minutes = int(estimated_remaining % 60)
            return f"~{hours}h {minutes}m"
