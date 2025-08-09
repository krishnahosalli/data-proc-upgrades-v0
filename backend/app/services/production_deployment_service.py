"""Production deployment service with blue-green and canary deployment strategies"""

from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
import asyncio
import json
import uuid
from datetime import datetime, timedelta
from enum import Enum
import logging
from google.cloud import dataproc_v1
from google.cloud import monitoring_v3
from google.cloud import storage

from app.models.job import Job, UpgradeRun
from app.models.user import User
from app.core.redis import redis_service
from app.core.config import settings
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

class DeploymentStrategy(str, Enum):
    BLUE_GREEN = "blue_green"
    CANARY = "canary"
    ROLLING = "rolling"
    IMMEDIATE = "immediate"

class DeploymentPhase(str, Enum):
    PREPARING = "preparing"
    DEPLOYING = "deploying"
    VALIDATING = "validating"
    MONITORING = "monitoring"
    PROMOTING = "promoting"
    COMPLETED = "completed"
    ROLLING_BACK = "rolling_back"
    FAILED = "failed"

class ProductionDeploymentService:
    """Service for managing production deployments with various strategies"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.project_id = settings.GCP_PROJECT_ID
        self.region = settings.GCP_REGION
        self.dataproc_client = dataproc_v1.ClusterControllerClient()
        self.monitoring_client = monitoring_v3.MetricServiceClient()
        self.storage_client = storage.Client()
    
    async def start_production_deployment(
        self,
        run_id: str,
        deployment_config: Dict[str, Any],
        user_id: str
    ) -> Dict[str, Any]:
        """Start production deployment with specified strategy"""
        
        upgrade_run = await self._get_upgrade_run(run_id)
        if not upgrade_run:
            raise ValueError("Upgrade run not found")
        
        if upgrade_run.status != "APPROVED":
            raise ValueError("Upgrade run must be approved before production deployment")
        
        deployment_id = str(uuid.uuid4())
        strategy = DeploymentStrategy(deployment_config.get("strategy", "blue_green"))
        
        try:
            # Create deployment record
            deployment = {
                "deployment_id": deployment_id,
                "run_id": run_id,
                "job_id": str(upgrade_run.job.id),
                "strategy": strategy.value,
                "phase": DeploymentPhase.PREPARING.value,
                "status": "active",
                "config": deployment_config,
                "initiated_by": user_id,
                "started_at": datetime.now().isoformat(),
                "current_traffic_split": {"blue": 100, "green": 0} if strategy == DeploymentStrategy.BLUE_GREEN else {"original": 100, "canary": 0},
                "health_metrics": {
                    "error_rate": 0.0,
                    "latency_p95": 0.0,
                    "throughput": 0.0,
                    "success_rate": 100.0
                },
                "rollback_plan": self._generate_rollback_plan(upgrade_run.job, deployment_config),
                "monitoring_config": self._generate_monitoring_config(deployment_config),
                "timeline": [
                    {
                        "phase": DeploymentPhase.PREPARING.value,
                        "started_at": datetime.now().isoformat(),
                        "status": "in_progress",
                        "message": "Preparing production deployment"
                    }
                ]
            }
            
            # Store deployment
            await redis_service.set(
                f"prod_deployment:{deployment_id}",
                json.dumps(deployment),
                expire=86400 * 7  # 7 days
            )
            
            # Update upgrade run
            await self.db.execute(
                update(UpgradeRun)
                .where(UpgradeRun.id == run_id)
                .values(
                    stage="PRODUCTION_DEPLOYMENT",
                    status="DEPLOYING",
                    updated_at=datetime.now()
                )
            )
            await self.db.commit()
            
            # Start deployment process
            asyncio.create_task(self._execute_deployment_strategy(deployment_id, strategy))
            
            # Send notification
            await notification_service.notify_production_deployment_started(
                upgrade_run.job.name, deployment_id, strategy.value, user_id
            )
            
            logger.info(f"Started production deployment {deployment_id} with strategy {strategy.value}")
            
            return deployment
            
        except Exception as e:
            logger.error(f"Failed to start production deployment: {str(e)}")
            raise
    
    async def get_deployment_status(self, deployment_id: str) -> Optional[Dict[str, Any]]:
        """Get current deployment status and metrics"""
        
        cached_deployment = await redis_service.get(f"prod_deployment:{deployment_id}")
        if not cached_deployment:
            return None
        
        deployment = json.loads(cached_deployment)
        
        # Get real-time metrics
        if deployment["status"] == "active":
            current_metrics = await self._get_current_metrics(deployment)
            deployment["health_metrics"] = current_metrics
        
        return deployment
    
    async def promote_deployment(self, deployment_id: str, user_id: str) -> Dict[str, Any]:
        """Promote canary or blue-green deployment to full production"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            raise ValueError("Deployment not found")
        
        if deployment["phase"] not in [DeploymentPhase.MONITORING.value, DeploymentPhase.VALIDATING.value]:
            raise ValueError(f"Cannot promote deployment in phase {deployment['phase']}")
        
        try:
            # Update deployment phase
            deployment["phase"] = DeploymentPhase.PROMOTING.value
            deployment["promoted_by"] = user_id
            deployment["promoted_at"] = datetime.now().isoformat()
            
            # Add timeline entry
            deployment["timeline"].append({
                "phase": DeploymentPhase.PROMOTING.value,
                "started_at": datetime.now().isoformat(),
                "status": "in_progress",
                "message": f"Promoting deployment to full production (initiated by user)"
            })
            
            # Store updated deployment
            await redis_service.set(
                f"prod_deployment:{deployment_id}",
                json.dumps(deployment),
                expire=86400 * 7
            )
            
            # Execute promotion
            asyncio.create_task(self._execute_promotion(deployment_id))
            
            # Send notification
            await notification_service.notify_deployment_promoted(
                deployment["job_id"], deployment_id, user_id
            )
            
            return {"message": "Deployment promotion started", "deployment_id": deployment_id}
            
        except Exception as e:
            logger.error(f"Failed to promote deployment: {str(e)}")
            raise
    
    async def rollback_deployment(
        self, 
        deployment_id: str, 
        user_id: str, 
        reason: str
    ) -> Dict[str, Any]:
        """Rollback production deployment to previous version"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            raise ValueError("Deployment not found")
        
        if deployment["status"] != "active":
            raise ValueError("Cannot rollback inactive deployment")
        
        try:
            # Update deployment phase
            deployment["phase"] = DeploymentPhase.ROLLING_BACK.value
            deployment["rollback_initiated_by"] = user_id
            deployment["rollback_reason"] = reason
            deployment["rollback_started_at"] = datetime.now().isoformat()
            
            # Add timeline entry
            deployment["timeline"].append({
                "phase": DeploymentPhase.ROLLING_BACK.value,
                "started_at": datetime.now().isoformat(),
                "status": "in_progress",
                "message": f"Rolling back deployment: {reason}"
            })
            
            # Store updated deployment
            await redis_service.set(
                f"prod_deployment:{deployment_id}",
                json.dumps(deployment),
                expire=86400 * 7
            )
            
            # Execute rollback
            asyncio.create_task(self._execute_rollback(deployment_id))
            
            # Send notification
            await notification_service.notify_deployment_rollback(
                deployment["job_id"], deployment_id, reason, user_id
            )
            
            return {"message": "Deployment rollback started", "deployment_id": deployment_id}
            
        except Exception as e:
            logger.error(f"Failed to rollback deployment: {str(e)}")
            raise
    
    async def list_active_deployments(self, job_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all active production deployments"""
        
        deployments = []
        
        # Get all deployment keys
        keys = await redis_service.scan_keys("prod_deployment:*")
        
        for key in keys:
            deployment_data = await redis_service.get(key)
            if deployment_data:
                deployment = json.loads(deployment_data)
                
                # Filter by job_id if specified
                if job_id and deployment.get("job_id") != job_id:
                    continue
                
                # Only include active deployments
                if deployment.get("status") == "active":
                    deployments.append(deployment)
        
        # Sort by start time (newest first)
        deployments.sort(key=lambda x: x.get("started_at", ""), reverse=True)
        
        return deployments
    
    async def get_deployment_metrics(
        self, 
        deployment_id: str, 
        time_range_hours: int = 24
    ) -> Dict[str, Any]:
        """Get detailed metrics for a deployment"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            raise ValueError("Deployment not found")
        
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=time_range_hours)
        
        # Mock metrics - in real implementation, would query monitoring system
        metrics = {
            "deployment_id": deployment_id,
            "time_range": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat(),
                "hours": time_range_hours
            },
            "current_metrics": deployment.get("health_metrics", {}),
            "historical_metrics": self._generate_historical_metrics(deployment, start_time, end_time),
            "alerts": self._get_deployment_alerts(deployment),
            "traffic_split_history": self._get_traffic_split_history(deployment),
            "comparison_with_baseline": self._compare_with_baseline(deployment)
        }
        
        return metrics
    
    async def _execute_deployment_strategy(self, deployment_id: str, strategy: DeploymentStrategy):
        """Execute the specified deployment strategy"""
        
        try:
            if strategy == DeploymentStrategy.BLUE_GREEN:
                await self._execute_blue_green_deployment(deployment_id)
            elif strategy == DeploymentStrategy.CANARY:
                await self._execute_canary_deployment(deployment_id)
            elif strategy == DeploymentStrategy.ROLLING:
                await self._execute_rolling_deployment(deployment_id)
            elif strategy == DeploymentStrategy.IMMEDIATE:
                await self._execute_immediate_deployment(deployment_id)
            
        except Exception as e:
            logger.error(f"Deployment strategy execution failed for {deployment_id}: {str(e)}")
            await self._mark_deployment_failed(deployment_id, str(e))
    
    async def _execute_blue_green_deployment(self, deployment_id: str):
        """Execute blue-green deployment strategy"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            return
        
        try:
            # Phase 1: Deploy to Green environment
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.DEPLOYING, 
                "Deploying to green environment"
            )
            
            await asyncio.sleep(5.0)  # Simulate deployment time
            
            # Phase 2: Validate Green environment
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.VALIDATING,
                "Validating green environment"
            )
            
            validation_result = await self._validate_green_environment(deployment)
            if not validation_result["passed"]:
                raise Exception(f"Green environment validation failed: {validation_result['errors']}")
            
            # Phase 3: Start monitoring period
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.MONITORING,
                "Monitoring green environment performance"
            )
            
            # Monitor for configured duration
            monitoring_duration = deployment["config"].get("monitoring_duration_minutes", 30)
            await self._monitor_deployment_health(deployment_id, monitoring_duration)
            
            # Check if auto-promotion is enabled
            if deployment["config"].get("auto_promote", False):
                await self._execute_promotion(deployment_id)
            else:
                # Wait for manual promotion
                deployment["phase"] = DeploymentPhase.MONITORING.value
                deployment["timeline"].append({
                    "phase": DeploymentPhase.MONITORING.value,
                    "started_at": datetime.now().isoformat(),
                    "status": "waiting_for_promotion",
                    "message": "Waiting for manual promotion to complete blue-green switch"
                })
                
                await redis_service.set(
                    f"prod_deployment:{deployment_id}",
                    json.dumps(deployment),
                    expire=86400 * 7
                )
            
        except Exception as e:
            logger.error(f"Blue-green deployment failed: {str(e)}")
            await self._mark_deployment_failed(deployment_id, str(e))
    
    async def _execute_canary_deployment(self, deployment_id: str):
        """Execute canary deployment strategy"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            return
        
        try:
            # Phase 1: Deploy canary version
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.DEPLOYING,
                "Deploying canary version"
            )
            
            await asyncio.sleep(3.0)  # Simulate deployment time
            
            # Phase 2: Start with small traffic percentage
            canary_config = deployment["config"].get("canary", {})
            initial_traffic = canary_config.get("initial_traffic_percent", 5)
            
            await self._update_traffic_split(deployment_id, {
                "original": 100 - initial_traffic,
                "canary": initial_traffic
            })
            
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.VALIDATING,
                f"Validating canary with {initial_traffic}% traffic"
            )
            
            # Phase 3: Gradual traffic increase
            traffic_steps = canary_config.get("traffic_steps", [5, 25, 50, 100])
            step_duration = canary_config.get("step_duration_minutes", 15)
            
            for step_traffic in traffic_steps:
                await self._update_traffic_split(deployment_id, {
                    "original": 100 - step_traffic,
                    "canary": step_traffic
                })
                
                await self._update_deployment_phase(
                    deployment_id, DeploymentPhase.MONITORING,
                    f"Monitoring canary with {step_traffic}% traffic"
                )
                
                # Monitor this step
                await self._monitor_canary_step(deployment_id, step_traffic, step_duration)
                
                # Check if we should continue
                health_check = await self._check_canary_health(deployment_id)
                if not health_check["healthy"]:
                    raise Exception(f"Canary health check failed: {health_check['issues']}")
            
            # Phase 4: Complete promotion
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.PROMOTING,
                "Promoting canary to full production"
            )
            
            await self._complete_canary_promotion(deployment_id)
            
        except Exception as e:
            logger.error(f"Canary deployment failed: {str(e)}")
            await self._mark_deployment_failed(deployment_id, str(e))
    
    async def _execute_rolling_deployment(self, deployment_id: str):
        """Execute rolling deployment strategy"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            return
        
        try:
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.DEPLOYING,
                "Starting rolling deployment"
            )
            
            rolling_config = deployment["config"].get("rolling", {})
            batch_size = rolling_config.get("batch_size", 1)
            batch_delay = rolling_config.get("batch_delay_minutes", 5)
            
            # Simulate rolling deployment across instances
            total_instances = 6  # Mock instance count
            batches = (total_instances + batch_size - 1) // batch_size
            
            for batch_num in range(batches):
                start_instance = batch_num * batch_size
                end_instance = min(start_instance + batch_size, total_instances)
                
                await self._update_deployment_phase(
                    deployment_id, DeploymentPhase.DEPLOYING,
                    f"Deploying batch {batch_num + 1}/{batches} (instances {start_instance + 1}-{end_instance})"
                )
                
                # Simulate batch deployment
                await asyncio.sleep(2.0)
                
                # Health check after each batch
                health_check = await self._check_rolling_batch_health(deployment_id, batch_num + 1)
                if not health_check["healthy"]:
                    raise Exception(f"Rolling deployment batch {batch_num + 1} failed health check")
                
                # Wait between batches (except for last batch)
                if batch_num < batches - 1:
                    await asyncio.sleep(batch_delay * 60)  # Convert minutes to seconds for demo
            
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.COMPLETED,
                "Rolling deployment completed successfully"
            )
            
            await self._complete_deployment(deployment_id)
            
        except Exception as e:
            logger.error(f"Rolling deployment failed: {str(e)}")
            await self._mark_deployment_failed(deployment_id, str(e))
    
    async def _execute_immediate_deployment(self, deployment_id: str):
        """Execute immediate deployment strategy"""
        
        try:
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.DEPLOYING,
                "Executing immediate deployment"
            )
            
            # Simulate immediate deployment
            await asyncio.sleep(3.0)
            
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.VALIDATING,
                "Validating immediate deployment"
            )
            
            # Quick validation
            validation_result = await self._validate_immediate_deployment(deployment_id)
            if not validation_result["passed"]:
                raise Exception(f"Immediate deployment validation failed: {validation_result['errors']}")
            
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.COMPLETED,
                "Immediate deployment completed successfully"
            )
            
            await self._complete_deployment(deployment_id)
            
        except Exception as e:
            logger.error(f"Immediate deployment failed: {str(e)}")
            await self._mark_deployment_failed(deployment_id, str(e))
    
    async def _execute_promotion(self, deployment_id: str):
        """Execute promotion to complete deployment"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            return
        
        try:
            strategy = deployment["strategy"]
            
            if strategy == "blue_green":
                # Switch traffic from blue to green
                await self._update_traffic_split(deployment_id, {"blue": 0, "green": 100})
                await asyncio.sleep(2.0)  # Allow traffic to stabilize
                
                # Decommission blue environment
                await self._decommission_blue_environment(deployment_id)
                
            elif strategy == "canary":
                # Complete canary promotion
                await self._complete_canary_promotion(deployment_id)
            
            await self._update_deployment_phase(
                deployment_id, DeploymentPhase.COMPLETED,
                "Deployment promoted and completed successfully"
            )
            
            await self._complete_deployment(deployment_id)
            
        except Exception as e:
            logger.error(f"Deployment promotion failed: {str(e)}")
            await self._mark_deployment_failed(deployment_id, str(e))
    
    async def _execute_rollback(self, deployment_id: str):
        """Execute deployment rollback"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            return
        
        try:
            rollback_plan = deployment["rollback_plan"]
            strategy = deployment["strategy"]
            
            if strategy == "blue_green":
                # Switch traffic back to blue
                await self._update_traffic_split(deployment_id, {"blue": 100, "green": 0})
                await asyncio.sleep(1.0)
                
                # Decommission green environment
                await self._decommission_green_environment(deployment_id)
                
            elif strategy == "canary":
                # Route all traffic back to original
                await self._update_traffic_split(deployment_id, {"original": 100, "canary": 0})
                await asyncio.sleep(1.0)
                
                # Decommission canary
                await self._decommission_canary_environment(deployment_id)
            
            elif strategy == "rolling":
                # Roll back in reverse order
                await self._execute_rolling_rollback(deployment_id)
            
            elif strategy == "immediate":
                # Redeploy previous version
                await self._redeploy_previous_version(deployment_id)
            
            # Mark rollback complete
            deployment["phase"] = DeploymentPhase.COMPLETED.value
            deployment["status"] = "rolled_back"
            deployment["rollback_completed_at"] = datetime.now().isoformat()
            
            deployment["timeline"].append({
                "phase": DeploymentPhase.COMPLETED.value,
                "started_at": datetime.now().isoformat(),
                "status": "completed",
                "message": "Rollback completed successfully"
            })
            
            await redis_service.set(
                f"prod_deployment:{deployment_id}",
                json.dumps(deployment),
                expire=86400 * 7
            )
            
            # Update upgrade run
            await self.db.execute(
                update(UpgradeRun)
                .where(UpgradeRun.id == deployment["run_id"])
                .values(
                    stage="ROLLED_BACK",
                    status="FAILED",
                    updated_at=datetime.now()
                )
            )
            await self.db.commit()
            
            logger.info(f"Rollback completed for deployment {deployment_id}")
            
        except Exception as e:
            logger.error(f"Rollback execution failed: {str(e)}")
            await self._mark_deployment_failed(deployment_id, f"Rollback failed: {str(e)}")
    
    async def _update_deployment_phase(self, deployment_id: str, phase: DeploymentPhase, message: str):
        """Update deployment phase and add timeline entry"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            return
        
        deployment["phase"] = phase.value
        deployment["timeline"].append({
            "phase": phase.value,
            "started_at": datetime.now().isoformat(),
            "status": "in_progress",
            "message": message
        })
        
        await redis_service.set(
            f"prod_deployment:{deployment_id}",
            json.dumps(deployment),
            expire=86400 * 7
        )
        
        logger.info(f"Deployment {deployment_id} phase updated to {phase.value}: {message}")
    
    async def _update_traffic_split(self, deployment_id: str, traffic_split: Dict[str, int]):
        """Update traffic split configuration"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            return
        
        deployment["current_traffic_split"] = traffic_split
        deployment["traffic_split_updated_at"] = datetime.now().isoformat()
        
        await redis_service.set(
            f"prod_deployment:{deployment_id}",
            json.dumps(deployment),
            expire=86400 * 7
        )
        
        logger.info(f"Traffic split updated for deployment {deployment_id}: {traffic_split}")
    
    async def _monitor_deployment_health(self, deployment_id: str, duration_minutes: int):
        """Monitor deployment health for specified duration"""
        
        end_time = datetime.now() + timedelta(minutes=duration_minutes)
        
        while datetime.now() < end_time:
            deployment = await self.get_deployment_status(deployment_id)
            if not deployment or deployment["status"] != "active":
                break
            
            # Get current metrics
            current_metrics = await self._get_current_metrics(deployment)
            
            # Check health thresholds
            health_check = await self._check_deployment_health_thresholds(current_metrics, deployment["config"])
            
            if not health_check["healthy"]:
                raise Exception(f"Health check failed during monitoring: {health_check['issues']}")
            
            # Update metrics
            deployment["health_metrics"] = current_metrics
            await redis_service.set(
                f"prod_deployment:{deployment_id}",
                json.dumps(deployment),
                expire=86400 * 7
            )
            
            # Wait before next check
            await asyncio.sleep(30)  # Check every 30 seconds
    
    async def _validate_green_environment(self, deployment: Dict[str, Any]) -> Dict[str, Any]:
        """Validate green environment in blue-green deployment"""
        
        # Mock validation
        await asyncio.sleep(2.0)
        
        # Simulate validation checks
        validation_checks = [
            {"name": "health_check", "passed": True},
            {"name": "connectivity_check", "passed": True},
            {"name": "data_consistency_check", "passed": True},
            {"name": "performance_baseline", "passed": True}
        ]
        
        passed_checks = sum(1 for check in validation_checks if check["passed"])
        all_passed = passed_checks == len(validation_checks)
        
        return {
            "passed": all_passed,
            "checks": validation_checks,
            "score": (passed_checks / len(validation_checks)) * 100,
            "errors": [check["name"] for check in validation_checks if not check["passed"]]
        }
    
    async def _get_current_metrics(self, deployment: Dict[str, Any]) -> Dict[str, Any]:
        """Get current deployment metrics"""
        
        # Mock metrics - in real implementation, would query monitoring system
        base_metrics = {
            "error_rate": 0.5,
            "latency_p95": 150.0,
            "throughput": 1000.0,
            "success_rate": 99.5,
            "cpu_utilization": 45.0,
            "memory_utilization": 60.0
        }
        
        # Add some variation based on deployment phase
        phase = deployment.get("phase", "monitoring")
        if phase in ["deploying", "validating"]:
            base_metrics["error_rate"] *= 1.2
            base_metrics["latency_p95"] *= 1.1
        
        return base_metrics
    
    async def _check_deployment_health_thresholds(
        self, 
        metrics: Dict[str, Any], 
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Check if metrics meet health thresholds"""
        
        thresholds = config.get("health_thresholds", {
            "max_error_rate": 2.0,
            "max_latency_p95": 500.0,
            "min_success_rate": 95.0
        })
        
        issues = []
        
        if metrics["error_rate"] > thresholds["max_error_rate"]:
            issues.append(f"Error rate {metrics['error_rate']}% exceeds threshold {thresholds['max_error_rate']}%")
        
        if metrics["latency_p95"] > thresholds["max_latency_p95"]:
            issues.append(f"P95 latency {metrics['latency_p95']}ms exceeds threshold {thresholds['max_latency_p95']}ms")
        
        if metrics["success_rate"] < thresholds["min_success_rate"]:
            issues.append(f"Success rate {metrics['success_rate']}% below threshold {thresholds['min_success_rate']}%")
        
        return {
            "healthy": len(issues) == 0,
            "issues": issues,
            "metrics": metrics,
            "thresholds": thresholds
        }
    
    def _generate_rollback_plan(self, job: Job, config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate rollback plan for deployment"""
        
        return {
            "strategy": config.get("strategy", "blue_green"),
            "rollback_timeout_minutes": config.get("rollback_timeout_minutes", 10),
            "preserve_data": config.get("preserve_data_on_rollback", True),
            "notification_channels": config.get("rollback_notification_channels", []),
            "automated_rollback_triggers": {
                "error_rate_threshold": config.get("auto_rollback_error_rate", 5.0),
                "latency_threshold": config.get("auto_rollback_latency", 1000.0),
                "success_rate_threshold": config.get("auto_rollback_success_rate", 90.0)
            }
        }
    
    def _generate_monitoring_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate monitoring configuration for deployment"""
        
        return {
            "metrics_collection_interval": config.get("metrics_interval_seconds", 30),
            "alert_channels": config.get("alert_channels", []),
            "dashboard_url": f"https://monitoring.example.com/deployments/{uuid.uuid4()}",
            "log_aggregation": {
                "enabled": True,
                "retention_days": 30
            },
            "custom_metrics": config.get("custom_metrics", [])
        }
    
    def _generate_historical_metrics(
        self, 
        deployment: Dict[str, Any], 
        start_time: datetime, 
        end_time: datetime
    ) -> List[Dict[str, Any]]:
        """Generate historical metrics for deployment"""
        
        # Mock historical data
        metrics = []
        current_time = start_time
        interval = timedelta(minutes=5)
        
        while current_time <= end_time:
            metrics.append({
                "timestamp": current_time.isoformat(),
                "error_rate": 0.3 + (hash(str(current_time)) % 100) / 1000,
                "latency_p95": 140 + (hash(str(current_time)) % 50),
                "throughput": 950 + (hash(str(current_time)) % 100),
                "success_rate": 99.7 - (hash(str(current_time)) % 10) / 100
            })
            current_time += interval
        
        return metrics
    
    def _get_deployment_alerts(self, deployment: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get active alerts for deployment"""
        
        # Mock alerts
        alerts = []
        
        if deployment.get("phase") == "monitoring":
            alerts.append({
                "id": str(uuid.uuid4()),
                "severity": "warning",
                "message": "Latency slightly elevated during monitoring period",
                "created_at": datetime.now().isoformat(),
                "resolved": False
            })
        
        return alerts
    
    def _get_traffic_split_history(self, deployment: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get traffic split history for deployment"""
        
        # Mock traffic split history
        history = [
            {
                "timestamp": deployment.get("started_at"),
                "split": {"blue": 100, "green": 0} if deployment["strategy"] == "blue_green" else {"original": 100, "canary": 0}
            }
        ]
        
        if deployment["strategy"] == "canary" and deployment.get("phase") in ["monitoring", "promoting", "completed"]:
            # Add canary progression
            for traffic in [5, 25, 50, 100]:
                history.append({
                    "timestamp": (datetime.now() - timedelta(minutes=30-traffic)).isoformat(),
                    "split": {"original": 100-traffic, "canary": traffic}
                })
        
        return history
    
    def _compare_with_baseline(self, deployment: Dict[str, Any]) -> Dict[str, Any]:
        """Compare deployment metrics with baseline"""
        
        current_metrics = deployment.get("health_metrics", {})
        
        # Mock baseline metrics
        baseline_metrics = {
            "error_rate": 0.3,
            "latency_p95": 145.0,
            "throughput": 980.0,
            "success_rate": 99.7
        }
        
        comparison = {}
        for metric, current_value in current_metrics.items():
            if metric in baseline_metrics:
                baseline_value = baseline_metrics[metric]
                change_percent = ((current_value - baseline_value) / baseline_value) * 100
                comparison[metric] = {
                    "current": current_value,
                    "baseline": baseline_value,
                    "change_percent": round(change_percent, 2),
                    "improved": change_percent < 0 if metric in ["error_rate", "latency_p95"] else change_percent > 0
                }
        
        return comparison
    
    async def _monitor_canary_step(self, deployment_id: str, traffic_percent: int, duration_minutes: int):
        """Monitor canary deployment step"""
        
        end_time = datetime.now() + timedelta(minutes=duration_minutes)
        
        while datetime.now() < end_time:
            health_check = await self._check_canary_health(deployment_id)
            if not health_check["healthy"]:
                raise Exception(f"Canary health check failed at {traffic_percent}% traffic")
            
            await asyncio.sleep(30)  # Check every 30 seconds
    
    async def _check_canary_health(self, deployment_id: str) -> Dict[str, Any]:
        """Check canary deployment health"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            return {"healthy": False, "issues": ["Deployment not found"]}
        
        current_metrics = await self._get_current_metrics(deployment)
        return await self._check_deployment_health_thresholds(current_metrics, deployment["config"])
    
    async def _check_rolling_batch_health(self, deployment_id: str, batch_num: int) -> Dict[str, Any]:
        """Check health of rolling deployment batch"""
        
        # Mock batch health check
        await asyncio.sleep(1.0)
        
        return {
            "healthy": True,
            "batch_number": batch_num,
            "instances_healthy": True,
            "issues": []
        }
    
    async def _validate_immediate_deployment(self, deployment_id: str) -> Dict[str, Any]:
        """Validate immediate deployment"""
        
        await asyncio.sleep(1.0)
        
        return {
            "passed": True,
            "checks": ["health_check", "connectivity_check"],
            "errors": []
        }
    
    async def _complete_canary_promotion(self, deployment_id: str):
        """Complete canary promotion"""
        
        await self._update_traffic_split(deployment_id, {"original": 0, "canary": 100})
        await asyncio.sleep(1.0)
        
        # Decommission original version
        await self._decommission_original_environment(deployment_id)
    
    async def _complete_deployment(self, deployment_id: str):
        """Mark deployment as completed"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            return
        
        deployment["status"] = "completed"
        deployment["completed_at"] = datetime.now().isoformat()
        
        deployment["timeline"].append({
            "phase": DeploymentPhase.COMPLETED.value,
            "started_at": datetime.now().isoformat(),
            "status": "completed",
            "message": "Production deployment completed successfully"
        })
        
        await redis_service.set(
            f"prod_deployment:{deployment_id}",
            json.dumps(deployment),
            expire=86400 * 7
        )
        
        # Update upgrade run
        await self.db.execute(
            update(UpgradeRun)
            .where(UpgradeRun.id == deployment["run_id"])
            .values(
                stage="COMPLETED",
                status="SUCCESS",
                updated_at=datetime.now()
            )
        )
        await self.db.commit()
        
        logger.info(f"Deployment {deployment_id} completed successfully")
    
    async def _mark_deployment_failed(self, deployment_id: str, error_message: str):
        """Mark deployment as failed"""
        
        deployment = await self.get_deployment_status(deployment_id)
        if not deployment:
            return
        
        deployment["status"] = "failed"
        deployment["phase"] = DeploymentPhase.FAILED.value
        deployment["error"] = error_message
        deployment["failed_at"] = datetime.now().isoformat()
        
        deployment["timeline"].append({
            "phase": DeploymentPhase.FAILED.value,
            "started_at": datetime.now().isoformat(),
            "status": "failed",
            "message": f"Deployment failed: {error_message}"
        })
        
        await redis_service.set(
            f"prod_deployment:{deployment_id}",
            json.dumps(deployment),
            expire=86400 * 7
        )
        
        # Update upgrade run
        await self.db.execute(
            update(UpgradeRun)
            .where(UpgradeRun.id == deployment["run_id"])
            .values(
                stage="FAILED",
                status="FAILED",
                updated_at=datetime.now()
            )
        )
        await self.db.commit()
        
        logger.error(f"Deployment {deployment_id} failed: {error_message}")
    
    # Mock environment management methods
    async def _decommission_blue_environment(self, deployment_id: str):
        await asyncio.sleep(1.0)
        logger.info(f"Decommissioned blue environment for deployment {deployment_id}")
    
    async def _decommission_green_environment(self, deployment_id: str):
        await asyncio.sleep(1.0)
        logger.info(f"Decommissioned green environment for deployment {deployment_id}")
    
    async def _decommission_canary_environment(self, deployment_id: str):
        await asyncio.sleep(1.0)
        logger.info(f"Decommissioned canary environment for deployment {deployment_id}")
    
    async def _decommission_original_environment(self, deployment_id: str):
        await asyncio.sleep(1.0)
        logger.info(f"Decommissioned original environment for deployment {deployment_id}")
    
    async def _execute_rolling_rollback(self, deployment_id: str):
        await asyncio.sleep(2.0)
        logger.info(f"Executed rolling rollback for deployment {deployment_id}")
    
    async def _redeploy_previous_version(self, deployment_id: str):
        await asyncio.sleep(3.0)
        logger.info(f"Redeployed previous version for deployment {deployment_id}")
    
    async def _get_upgrade_run(self, run_id: str) -> Optional[UpgradeRun]:
        """Get upgrade run with job"""
        result = await self.db.execute(
            select(UpgradeRun)
            .options(selectinload(UpgradeRun.job))
            .where(UpgradeRun.id == run_id)
        )
        return result.scalar_one_or_none()
