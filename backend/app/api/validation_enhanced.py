"""
Enhanced Validation API Endpoints
Integrates performance benchmarking, automated testing, and data lineage validation
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, List, Optional
import logging

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.services.performance_benchmarking_service import performance_benchmarking_service
from app.services.automated_test_service import automated_test_service
from app.services.data_lineage_service import data_lineage_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/validation", tags=["Enhanced Validation"])

@router.post("/comprehensive/{job_id}")
async def run_comprehensive_validation(
    job_id: str,
    validation_config: Dict[str, Any],
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Run comprehensive validation including performance, testing, and lineage"""
    
    try:
        logger.info(f"🚀 Starting comprehensive validation for job {job_id}")
        
        # Extract configuration
        include_performance = validation_config.get("include_performance", True)
        include_testing = validation_config.get("include_testing", True)
        include_lineage = validation_config.get("include_lineage", True)
        test_scope = validation_config.get("test_scope", "full")
        benchmark_types = validation_config.get("benchmark_types", ["performance", "load"])
        
        validation_results = {
            "job_id": job_id,
            "validation_config": validation_config,
            "results": {},
            "overall_score": 0.0,
            "passed": False,
            "timestamp": None
        }
        
        # Run performance benchmarking
        if include_performance:
            background_tasks.add_task(
                _run_performance_validation,
                job_id,
                benchmark_types,
                validation_results
            )
        
        # Run automated testing
        if include_testing:
            background_tasks.add_task(
                _run_automated_testing,
                job_id,
                test_scope,
                validation_results
            )
        
        # Run data lineage validation
        if include_lineage:
            background_tasks.add_task(
                _run_lineage_validation,
                job_id,
                validation_config.get("expected_outputs"),
                validation_results
            )
        
        return {
            "message": "Comprehensive validation started",
            "job_id": job_id,
            "validation_id": f"validation_{job_id}",
            "status": "running",
            "estimated_duration": "10-15 minutes"
        }
        
    except Exception as e:
        logger.error(f"❌ Comprehensive validation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/performance/{job_id}")
