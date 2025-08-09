"""Parity validation service for comparing original vs upgraded job outputs"""

from typing import Optional, Dict, Any, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
import asyncio
import json
import uuid
from datetime import datetime
import logging
import pandas as pd
import numpy as np
from dataclasses import dataclass

from app.models.job import UpgradeRun, ParityReport
from app.core.redis import redis_service
from app.services.dataproc_service import DataprocService

logger = logging.getLogger(__name__)

@dataclass
class ValidationResult:
    passed: bool
    score: float
    errors: List[str]
    warnings: List[str]
    details: Dict[str, Any]

@dataclass
class PerformanceMetrics:
    execution_time_ms: float
    memory_usage_mb: float
    cpu_utilization_percent: float
    io_operations: int
    network_bytes: int

class ParityValidationService:
    """Service for validating parity between original and upgraded jobs"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.dataproc_service = DataprocService()
    
    async def create_parity_report(
        self, 
        run_id: str,
        validation_config: Dict[str, Any] = None
    ) -> ParityReport:
        """Create and execute parity validation report"""
        
        # Get upgrade run
        upgrade_run = await self._get_upgrade_run(run_id)
        if not upgrade_run:
            raise ValueError("Upgrade run not found")
        
        # Create parity report
        parity_report = ParityReport(
            run_id=run_id,
            status="PENDING",
            data_validation={},
            performance_validation={},
            failures=[],
            detailed_report={}
        )
        
        self.db.add(parity_report)
        await self.db.commit()
        await self.db.refresh(parity_report)
        
        # Start async validation
        asyncio.create_task(
            self._execute_parity_validation(parity_report.id, validation_config or {})
        )
        
        return parity_report
    
    async def _execute_parity_validation(
        self, 
        report_id: str, 
        config: Dict[str, Any]
    ):
        """Execute parity validation asynchronously"""
        try:
            await self._run_parity_validation_steps(report_id, config)
        except Exception as e:
            logger.error(f"Parity validation failed for report {report_id}: {str(e)}")
            await self._mark_report_failed(report_id, str(e))
    
    async def _run_parity_validation_steps(
        self, 
        report_id: str, 
        config: Dict[str, Any]
    ):
        """Execute all parity validation steps"""
        
        parity_report = await self._get_parity_report(report_id)
        if not parity_report:
            raise ValueError("Parity report not found")
        
        upgrade_run = parity_report.run
        job = upgrade_run.job
        
        # Update status to running
        await self._update_report_status(report_id, "RUNNING")
        
        validation_results = {}
        
        try:
            # Step 1: Data Validation
            logger.info(f"Starting data validation for report {report_id}")
            data_validation = await self._validate_data_parity(
                job, upgrade_run, config.get("data_validation", {})
            )
            validation_results["data_validation"] = data_validation
            
            # Step 2: Performance Validation
            logger.info(f"Starting performance validation for report {report_id}")
            performance_validation = await self._validate_performance_parity(
                job, upgrade_run, config.get("performance_validation", {})
            )
            validation_results["performance_validation"] = performance_validation
            
            # Step 3: Schema Validation
            logger.info(f"Starting schema validation for report {report_id}")
            schema_validation = await self._validate_schema_parity(
                job, upgrade_run, config.get("schema_validation", {})
            )
            validation_results["schema_validation"] = schema_validation
            
            # Step 4: Business Logic Validation
            logger.info(f"Starting business logic validation for report {report_id}")
            business_validation = await self._validate_business_logic_parity(
                job, upgrade_run, config.get("business_validation", {})
            )
            validation_results["business_validation"] = business_validation
            
            # Aggregate results
            overall_result = await self._aggregate_validation_results(validation_results)
            
            # Update report with results
            await self._update_report_with_results(report_id, validation_results, overall_result)
            
            # Generate detailed report
            detailed_report = await self._generate_detailed_report(
                job, upgrade_run, validation_results, overall_result
            )
            
            # Mark as completed
            final_status = "PASSED" if overall_result.passed else "FAILED"
            await self._finalize_report(report_id, final_status, detailed_report)
            
        except Exception as e:
            logger.error(f"Validation step failed: {str(e)}")
            raise
    
    async def _validate_data_parity(
        self, 
        job, 
        upgrade_run: UpgradeRun, 
        config: Dict[str, Any]
    ) -> ValidationResult:
        """Validate data output parity between original and upgraded versions"""
        
        # Mock data validation - would integrate with actual data comparison tools
        await asyncio.sleep(2.0)  # Simulate processing time
        
        # Simulate data comparison results
        row_count_diff = np.random.randint(-100, 100)
        schema_matches = np.random.choice([True, False], p=[0.9, 0.1])
        data_quality_score = np.random.uniform(0.85, 1.0)
        
        errors = []
        warnings = []
        
        if abs(row_count_diff) > config.get("row_count_threshold", 50):
            errors.append(f"Row count difference exceeds threshold: {row_count_diff}")
        
        if not schema_matches:
            errors.append("Schema mismatch detected between original and upgraded outputs")
        
        if data_quality_score < config.get("quality_threshold", 0.9):
            warnings.append(f"Data quality score below threshold: {data_quality_score:.3f}")
        
        passed = len(errors) == 0
        score = data_quality_score if passed else data_quality_score * 0.5
        
        return ValidationResult(
            passed=passed,
            score=score,
            errors=errors,
            warnings=warnings,
            details={
                "row_count_difference": row_count_diff,
                "schema_matches": schema_matches,
                "data_quality_score": data_quality_score,
                "comparison_method": "statistical_sampling",
                "sample_size": config.get("sample_size", 10000)
            }
        )
    
    async def _validate_performance_parity(
        self, 
        job, 
        upgrade_run: UpgradeRun, 
        config: Dict[str, Any]
    ) -> ValidationResult:
        """Validate performance parity between versions"""
        
        await asyncio.sleep(1.5)  # Simulate processing time
        
        # Mock performance metrics
        original_metrics = PerformanceMetrics(
            execution_time_ms=np.random.uniform(30000, 60000),
            memory_usage_mb=np.random.uniform(1000, 2000),
            cpu_utilization_percent=np.random.uniform(60, 80),
            io_operations=np.random.randint(1000, 5000),
            network_bytes=np.random.randint(100000, 500000)
        )
        
        upgraded_metrics = PerformanceMetrics(
            execution_time_ms=original_metrics.execution_time_ms * np.random.uniform(0.8, 1.2),
            memory_usage_mb=original_metrics.memory_usage_mb * np.random.uniform(0.9, 1.1),
            cpu_utilization_percent=original_metrics.cpu_utilization_percent * np.random.uniform(0.85, 1.15),
            io_operations=original_metrics.io_operations * np.random.randint(1, 2),
            network_bytes=original_metrics.network_bytes * np.random.uniform(0.95, 1.05)
        )
        
        # Calculate performance differences
        time_diff_percent = ((upgraded_metrics.execution_time_ms - original_metrics.execution_time_ms) 
                           / original_metrics.execution_time_ms) * 100
        memory_diff_percent = ((upgraded_metrics.memory_usage_mb - original_metrics.memory_usage_mb) 
                             / original_metrics.memory_usage_mb) * 100
        
        errors = []
        warnings = []
        
        time_threshold = config.get("execution_time_threshold_percent", 20)
        if abs(time_diff_percent) > time_threshold:
            errors.append(f"Execution time difference exceeds threshold: {time_diff_percent:.1f}%")
        
        memory_threshold = config.get("memory_threshold_percent", 30)
        if abs(memory_diff_percent) > memory_threshold:
            warnings.append(f"Memory usage difference: {memory_diff_percent:.1f}%")
        
        # Calculate performance score
        performance_score = max(0, 1 - (abs(time_diff_percent) / 100) - (abs(memory_diff_percent) / 200))
        
        return ValidationResult(
            passed=len(errors) == 0,
            score=performance_score,
            errors=errors,
            warnings=warnings,
            details={
                "original_metrics": original_metrics.__dict__,
                "upgraded_metrics": upgraded_metrics.__dict__,
                "execution_time_diff_percent": time_diff_percent,
                "memory_diff_percent": memory_diff_percent,
                "performance_score": performance_score
            }
        )
    
    async def _validate_schema_parity(
        self, 
        job, 
        upgrade_run: UpgradeRun, 
        config: Dict[str, Any]
    ) -> ValidationResult:
        """Validate schema compatibility between versions"""
        
        await asyncio.sleep(1.0)
        
        # Mock schema validation
        schema_compatibility = np.random.choice([True, False], p=[0.95, 0.05])
        column_count_diff = np.random.randint(-2, 3)
        data_type_changes = np.random.randint(0, 3)
        
        errors = []
        warnings = []
        
        if not schema_compatibility:
            errors.append("Schema incompatibility detected")
        
        if abs(column_count_diff) > 0:
            if abs(column_count_diff) > config.get("column_diff_threshold", 1):
                errors.append(f"Column count difference: {column_count_diff}")
            else:
                warnings.append(f"Minor column count difference: {column_count_diff}")
        
        if data_type_changes > 0:
            warnings.append(f"Data type changes detected: {data_type_changes}")
        
        schema_score = 1.0 if schema_compatibility else 0.0
        if warnings:
            schema_score *= 0.9
        
        return ValidationResult(
            passed=len(errors) == 0,
            score=schema_score,
            errors=errors,
            warnings=warnings,
            details={
                "schema_compatible": schema_compatibility,
                "column_count_difference": column_count_diff,
                "data_type_changes": data_type_changes,
                "validation_method": "schema_inference"
            }
        )
    
    async def _validate_business_logic_parity(
        self, 
        job, 
        upgrade_run: UpgradeRun, 
        config: Dict[str, Any]
    ) -> ValidationResult:
        """Validate business logic consistency between versions"""
        
        await asyncio.sleep(2.5)
        
        # Mock business logic validation
        business_rules_passed = np.random.randint(8, 11)
        total_business_rules = 10
        critical_failures = np.random.randint(0, 2)
        
        errors = []
        warnings = []
        
        if critical_failures > 0:
            errors.append(f"Critical business rule failures: {critical_failures}")
        
        failed_rules = total_business_rules - business_rules_passed
        if failed_rules > 0 and critical_failures == 0:
            warnings.append(f"Non-critical business rule failures: {failed_rules}")
        
        business_score = business_rules_passed / total_business_rules
        
        return ValidationResult(
            passed=critical_failures == 0,
            score=business_score,
            errors=errors,
            warnings=warnings,
            details={
                "business_rules_passed": business_rules_passed,
                "total_business_rules": total_business_rules,
                "critical_failures": critical_failures,
                "business_logic_score": business_score,
                "validation_framework": "custom_rules_engine"
            }
        )
    
    async def _aggregate_validation_results(
        self, 
        validation_results: Dict[str, ValidationResult]
    ) -> ValidationResult:
        """Aggregate all validation results into overall result"""
        
        all_errors = []
        all_warnings = []
        scores = []
        all_passed = True
        
        for validation_type, result in validation_results.items():
            all_errors.extend([f"{validation_type}: {error}" for error in result.errors])
            all_warnings.extend([f"{validation_type}: {warning}" for warning in result.warnings])
            scores.append(result.score)
            if not result.passed:
                all_passed = False
        
        # Calculate weighted overall score
        weights = {
            "data_validation": 0.4,
            "performance_validation": 0.2,
            "schema_validation": 0.3,
            "business_validation": 0.1
        }
        
        overall_score = sum(
            validation_results[vtype].score * weights.get(vtype, 0.25)
            for vtype in validation_results.keys()
        )
        
        return ValidationResult(
            passed=all_passed and overall_score >= 0.8,
            score=overall_score,
            errors=all_errors,
            warnings=all_warnings,
            details={
                "individual_scores": {vtype: result.score for vtype, result in validation_results.items()},
                "weighted_score": overall_score,
                "validation_weights": weights
            }
        )
    
    async def _generate_detailed_report(
        self, 
        job, 
        upgrade_run: UpgradeRun, 
        validation_results: Dict[str, ValidationResult],
        overall_result: ValidationResult
    ) -> Dict[str, Any]:
        """Generate detailed parity report"""
        
        return {
            "summary": {
                "job_name": job.name,
                "upgrade_run_id": str(upgrade_run.id),
                "target_version": upgrade_run.target_version,
                "overall_passed": overall_result.passed,
                "overall_score": overall_result.score,
                "validation_timestamp": datetime.now().isoformat()
            },
            "validation_results": {
                vtype: {
                    "passed": result.passed,
                    "score": result.score,
                    "errors": result.errors,
                    "warnings": result.warnings,
                    "details": result.details
                }
                for vtype, result in validation_results.items()
            },
            "recommendations": await self._generate_recommendations(validation_results, overall_result),
            "next_steps": await self._generate_next_steps(overall_result),
            "metadata": {
                "validation_engine_version": "1.0.0",
                "report_format_version": "1.0",
                "generated_by": "parity_validation_service"
            }
        }
    
    async def _generate_recommendations(
        self, 
        validation_results: Dict[str, ValidationResult],
        overall_result: ValidationResult
    ) -> List[Dict[str, Any]]:
        """Generate recommendations based on validation results"""
        
        recommendations = []
        
        # Data validation recommendations
        data_result = validation_results.get("data_validation")
        if data_result and not data_result.passed:
            recommendations.append({
                "category": "data_quality",
                "priority": "high",
                "title": "Address Data Parity Issues",
                "description": "Investigate and resolve data output differences between versions",
                "actions": [
                    "Review data transformation logic changes",
                    "Validate input data consistency",
                    "Check for rounding or precision differences"
                ]
            })
        
        # Performance recommendations
        perf_result = validation_results.get("performance_validation")
        if perf_result and perf_result.score < 0.8:
            recommendations.append({
                "category": "performance",
                "priority": "medium",
                "title": "Optimize Performance",
                "description": "Address performance regressions in the upgraded version",
                "actions": [
                    "Profile memory usage patterns",
                    "Optimize query execution plans",
                    "Consider resource allocation adjustments"
                ]
            })
        
        # Schema recommendations
        schema_result = validation_results.get("schema_validation")
        if schema_result and not schema_result.passed:
            recommendations.append({
                "category": "schema",
                "priority": "high",
                "title": "Resolve Schema Incompatibilities",
                "description": "Fix schema mismatches between original and upgraded outputs",
                "actions": [
                    "Review column additions/removals",
                    "Validate data type changes",
                    "Update downstream consumers if needed"
                ]
            })
        
        return recommendations
    
    async def _generate_next_steps(self, overall_result: ValidationResult) -> List[str]:
        """Generate next steps based on overall validation result"""
        
        if overall_result.passed:
            return [
                "✅ Parity validation passed - ready for production deployment",
                "📋 Schedule deployment window",
                "📢 Notify stakeholders of successful validation",
                "📊 Monitor post-deployment metrics"
            ]
        else:
            return [
                "❌ Parity validation failed - do not deploy to production",
                "🔍 Review validation errors and warnings",
                "🛠️ Address identified issues in the upgraded code",
                "🔄 Re-run parity validation after fixes",
                "📞 Consult with development team if needed"
            ]
    
    async def get_parity_report(self, report_id: str) -> Optional[ParityReport]:
        """Get parity report by ID"""
        return await self._get_parity_report(report_id)
    
    async def get_run_parity_reports(self, run_id: str) -> List[ParityReport]:
        """Get all parity reports for an upgrade run"""
        
        result = await self.db.execute(
            select(ParityReport)
            .where(ParityReport.run_id == run_id)
            .order_by(ParityReport.created_at.desc())
        )
        return list(result.scalars().all())
    
    async def _get_upgrade_run(self, run_id: str) -> Optional[UpgradeRun]:
        """Get upgrade run with job"""
        result = await self.db.execute(
            select(UpgradeRun)
            .options(selectinload(UpgradeRun.job))
            .where(UpgradeRun.id == run_id)
        )
        return result.scalar_one_or_none()
    
    async def _get_parity_report(self, report_id: str) -> Optional[ParityReport]:
        """Get parity report with upgrade run and job"""
        result = await self.db.execute(
            select(ParityReport)
            .options(
                selectinload(ParityReport.run).selectinload(UpgradeRun.job)
            )
            .where(ParityReport.id == report_id)
        )
        return result.scalar_one_or_none()
    
    async def _update_report_status(self, report_id: str, status: str):
        """Update parity report status"""
        await self.db.execute(
            update(ParityReport)
            .where(ParityReport.id == report_id)
            .values(status=status, updated_at=datetime.now())
        )
        await self.db.commit()
    
    async def _update_report_with_results(
        self, 
        report_id: str, 
        validation_results: Dict[str, ValidationResult],
        overall_result: ValidationResult
    ):
        """Update report with validation results"""
        
        # Convert ValidationResult objects to dictionaries
        data_validation = {}
        performance_validation = {}
        failures = overall_result.errors
        
        if "data_validation" in validation_results:
            data_validation = validation_results["data_validation"].__dict__
        
        if "performance_validation" in validation_results:
            performance_validation = validation_results["performance_validation"].__dict__
        
        await self.db.execute(
            update(ParityReport)
            .where(ParityReport.id == report_id)
            .values(
                data_validation=data_validation,
                performance_validation=performance_validation,
                failures=failures,
                updated_at=datetime.now()
            )
        )
        await self.db.commit()
    
    async def _finalize_report(
        self, 
        report_id: str, 
        status: str, 
        detailed_report: Dict[str, Any]
    ):
        """Finalize parity report with detailed results"""
        
        # Generate report URL (would be actual file storage in production)
        report_url = f"gs://parity-reports/{report_id}/detailed_report.json"
        
        await self.db.execute(
            update(ParityReport)
            .where(ParityReport.id == report_id)
            .values(
                status=status,
                detailed_report=detailed_report,
                report_url=report_url,
                updated_at=datetime.now()
            )
        )
        await self.db.commit()
    
    async def _mark_report_failed(self, report_id: str, error_message: str):
        """Mark parity report as failed"""
        await self.db.execute(
            update(ParityReport)
            .where(ParityReport.id == report_id)
            .values(
                status="FAILED",
                failures=[error_message],
                updated_at=datetime.now()
            )
        )
        await self.db.commit()
