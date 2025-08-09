"""Staging environment service for testing upgraded jobs"""

from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
import asyncio
import json
import uuid
from datetime import datetime
import logging
import tempfile
import os

from app.models.job import Job, UpgradeRun
from app.services.dataproc_service import DataprocService
from app.core.redis import redis_service

logger = logging.getLogger(__name__)

class StagingService:
    """Service for managing staging environment deployments"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.dataproc_service = DataprocService()
    
    async def deploy_to_staging(
        self, 
        job: Job, 
        upgrade_run: UpgradeRun,
        config: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Deploy both original and upgraded versions to staging"""
        
        deployment_id = str(uuid.uuid4())
        config = config or {}
        
        try:
            # Create staging environment
            staging_env = await self._create_staging_environment(job, deployment_id, config)
            
            # Deploy original version
            original_deployment = await self._deploy_version_to_staging(
                job, upgrade_run.original_code, "original", staging_env, config
            )
            
            # Deploy upgraded version
            upgraded_deployment = await self._deploy_version_to_staging(
                job, upgrade_run.upgraded_code, "upgraded", staging_env, config
            )
            
            # Store deployment metadata
            deployment_metadata = {
                "deployment_id": deployment_id,
                "job_id": str(job.id),
                "run_id": str(upgrade_run.id),
                "staging_environment": staging_env,
                "original_deployment": original_deployment,
                "upgraded_deployment": upgraded_deployment,
                "status": "deployed",
                "created_at": datetime.now().isoformat(),
                "config": config
            }
            
            # Cache deployment info
            await redis_service.set(
                f"staging_deployment:{deployment_id}",
                json.dumps(deployment_metadata),
                expire=86400 * 3  # 3 days
            )
            
            logger.info(f"Successfully deployed job {job.name} to staging environment {deployment_id}")
            
            return deployment_metadata
            
        except Exception as e:
            logger.error(f"Failed to deploy to staging: {str(e)}")
            raise
    
    async def run_staging_tests(
        self, 
        deployment_id: str, 
        test_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run tests in staging environment"""
        
        deployment = await self.get_staging_deployment(deployment_id)
        if not deployment:
            raise ValueError("Staging deployment not found")
        
        test_results = {
            "deployment_id": deployment_id,
            "test_started_at": datetime.now().isoformat(),
            "tests": []
        }
        
        try:
            # Run data validation tests
            if test_config.get("run_data_validation", True):
                data_test_result = await self._run_staging_data_tests(deployment, test_config)
                test_results["tests"].append(data_test_result)
            
            # Run performance tests
            if test_config.get("run_performance_tests", True):
                perf_test_result = await self._run_staging_performance_tests(deployment, test_config)
                test_results["tests"].append(perf_test_result)
            
            # Run integration tests
            if test_config.get("run_integration_tests", True):
                integration_test_result = await self._run_staging_integration_tests(deployment, test_config)
                test_results["tests"].append(integration_test_result)
            
            # Calculate overall results
            all_passed = all(test["passed"] for test in test_results["tests"])
            overall_score = sum(test["score"] for test in test_results["tests"]) / len(test_results["tests"])
            
            test_results.update({
                "overall_passed": all_passed,
                "overall_score": overall_score,
                "test_completed_at": datetime.now().isoformat()
            })
            
            # Update deployment with test results
            deployment["test_results"] = test_results
            deployment["status"] = "tested"
            
            await redis_service.set(
                f"staging_deployment:{deployment_id}",
                json.dumps(deployment),
                expire=86400 * 3
            )
            
            logger.info(f"Completed staging tests for deployment {deployment_id}")
            
            return test_results
            
        except Exception as e:
            logger.error(f"Staging tests failed: {str(e)}")
            test_results["error"] = str(e)
            test_results["overall_passed"] = False
            test_results["test_completed_at"] = datetime.now().isoformat()
            return test_results
    
    async def cleanup_staging_deployment(self, deployment_id: str) -> bool:
        """Clean up staging environment resources"""
        
        deployment = await self.get_staging_deployment(deployment_id)
        if not deployment:
            return False
        
        try:
            # Clean up staging resources
            await self._cleanup_staging_resources(deployment)
            
            # Remove from cache
            await redis_service.delete(f"staging_deployment:{deployment_id}")
            
            logger.info(f"Cleaned up staging deployment {deployment_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to cleanup staging deployment: {str(e)}")
            return False
    
    async def get_staging_deployment(self, deployment_id: str) -> Optional[Dict[str, Any]]:
        """Get staging deployment details"""
        
        cached_deployment = await redis_service.get(f"staging_deployment:{deployment_id}")
        if cached_deployment:
            return json.loads(cached_deployment)
        
        return None
    
    async def list_active_staging_deployments(self) -> List[Dict[str, Any]]:
        """List all active staging deployments"""
        
        # In real implementation, would query actual staging infrastructure
        # For now, return mock data
        return []
    
    async def _create_staging_environment(
        self, 
        job: Job, 
        deployment_id: str, 
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create staging environment infrastructure"""
        
        # Mock staging environment creation
        await asyncio.sleep(1.0)  # Simulate setup time
        
        staging_env = {
            "environment_id": f"staging-{deployment_id[:8]}",
            "cluster_name": f"staging-cluster-{job.name.lower()}",
            "project_id": config.get("project_id", "staging-project"),
            "region": config.get("region", "us-central1"),
            "machine_type": config.get("machine_type", "n1-standard-4"),
            "num_workers": config.get("num_workers", 2),
            "disk_size_gb": config.get("disk_size_gb", 100),
            "created_at": datetime.now().isoformat(),
            "status": "ready"
        }
        
        logger.info(f"Created staging environment {staging_env['environment_id']}")
        
        return staging_env
    
    async def _deploy_version_to_staging(
        self, 
        job: Job, 
        code: str, 
        version: str, 
        staging_env: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Deploy a specific version to staging environment"""
        
        # Mock deployment process
        await asyncio.sleep(2.0)  # Simulate deployment time
        
        # Create temporary files for code
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            code_file_path = f.name
        
        try:
            # Upload code to staging environment
            staging_code_path = f"gs://staging-{staging_env['environment_id']}/{job.name}/{version}/main.py"
            
            # Mock code upload
            logger.info(f"Uploading {version} code to {staging_code_path}")
            
            # Create job configuration
            job_config = {
                "job_name": f"{job.name}-{version}-{uuid.uuid4().hex[:8]}",
                "main_python_file_uri": staging_code_path,
                "cluster_name": staging_env["cluster_name"],
                "region": staging_env["region"],
                "properties": config.get("spark_properties", {}),
                "args": config.get("job_args", [])
            }
            
            deployment_result = {
                "version": version,
                "job_config": job_config,
                "staging_path": staging_code_path,
                "deployment_status": "deployed",
                "deployed_at": datetime.now().isoformat(),
                "job_id": job_config["job_name"]
            }
            
            logger.info(f"Successfully deployed {version} version to staging")
            
            return deployment_result
            
        finally:
            # Clean up temporary file
            if os.path.exists(code_file_path):
                os.unlink(code_file_path)
    
    async def _run_staging_data_tests(
        self, 
        deployment: Dict[str, Any], 
        test_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run data validation tests in staging"""
        
        test_start = datetime.now()
        
        try:
            # Get test datasets
            test_datasets = test_config.get("test_datasets", ["small_dataset", "medium_dataset"])
            
            data_test_results = []
            
            for dataset_name in test_datasets:
                logger.info(f"Running staging data test with {dataset_name}")
                
                # Run original version
                original_result = await self._execute_staging_job(
                    deployment["original_deployment"], 
                    dataset_name,
                    test_config
                )
                
                # Run upgraded version
                upgraded_result = await self._execute_staging_job(
                    deployment["upgraded_deployment"], 
                    dataset_name,
                    test_config
                )
                
                # Compare results
                comparison = await self._compare_staging_results(
                    original_result, upgraded_result, dataset_name
                )
                
                data_test_results.append({
                    "dataset": dataset_name,
                    "original_result": original_result,
                    "upgraded_result": upgraded_result,
                    "comparison": comparison
                })
            
            # Calculate overall data test score
            passed_tests = sum(1 for result in data_test_results if result["comparison"]["passed"])
            overall_score = passed_tests / len(data_test_results) if data_test_results else 0
            
            execution_time = (datetime.now() - test_start).total_seconds()
            
            return {
                "test_type": "data_validation",
                "passed": passed_tests == len(data_test_results),
                "score": overall_score,
                "execution_time_seconds": execution_time,
                "details": data_test_results,
                "summary": f"Passed {passed_tests}/{len(data_test_results)} data validation tests"
            }
            
        except Exception as e:
            logger.error(f"Staging data tests failed: {str(e)}")
            execution_time = (datetime.now() - test_start).total_seconds()
            
            return {
                "test_type": "data_validation",
                "passed": False,
                "score": 0.0,
                "execution_time_seconds": execution_time,
                "error": str(e),
                "summary": "Data validation tests failed"
            }
    
    async def _run_staging_performance_tests(
        self, 
        deployment: Dict[str, Any], 
        test_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run performance tests in staging"""
        
        test_start = datetime.now()
        
        try:
            # Run performance test with larger dataset
            perf_dataset = test_config.get("performance_dataset", "performance_dataset")
            
            logger.info(f"Running staging performance test with {perf_dataset}")
            
            # Measure original version performance
            original_perf = await self._measure_staging_performance(
                deployment["original_deployment"], 
                perf_dataset,
                test_config
            )
            
            # Measure upgraded version performance
            upgraded_perf = await self._measure_staging_performance(
                deployment["upgraded_deployment"], 
                perf_dataset,
                test_config
            )
            
            # Compare performance
            perf_comparison = await self._compare_staging_performance(
                original_perf, upgraded_perf, test_config
            )
            
            execution_time = (datetime.now() - test_start).total_seconds()
            
            return {
                "test_type": "performance",
                "passed": perf_comparison["passed"],
                "score": perf_comparison["score"],
                "execution_time_seconds": execution_time,
                "details": {
                    "original_performance": original_perf,
                    "upgraded_performance": upgraded_perf,
                    "comparison": perf_comparison
                },
                "summary": perf_comparison["summary"]
            }
            
        except Exception as e:
            logger.error(f"Staging performance tests failed: {str(e)}")
            execution_time = (datetime.now() - test_start).total_seconds()
            
            return {
                "test_type": "performance",
                "passed": False,
                "score": 0.0,
                "execution_time_seconds": execution_time,
                "error": str(e),
                "summary": "Performance tests failed"
            }
    
    async def _run_staging_integration_tests(
        self, 
        deployment: Dict[str, Any], 
        test_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run integration tests in staging"""
        
        test_start = datetime.now()
        
        try:
            # Mock integration tests
            integration_tests = [
                "downstream_consumer_compatibility",
                "data_pipeline_integration",
                "monitoring_integration",
                "error_handling"
            ]
            
            integration_results = []
            
            for test_name in integration_tests:
                logger.info(f"Running integration test: {test_name}")
                
                # Mock test execution
                await asyncio.sleep(0.5)  # Simulate test time
                
                # Mock test result
                test_passed = np.random.random() > 0.1  # 90% pass rate
                
                integration_results.append({
                    "test_name": test_name,
                    "passed": test_passed,
                    "message": "Test passed" if test_passed else f"Integration test {test_name} failed"
                })
            
            passed_tests = sum(1 for result in integration_results if result["passed"])
            overall_score = passed_tests / len(integration_results)
            
            execution_time = (datetime.now() - test_start).total_seconds()
            
            return {
                "test_type": "integration",
                "passed": passed_tests == len(integration_results),
                "score": overall_score,
                "execution_time_seconds": execution_time,
                "details": integration_results,
                "summary": f"Passed {passed_tests}/{len(integration_results)} integration tests"
            }
            
        except Exception as e:
            logger.error(f"Staging integration tests failed: {str(e)}")
            execution_time = (datetime.now() - test_start).total_seconds()
            
            return {
                "test_type": "integration",
                "passed": False,
                "score": 0.0,
                "execution_time_seconds": execution_time,
                "error": str(e),
                "summary": "Integration tests failed"
            }
    
    async def _execute_staging_job(
        self, 
        deployment: Dict[str, Any], 
        dataset_name: str,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a job in staging environment"""
        
        # Mock job execution
        await asyncio.sleep(2.0)  # Simulate execution time
        
        # Generate mock results
        execution_result = {
            "job_id": deployment["job_id"],
            "dataset": dataset_name,
            "status": "completed",
            "output_path": f"gs://staging-outputs/{deployment['job_id']}/{dataset_name}/output.parquet",
            "row_count": np.random.randint(800, 1200),
            "execution_time_ms": np.random.randint(10000, 30000),
            "memory_usage_mb": np.random.randint(1000, 2000),
            "completed_at": datetime.now().isoformat()
        }
        
        return execution_result
    
    async def _measure_staging_performance(
        self, 
        deployment: Dict[str, Any], 
        dataset_name: str,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Measure performance in staging environment"""
        
        # Mock performance measurement
        await asyncio.sleep(3.0)  # Simulate longer execution for perf test
        
        performance_metrics = {
            "job_id": deployment["job_id"],
            "dataset": dataset_name,
            "execution_time_ms": np.random.randint(20000, 60000),
            "memory_usage_mb": np.random.randint(1500, 3000),
            "cpu_utilization_percent": np.random.uniform(60, 90),
            "disk_io_mb": np.random.randint(500, 2000),
            "network_io_mb": np.random.randint(100, 500),
            "measured_at": datetime.now().isoformat()
        }
        
        return performance_metrics
    
    async def _compare_staging_results(
        self, 
        original_result: Dict[str, Any], 
        upgraded_result: Dict[str, Any],
        dataset_name: str
    ) -> Dict[str, Any]:
        """Compare results from staging execution"""
        
        # Compare row counts
        row_diff = abs(original_result["row_count"] - upgraded_result["row_count"])
        row_diff_percent = (row_diff / original_result["row_count"]) * 100 if original_result["row_count"] > 0 else 0
        
        # Mock data comparison (would do actual data comparison in real implementation)
        data_match = row_diff_percent < 5  # Allow 5% difference
        
        return {
            "passed": data_match,
            "row_count_diff": row_diff,
            "row_count_diff_percent": round(row_diff_percent, 2),
            "data_match": data_match,
            "summary": f"Row count difference: {row_diff} ({row_diff_percent:.1f}%)"
        }
    
    async def _compare_staging_performance(
        self, 
        original_perf: Dict[str, Any], 
        upgraded_perf: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Compare performance metrics from staging"""
        
        # Calculate performance differences
        time_diff_percent = ((upgraded_perf["execution_time_ms"] - original_perf["execution_time_ms"]) 
                           / original_perf["execution_time_ms"]) * 100
        
        memory_diff_percent = ((upgraded_perf["memory_usage_mb"] - original_perf["memory_usage_mb"]) 
                             / original_perf["memory_usage_mb"]) * 100
        
        # Check against thresholds
        time_threshold = config.get("performance_time_threshold_percent", 25)
        memory_threshold = config.get("performance_memory_threshold_percent", 30)
        
        time_acceptable = abs(time_diff_percent) <= time_threshold
        memory_acceptable = abs(memory_diff_percent) <= memory_threshold
        
        overall_passed = time_acceptable and memory_acceptable
        
        # Calculate performance score
        performance_score = max(0, 1 - (abs(time_diff_percent) / 100) - (abs(memory_diff_percent) / 200))
        
        return {
            "passed": overall_passed,
            "score": performance_score,
            "time_diff_percent": round(time_diff_percent, 2),
            "memory_diff_percent": round(memory_diff_percent, 2),
            "time_acceptable": time_acceptable,
            "memory_acceptable": memory_acceptable,
            "summary": f"Performance: {time_diff_percent:+.1f}% time, {memory_diff_percent:+.1f}% memory"
        }
    
    async def _cleanup_staging_resources(self, deployment: Dict[str, Any]):
        """Clean up staging environment resources"""
        
        # Mock cleanup process
        await asyncio.sleep(1.0)  # Simulate cleanup time
        
        logger.info(f"Cleaning up staging environment {deployment['staging_environment']['environment_id']}")
        
        # In real implementation, would:
        # - Delete Dataproc clusters
        # - Clean up temporary storage
        # - Remove staging job artifacts
        # - Clean up network resources