async def run_performance_benchmark(
    job_id: str,
    benchmark_config: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Run performance benchmarking for a job"""
    
    try:
        upgrade_run_id = benchmark_config.get("upgrade_run_id")
        benchmark_types = benchmark_config.get("benchmark_types", ["performance"])
        baseline_job_id = benchmark_config.get("baseline_job_id")
        
        if not upgrade_run_id:
            raise HTTPException(status_code=400, detail="upgrade_run_id is required")
        
        # Create service instance with database session
        perf_service = performance_benchmarking_service()
        
        results = await perf_service.run_comprehensive_benchmark(
            job_id=job_id,
            upgrade_run_id=upgrade_run_id,
            benchmark_types=benchmark_types,
            baseline_job_id=baseline_job_id
        )
        
        return {
            "message": "Performance benchmark completed",
            "results": results
        }
        
    except Exception as e:
        logger.error(f"❌ Performance benchmark failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/automated-testing/{job_id}")
async def run_automated_testing(
    job_id: str,
    test_config: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Run automated test suite for a job"""
    
    try:
        code_content = test_config.get("code_content", "")
        transformed_code = test_config.get("transformed_code", "")
        test_scope = test_config.get("test_scope", "full")
        framework = test_config.get("framework", "pytest")
        
        if not transformed_code:
            raise HTTPException(status_code=400, detail="transformed_code is required")
        
        # Create service instance
        test_service = automated_test_service()
        
        results = await test_service.run_comprehensive_test_suite(
            job_id=job_id,
            code_content=code_content,
            transformed_code=transformed_code,
            test_scope=test_scope,
            framework=framework
        )
        
        return {
            "message": "Automated testing completed",
            "results": results
        }
        
    except Exception as e:
        logger.error(f"❌ Automated testing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/data-lineage/{job_id}")
async def validate_data_lineage(
    job_id: str,
    lineage_config: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Validate data lineage for a job"""
    
    try:
        original_code = lineage_config.get("original_code", "")
        transformed_code = lineage_config.get("transformed_code", "")
        expected_outputs = lineage_config.get("expected_outputs")
        
        if not transformed_code:
            raise HTTPException(status_code=400, detail="transformed_code is required")
        
        # Create service instance
        lineage_service = data_lineage_service
        
        results = await lineage_service.validate_data_lineage(
            job_id=job_id,
            original_code=original_code,
            transformed_code=transformed_code,
            expected_outputs=expected_outputs
        )
        
        return {
            "message": "Data lineage validation completed",
            "results": results
        }
        
    except Exception as e:
        logger.error(f"❌ Data lineage validation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/results/{job_id}")
async def get_validation_results(
    job_id: str,
    validation_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get validation results for a job"""
    
    try:
        results = {}
        
        if not validation_type or validation_type == "performance":
            # Get performance results from cache/database
            perf_service = performance_benchmarking_service()
            if hasattr(perf_service, 'baseline_cache'):
                results["performance"] = perf_service.baseline_cache.get(job_id)
        
        if not validation_type or validation_type == "testing":
            # Get testing results from cache/database
            test_service = automated_test_service()
            if hasattr(test_service, 'test_cache'):
                results["testing"] = test_service.test_cache.get(job_id)
        
        if not validation_type or validation_type == "lineage":
            # Get lineage results from cache/database
            if hasattr(data_lineage_service, 'lineage_cache'):
                results["lineage"] = data_lineage_service.lineage_cache.get(job_id)
        
        if not results:
            raise HTTPException(status_code=404, detail="No validation results found")
        
        return {
            "job_id": job_id,
            "validation_results": results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to get validation results: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/quality-gates/{job_id}")
async def evaluate_quality_gates(
    job_id: str,
    quality_config: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Evaluate quality gates based on validation results"""
    
    try:
        # Get all validation results
        validation_results = await get_validation_results(job_id, db=db, current_user=current_user)
        
        # Define quality gate thresholds
        thresholds = quality_config.get("thresholds", {
            "performance_score": 0.7,
            "test_success_rate": 0.8,
            "lineage_score": 0.9,
            "security_score": 0.95
        })
        
        # Evaluate each quality gate
        quality_gates = {
            "performance_gate": False,
            "testing_gate": False,
            "lineage_gate": False,
            "security_gate": False,
            "overall_passed": False,
            "recommendations": []
        }
        
        results = validation_results.get("validation_results", {})
        
        # Performance gate
        if "performance" in results:
            perf_score = results["performance"].get("overall_score", 0)
            quality_gates["performance_gate"] = perf_score >= thresholds["performance_score"]
            if not quality_gates["performance_gate"]:
                quality_gates["recommendations"].append(f"Performance score {perf_score:.2f} below threshold {thresholds['performance_score']}")
        
        # Testing gate
        if "testing" in results:
            test_score = results["testing"].get("overall_score", 0)
            quality_gates["testing_gate"] = test_score >= thresholds["test_success_rate"]
            if not quality_gates["testing_gate"]:
                quality_gates["recommendations"].append(f"Test score {test_score:.2f} below threshold {thresholds['test_success_rate']}")
        
        # Lineage gate
        if "lineage" in results:
            lineage_score = results["lineage"].get("overall_score", 0)
            quality_gates["lineage_gate"] = lineage_score >= thresholds["lineage_score"]
            if not quality_gates["lineage_gate"]:
                quality_gates["recommendations"].append(f"Lineage score {lineage_score:.2f} below threshold {thresholds['lineage_score']}")
        
        # Security gate (from testing results)
        if "testing" in results and "results" in results["testing"]:
            security_results = results["testing"]["results"].get("security_tests")
            if security_results:
                security_score = security_results.success_rate if hasattr(security_results, 'success_rate') else 0
                quality_gates["security_gate"] = security_score >= thresholds["security_score"]
                if not quality_gates["security_gate"]:
                    quality_gates["recommendations"].append(f"Security score {security_score:.2f} below threshold {thresholds['security_score']}")
        
        # Overall gate
        gates_passed = [
            quality_gates["performance_gate"],
            quality_gates["testing_gate"],
            quality_gates["lineage_gate"],
            quality_gates["security_gate"]
        ]
        quality_gates["overall_passed"] = all(gates_passed)
        
        if quality_gates["overall_passed"]:
            quality_gates["recommendations"].append("All quality gates passed - ready for deployment")
        
        return {
            "job_id": job_id,
            "quality_gates": quality_gates,
            "deployment_ready": quality_gates["overall_passed"]
        }
        
    except Exception as e:
        logger.error(f"❌ Quality gate evaluation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Background task functions
async def _run_performance_validation(
    job_id: str,
    benchmark_types: List[str],
    validation_results: Dict[str, Any]
):
    """Background task for performance validation"""
    try:
        perf_service = performance_benchmarking_service()
        # Would need upgrade_run_id from job context
        results = await perf_service.run_comprehensive_benchmark(
            job_id=job_id,
            upgrade_run_id=f"run_{job_id}",
            benchmark_types=benchmark_types
        )
        validation_results["results"]["performance"] = results
        logger.info(f"✅ Performance validation completed for job {job_id}")
    except Exception as e:
        logger.error(f"❌ Performance validation failed for job {job_id}: {str(e)}")
        validation_results["results"]["performance"] = {"error": str(e)}

async def _run_automated_testing(
    job_id: str,
    test_scope: str,
    validation_results: Dict[str, Any]
):
    """Background task for automated testing"""
    try:
        test_service = automated_test_service()
        # Would need actual code content from job context
        results = await test_service.run_comprehensive_test_suite(
            job_id=job_id,
            code_content="# Original code placeholder",
            transformed_code="# Transformed code placeholder",
            test_scope=test_scope
        )
        validation_results["results"]["testing"] = results
        logger.info(f"✅ Automated testing completed for job {job_id}")
    except Exception as e:
        logger.error(f"❌ Automated testing failed for job {job_id}: {str(e)}")
        validation_results["results"]["testing"] = {"error": str(e)}

async def _run_lineage_validation(
    job_id: str,
    expected_outputs: Optional[List[str]],
    validation_results: Dict[str, Any]
):
    """Background task for lineage validation"""
    try:
        lineage_service = data_lineage_service
        # Would need actual code content from job context
        results = await lineage_service.validate_data_lineage(
            job_id=job_id,
            original_code="# Original code placeholder",
            transformed_code="# Transformed code placeholder",
            expected_outputs=expected_outputs
        )
        validation_results["results"]["lineage"] = results
        logger.info(f"✅ Lineage validation completed for job {job_id}")
    except Exception as e:
        logger.error(f"❌ Lineage validation failed for job {job_id}: {str(e)}")
        validation_results["results"]["lineage"] = {"error": str(e)}