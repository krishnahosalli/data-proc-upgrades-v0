"""
Performance Benchmarking Service for automated regression testing and performance analysis
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, func

from app.core.database import get_db
from app.models.job import Job, UpgradeRun
from app.services.staging_environment_service import staging_service
from app.services.data_validation_service import data_validation_service

logger = logging.getLogger(__name__)

@dataclass
class BenchmarkResult:
    job_id: str
    benchmark_type: str
    execution_time_ms: int
    memory_usage_mb: float
    cpu_utilization: float
    data_processed_gb: float
    cost_usd: float
    performance_score: float
    baseline_comparison: float
    regression_detected: bool
    timestamp: datetime

class PerformanceBenchmarkingService:
    """Enterprise-grade performance benchmarking and regression testing"""
    
    def __init__(self):
        self.baseline_cache = {}
        self.regression_threshold = 0.15  # 15% performance degradation threshold
    
    async def run_comprehensive_benchmark(
        self,
        job_id: str,
        upgrade_run_id: str,
        benchmark_types: List[str] = None,
        baseline_job_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Run comprehensive performance benchmark suite"""
        
        logger.info(f"🚀 Starting comprehensive benchmark for job {job_id}")
        
        try:
            async with get_db() as db:
                # Get job and upgrade run details
                job = await self._get_job_details(db, job_id)
                upgrade_run = await self._get_upgrade_run_details(db, upgrade_run_id)
                
                if not job or not upgrade_run:
                    raise ValueError(f"Job {job_id} or upgrade run {upgrade_run_id} not found")
                
                # Default benchmark types
                if not benchmark_types:
                    benchmark_types = ["performance", "load", "scalability", "efficiency"]
                
                # Create staging environment for benchmarking
                staging_env = await staging_service.create_staging_environment(
                    job_id=job_id,
                    environment_type="benchmarking",
                    resource_quota={"cpu": 8, "memory": "16Gi", "storage": "50Gi"},
                    ttl_hours=3
                )
                
                # Run benchmark suite
                benchmark_results = await self._execute_benchmark_suite(
                    job, upgrade_run, staging_env, benchmark_types
                )
                
                # Compare with baseline if provided
                if baseline_job_id:
                    baseline_comparison = await self._compare_with_baseline(
                        benchmark_results, baseline_job_id
                    )
                    benchmark_results["baseline_comparison"] = baseline_comparison
                
                # Detect performance regressions
                regression_analysis = await self._analyze_performance_regression(
                    benchmark_results, baseline_job_id
                )
                benchmark_results["regression_analysis"] = regression_analysis
                
                # Store benchmark results
                await self._store_benchmark_results(db, job_id, benchmark_results)
                
                # Generate performance report
                performance_report = await self._generate_performance_report(
                    job_id, benchmark_results
                )
                
                # Cleanup staging environment
                await staging_service.cleanup_environment(staging_env["environment_id"])
                
                result = {
                    "job_id": job_id,
                    "upgrade_run_id": upgrade_run_id,
                    "benchmark_results": benchmark_results,
                    "performance_report": performance_report,
                    "overall_score": benchmark_results.get("overall_performance_score", 0),
                    "regression_detected": regression_analysis.get("regression_detected", False),
                    "benchmark_timestamp": datetime.now().isoformat()
                }
                
                logger.info(f"✅ Benchmark completed: {result['overall_score']:.2f} score")
                return result
                
        except Exception as e:
            logger.error(f"❌ Performance benchmark failed: {str(e)}")
            raise
    
    async def _execute_benchmark_suite(
        self,
        job: Job,
        upgrade_run: UpgradeRun,
        staging_env: Dict[str, Any],
        benchmark_types: List[str]
    ) -> Dict[str, Any]:
        """Execute comprehensive benchmark test suite"""
        
        results = {
            "job_id": str(job.id),
            "timestamp": datetime.now().isoformat(),
            "benchmarks": {}
        }
        
        for benchmark_type in benchmark_types:
            logger.info(f"🔧 Running {benchmark_type} benchmark")
            
            if benchmark_type == "performance":
                results["benchmarks"]["performance"] = await self._run_performance_benchmark(
                    job, upgrade_run, staging_env
                )
            elif benchmark_type == "load":
                results["benchmarks"]["load"] = await self._run_load_benchmark(
                    job, upgrade_run, staging_env
                )
            elif benchmark_type == "scalability":
                results["benchmarks"]["scalability"] = await self._run_scalability_benchmark(
                    job, upgrade_run, staging_env
                )
            elif benchmark_type == "efficiency":
                results["benchmarks"]["efficiency"] = await self._run_efficiency_benchmark(
                    job, upgrade_run, staging_env
                )
        
        # Calculate overall performance score
        results["overall_performance_score"] = self._calculate_overall_score(
            results["benchmarks"]
        )
        
        return results
    
    async def _run_performance_benchmark(
        self,
        job: Job,
        upgrade_run: UpgradeRun,
        staging_env: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run basic performance benchmark"""
        
        start_time = time.time()
        
        # Execute transformed code with monitoring
        execution_result = await self._execute_with_monitoring(
            upgrade_run.transformed_code or "",
            staging_env,
            job.current_version,
            job.target_version
        )
        
        execution_time = int((time.time() - start_time) * 1000)
        
        return {
            "execution_time_ms": execution_time,
            "memory_peak_mb": execution_result.get("memory_peak_mb", 0),
            "cpu_avg_utilization": execution_result.get("cpu_avg", 0),
            "data_processed_gb": execution_result.get("data_processed_gb", 0),
            "throughput_records_per_sec": execution_result.get("throughput", 0),
            "cost_estimate_usd": execution_result.get("cost_usd", 0),
            "performance_score": self._calculate_performance_score(execution_result)
        }
    
    async def _run_load_benchmark(
        self,
        job: Job,
        upgrade_run: UpgradeRun,
        staging_env: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run load testing benchmark"""
        
        load_results = []
        data_sizes = [1, 5, 10, 25, 50]  # GB
        
        for data_size in data_sizes:
            logger.info(f"📊 Testing with {data_size}GB dataset")
            
            start_time = time.time()
            
            # Simulate load test with different data sizes
            load_result = await self._simulate_load_test(
                upgrade_run.transformed_code or "",
                staging_env,
                data_size
            )
            
            execution_time = time.time() - start_time
            
            load_results.append({
                "data_size_gb": data_size,
                "execution_time_sec": execution_time,
                "throughput_gb_per_sec": data_size / execution_time if execution_time > 0 else 0,
                "memory_usage_mb": load_result.get("memory_mb", 0),
                "cpu_utilization": load_result.get("cpu_percent", 0)
            })
        
        return {
            "load_test_results": load_results,
            "max_throughput": max(r["throughput_gb_per_sec"] for r in load_results),
            "avg_cpu_utilization": sum(r["cpu_utilization"] for r in load_results) / len(load_results),
            "scalability_score": self._calculate_scalability_score(load_results)
        }
    
    async def _run_scalability_benchmark(
        self,
        job: Job,
        upgrade_run: UpgradeRun,
        staging_env: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run scalability benchmark with different cluster sizes"""
        
        scalability_results = []
        worker_counts = [2, 4, 8, 16]
        
        for worker_count in worker_counts:
            logger.info(f"⚖️ Testing with {worker_count} workers")
            
            # Simulate scaling test
            scale_result = await self._simulate_scaling_test(
                upgrade_run.transformed_code or "",
                staging_env,
                worker_count
            )
            
            scalability_results.append({
                "worker_count": worker_count,
                "execution_time_sec": scale_result.get("execution_time", 0),
                "efficiency_ratio": scale_result.get("efficiency", 0),
                "cost_per_worker": scale_result.get("cost_per_worker", 0)
            })
        
        return {
            "scalability_results": scalability_results,
            "optimal_worker_count": self._find_optimal_worker_count(scalability_results),
            "linear_scalability_score": self._calculate_linear_scalability(scalability_results)
        }
    
    async def _run_efficiency_benchmark(
        self,
        job: Job,
        upgrade_run: UpgradeRun,
        staging_env: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run resource efficiency benchmark"""
        
        efficiency_metrics = await self._measure_resource_efficiency(
            upgrade_run.transformed_code or "",
            staging_env
        )
        
        return {
            "cpu_efficiency": efficiency_metrics.get("cpu_efficiency", 0),
            "memory_efficiency": efficiency_metrics.get("memory_efficiency", 0),
            "storage_efficiency": efficiency_metrics.get("storage_efficiency", 0),
            "network_efficiency": efficiency_metrics.get("network_efficiency", 0),
            "overall_efficiency_score": self._calculate_efficiency_score(efficiency_metrics),
            "recommendations": self._generate_efficiency_recommendations(efficiency_metrics)
        }
    
    async def _analyze_performance_regression(
        self,
        current_results: Dict[str, Any],
        baseline_job_id: Optional[str]
    ) -> Dict[str, Any]:
        """Analyze performance regression against baseline"""
        
        regression_analysis = {
            "regression_detected": False,
            "performance_changes": {},
            "severity": "none",
            "alerts": []
        }
        
        if not baseline_job_id:
            return regression_analysis
        
        try:
            # Get baseline results
            baseline_results = await self._get_baseline_performance(baseline_job_id)
            
            if not baseline_results:
                regression_analysis["alerts"].append("No baseline results found for comparison")
                return regression_analysis
            
            # Compare key performance metrics
            current_perf = current_results.get("benchmarks", {}).get("performance", {})
            baseline_perf = baseline_results.get("benchmarks", {}).get("performance", {})
            
            if baseline_perf:
                # Execution time regression
                time_change = self._calculate_percentage_change(
                    current_perf.get("execution_time_ms", 0),
                    baseline_perf.get("execution_time_ms", 1)
                )
                
                # Memory usage regression
                memory_change = self._calculate_percentage_change(
                    current_perf.get("memory_peak_mb", 0),
                    baseline_perf.get("memory_peak_mb", 1)
                )
                
                # Throughput regression
                throughput_change = self._calculate_percentage_change(
                    current_perf.get("throughput_records_per_sec", 0),
                    baseline_perf.get("throughput_records_per_sec", 1)
                )
                
                regression_analysis["performance_changes"] = {
                    "execution_time_change_percent": time_change,
                    "memory_change_percent": memory_change,
                    "throughput_change_percent": throughput_change
                }
                
                # Detect regressions based on thresholds
                if time_change > (self.regression_threshold * 100):
                    regression_analysis["regression_detected"] = True
                    regression_analysis["alerts"].append(
                        f"Execution time increased by {time_change:.1f}%"
                    )
                
                if memory_change > (self.regression_threshold * 100):
                    regression_analysis["regression_detected"] = True
                    regression_analysis["alerts"].append(
                        f"Memory usage increased by {memory_change:.1f}%"
                    )
                
                if throughput_change < -(self.regression_threshold * 100):
                    regression_analysis["regression_detected"] = True
                    regression_analysis["alerts"].append(
                        f"Throughput decreased by {abs(throughput_change):.1f}%"
                    )
                
                # Determine severity
                if regression_analysis["regression_detected"]:
                    max_degradation = max(time_change, memory_change, abs(throughput_change))
                    if max_degradation > 50:
                        regression_analysis["severity"] = "critical"
                    elif max_degradation > 25:
                        regression_analysis["severity"] = "high"
                    else:
                        regression_analysis["severity"] = "medium"
            
            return regression_analysis
            
        except Exception as e:
            logger.error(f"❌ Regression analysis failed: {str(e)}")
            regression_analysis["alerts"].append(f"Regression analysis failed: {str(e)}")
            return regression_analysis
    
    def _calculate_percentage_change(self, current: float, baseline: float) -> float:
        """Calculate percentage change between current and baseline values"""
        if baseline == 0:
            return 0.0
        return ((current - baseline) / baseline) * 100
    
    def _calculate_performance_score(self, execution_result: Dict[str, Any]) -> float:
        """Calculate overall performance score (0-100)"""
        
        # Weighted scoring based on key metrics
        execution_score = min(100, max(0, 100 - (execution_result.get("execution_time_ms", 0) / 1000)))
        memory_score = min(100, max(0, 100 - (execution_result.get("memory_peak_mb", 0) / 100)))
        cpu_score = min(100, max(0, 100 - execution_result.get("cpu_avg", 0)))
        throughput_score = min(100, execution_result.get("throughput", 0))
        
        # Weighted average
        return (execution_score * 0.3 + memory_score * 0.25 + 
                cpu_score * 0.25 + throughput_score * 0.2)
    
    def _calculate_overall_score(self, benchmarks: Dict[str, Any]) -> float:
        """Calculate overall benchmark score across all test types"""
        
        scores = []
        
        if "performance" in benchmarks:
            scores.append(benchmarks["performance"].get("performance_score", 0))
        
        if "load" in benchmarks:
            scores.append(benchmarks["load"].get("scalability_score", 0))
        
        if "scalability" in benchmarks:
            scores.append(benchmarks["scalability"].get("linear_scalability_score", 0))
        
        if "efficiency" in benchmarks:
            scores.append(benchmarks["efficiency"].get("overall_efficiency_score", 0))
        
        return sum(scores) / len(scores) if scores else 0
    
    async def _execute_with_monitoring(
        self,
        code: str,
        staging_env: Dict[str, Any],
        current_version: str,
        target_version: str
    ) -> Dict[str, Any]:
        """Execute code with performance monitoring"""
        
        # Simulate execution with monitoring
        # In real implementation, this would execute in Dataproc cluster
        await asyncio.sleep(2)  # Simulate execution time
        
        return {
            "memory_peak_mb": 512.5,
            "cpu_avg": 65.3,
            "data_processed_gb": 10.5,
            "throughput": 1500,
            "cost_usd": 2.35
        }
    
    async def _simulate_load_test(
        self,
        code: str,
        staging_env: Dict[str, Any],
        data_size_gb: int
    ) -> Dict[str, Any]:
        """Simulate load test execution"""
        
        await asyncio.sleep(1)  # Simulate execution
        
        return {
            "memory_mb": data_size_gb * 50,  # Simulated memory usage
            "cpu_percent": min(100, data_size_gb * 2),  # Simulated CPU usage
        }
    
    async def _simulate_scaling_test(
        self,
        code: str,
        staging_env: Dict[str, Any],
        worker_count: int
    ) -> Dict[str, Any]:
        """Simulate scaling test execution"""
        
        await asyncio.sleep(0.5)  # Simulate execution
        
        # Simulate scaling efficiency
        base_time = 120  # seconds
        scaling_efficiency = 0.8  # 80% scaling efficiency
        
        return {
            "execution_time": base_time / (worker_count * scaling_efficiency),
            "efficiency": scaling_efficiency,
            "cost_per_worker": 0.5
        }
    
    async def _measure_resource_efficiency(
        self,
        code: str,
        staging_env: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Measure resource efficiency metrics"""
        
        await asyncio.sleep(1)  # Simulate monitoring
        
        return {
            "cpu_efficiency": 0.75,
            "memory_efficiency": 0.82,
            "storage_efficiency": 0.68,
            "network_efficiency": 0.71
        }
    
    def _calculate_scalability_score(self, load_results: List[Dict[str, Any]]) -> float:
        """Calculate scalability score based on load test results"""
        
        if not load_results:
            return 0
        
        # Check if throughput scales linearly with data size
        throughputs = [r["throughput_gb_per_sec"] for r in load_results]
        
        # Calculate coefficient of variation (lower is better for scalability)
        if len(throughputs) > 1:
            mean_throughput = sum(throughputs) / len(throughputs)
            variance = sum((t - mean_throughput) ** 2 for t in throughputs) / len(throughputs)
            cv = (variance ** 0.5) / mean_throughput if mean_throughput > 0 else 1
            
            return max(0, 100 - (cv * 100))
        
        return 50  # Default score for single data point
    
    def _find_optimal_worker_count(self, scalability_results: List[Dict[str, Any]]) -> int:
        """Find optimal worker count based on efficiency and cost"""
        
        if not scalability_results:
            return 4  # Default
        
        # Find point with best efficiency/cost ratio
        best_ratio = 0
        optimal_count = 4
        
        for result in scalability_results:
            efficiency = result.get("efficiency_ratio", 0)
            cost_per_worker = result.get("cost_per_worker", 1)
            
            ratio = efficiency / cost_per_worker if cost_per_worker > 0 else 0
            
            if ratio > best_ratio:
                best_ratio = ratio
                optimal_count = result["worker_count"]
        
        return optimal_count
    
    def _calculate_linear_scalability(self, scalability_results: List[Dict[str, Any]]) -> float:
        """Calculate linear scalability score"""
        
        if len(scalability_results) < 2:
            return 50
        
        # Measure how close to linear scaling the performance is
        worker_counts = [r["worker_count"] for r in scalability_results]
        execution_times = [r["execution_time_sec"] for r in scalability_results]
        
        # Perfect linear scaling: time inversely proportional to workers
        expected_times = [execution_times[0] * worker_counts[0] / wc for wc in worker_counts]
        
        # Calculate deviation from ideal linear scaling
        deviations = [abs(actual - expected) / expected for actual, expected in zip(execution_times, expected_times)]
        avg_deviation = sum(deviations) / len(deviations)
        
        return max(0, 100 - (avg_deviation * 100))
    
    def _calculate_efficiency_score(self, efficiency_metrics: Dict[str, Any]) -> float:
        """Calculate overall efficiency score"""
        
        cpu_eff = efficiency_metrics.get("cpu_efficiency", 0)
        memory_eff = efficiency_metrics.get("memory_efficiency", 0)
        storage_eff = efficiency_metrics.get("storage_efficiency", 0)
        network_eff = efficiency_metrics.get("network_efficiency", 0)
        
        return (cpu_eff + memory_eff + storage_eff + network_eff) / 4 * 100
    
    def _generate_efficiency_recommendations(self, efficiency_metrics: Dict[str, Any]) -> List[str]:
        """Generate efficiency improvement recommendations"""
        
        recommendations = []
        
        if efficiency_metrics.get("cpu_efficiency", 1) < 0.7:
            recommendations.append("Consider CPU optimization - low utilization detected")
        
        if efficiency_metrics.get("memory_efficiency", 1) < 0.7:
            recommendations.append("Memory usage can be optimized - consider caching strategies")
        
        if efficiency_metrics.get("storage_efficiency", 1) < 0.7:
            recommendations.append("Storage I/O optimization recommended")
        
        if efficiency_metrics.get("network_efficiency", 1) < 0.7:
            recommendations.append("Network optimization needed - consider data locality")
        
        if not recommendations:
            recommendations.append("Resource utilization is well optimized")
        
        return recommendations
    
    async def _get_job_details(self, db: AsyncSession, job_id: str) -> Optional[Job]:
        """Get job details from database"""
        result = await db.execute(select(Job).where(Job.id == job_id))
        return result.scalar_one_or_none()
    
    async def _get_upgrade_run_details(self, db: AsyncSession, upgrade_run_id: str) -> Optional[UpgradeRun]:
        """Get upgrade run details from database"""
        result = await db.execute(select(UpgradeRun).where(UpgradeRun.id == upgrade_run_id))
        return result.scalar_one_or_none()
    
    async def _get_baseline_performance(self, baseline_job_id: str) -> Optional[Dict[str, Any]]:
        """Get baseline performance results"""
        # Implementation would fetch from database/cache
        return self.baseline_cache.get(baseline_job_id)
    
    async def _store_benchmark_results(self, db: AsyncSession, job_id: str, results: Dict[str, Any]):
        """Store benchmark results in database"""
        # Implementation would store in database
        logger.info(f"📊 Storing benchmark results for job {job_id}")
    
    async def _generate_performance_report(self, job_id: str, benchmark_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive performance report"""
        
        return {
            "job_id": job_id,
            "executive_summary": "Performance benchmark completed successfully",
            "key_metrics": {
                "overall_score": benchmark_results.get("overall_performance_score", 0),
                "execution_time": benchmark_results.get("benchmarks", {}).get("performance", {}).get("execution_time_ms", 0),
                "cost_estimate": benchmark_results.get("benchmarks", {}).get("performance", {}).get("cost_estimate_usd", 0)
            },
            "recommendations": self._generate_performance_recommendations(benchmark_results),
            "next_steps": [
                "Review performance benchmark results",
                "Address any detected regressions",
                "Consider optimization opportunities",
                "Schedule follow-up benchmarks"
            ],
            "generated_at": datetime.now().isoformat()
        }
    
    def _generate_performance_recommendations(self, benchmark_results: Dict[str, Any]) -> List[str]:
        """Generate performance optimization recommendations"""
        
        recommendations = []
        overall_score = benchmark_results.get("overall_performance_score", 0)
        
        if overall_score < 60:
            recommendations.append("Performance optimization strongly recommended")
        elif overall_score < 80:
            recommendations.append("Some performance improvements possible")
        else:
            recommendations.append("Performance is within acceptable range")
        
        # Add specific recommendations based on benchmark results
        efficiency_benchmarks = benchmark_results.get("benchmarks", {}).get("efficiency", {})
        if efficiency_benchmarks:
            recommendations.extend(
                efficiency_benchmarks.get("recommendations", [])
            )
        
        return recommendations


# Global service instance
performance_benchmarking_service = PerformanceBenchmarkingService()
