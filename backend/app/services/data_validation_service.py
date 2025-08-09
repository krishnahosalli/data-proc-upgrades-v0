"""Data validation service for comparing original vs upgraded job outputs"""

from typing import Optional, Dict, Any, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
import asyncio
import json
import uuid
from datetime import datetime, timedelta
import logging
import pandas as pd
import numpy as np
from dataclasses import dataclass
import hashlib
import tempfile
import os
from pathlib import Path

from app.models.job import UpgradeRun, Job
from app.core.redis import redis_service
from app.services.dataproc_service import DataprocService
from app.services.scm_service import SCMService

logger = logging.getLogger(__name__)

@dataclass
class DataValidationResult:
    passed: bool
    score: float
    errors: List[str]
    warnings: List[str]
    details: Dict[str, Any]
    execution_time_seconds: float

@dataclass
class SchemaValidationResult:
    schema_compatible: bool
    column_differences: List[Dict[str, Any]]
    type_differences: List[Dict[str, Any]]
    missing_columns: List[str]
    extra_columns: List[str]
    compatibility_score: float

@dataclass
class BusinessRuleResult:
    rule_name: str
    passed: bool
    expected_value: Any
    actual_value: Any
    error_message: Optional[str]
    severity: str  # critical, warning, info

class DataValidationService:
    """Service for comprehensive data validation between original and upgraded jobs"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.dataproc_service = DataprocService()
        self.scm_service = SCMService()
    
    async def run_comprehensive_validation(
        self, 
        job: Job,
        upgrade_run: UpgradeRun,
        validation_config: Dict[str, Any]
    ) -> Dict[str, DataValidationResult]:
        """Run all data validation mechanisms"""
        
        validation_results = {}
        
        try:
            # 1. Test Data Validation
            logger.info(f"Starting test data validation for job {job.name}")
            test_data_result = await self._run_test_data_validation(
                job, upgrade_run, validation_config.get("test_data", {})
            )
            validation_results["test_data"] = test_data_result
            
            # 2. Historical Data Replay
            logger.info(f"Starting historical data replay for job {job.name}")
            historical_result = await self._run_historical_data_replay(
                job, upgrade_run, validation_config.get("historical_replay", {})
            )
            validation_results["historical_replay"] = historical_result
            
            # 3. Schema Validation
            logger.info(f"Starting schema validation for job {job.name}")
            schema_result = await self._run_schema_validation(
                job, upgrade_run, validation_config.get("schema", {})
            )
            validation_results["schema"] = schema_result
            
            # 4. Business Rule Validation
            logger.info(f"Starting business rule validation for job {job.name}")
            business_result = await self._run_business_rule_validation(
                job, upgrade_run, validation_config.get("business_rules", {})
            )
            validation_results["business_rules"] = business_result
            
            # 5. Performance Comparison
            logger.info(f"Starting performance comparison for job {job.name}")
            performance_result = await self._run_performance_comparison(
                job, upgrade_run, validation_config.get("performance", {})
            )
            validation_results["performance"] = performance_result
            
        except Exception as e:
            logger.error(f"Data validation failed: {str(e)}")
            raise
        
        return validation_results
    
    async def _run_test_data_validation(
        self, 
        job: Job, 
        upgrade_run: UpgradeRun, 
        config: Dict[str, Any]
    ) -> DataValidationResult:
        """Run validation using predefined test datasets"""
        
        start_time = datetime.now()
        errors = []
        warnings = []
        details = {}
        
        try:
            # Get test datasets for this job
            test_datasets = await self._get_test_datasets(job, config)
            
            if not test_datasets:
                warnings.append("No test datasets found for validation")
                return DataValidationResult(
                    passed=True,
                    score=0.5,
                    errors=errors,
                    warnings=warnings,
                    details={"test_datasets": 0},
                    execution_time_seconds=0.1
                )
            
            validation_results = []
            
            for dataset in test_datasets:
                logger.info(f"Running test dataset: {dataset['name']}")
                
                # Run original code
                original_output = await self._execute_job_with_data(
                    job, upgrade_run.original_code, dataset, "original"
                )
                
                # Run upgraded code
                upgraded_output = await self._execute_job_with_data(
                    job, upgrade_run.upgraded_code, dataset, "upgraded"
                )
                
                # Compare outputs
                comparison_result = await self._compare_data_outputs(
                    original_output, upgraded_output, dataset, config
                )
                
                validation_results.append({
                    "dataset": dataset['name'],
                    "comparison": comparison_result
                })
                
                if not comparison_result["passed"]:
                    errors.extend([f"Dataset {dataset['name']}: {error}" for error in comparison_result["errors"]])
                
                if comparison_result["warnings"]:
                    warnings.extend([f"Dataset {dataset['name']}: {warning}" for warning in comparison_result["warnings"]])
            
            # Calculate overall score
            passed_datasets = sum(1 for result in validation_results if result["comparison"]["passed"])
            overall_score = passed_datasets / len(validation_results) if validation_results else 0
            
            details = {
                "total_datasets": len(test_datasets),
                "passed_datasets": passed_datasets,
                "failed_datasets": len(validation_results) - passed_datasets,
                "validation_results": validation_results,
                "data_comparison_method": "row_by_row_hash_comparison"
            }
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return DataValidationResult(
                passed=len(errors) == 0,
                score=overall_score,
                errors=errors,
                warnings=warnings,
                details=details,
                execution_time_seconds=execution_time
            )
            
        except Exception as e:
            logger.error(f"Test data validation failed: {str(e)}")
            errors.append(f"Test data validation error: {str(e)}")
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return DataValidationResult(
                passed=False,
                score=0.0,
                errors=errors,
                warnings=warnings,
                details={"error": str(e)},
                execution_time_seconds=execution_time
            )
    
    async def _run_historical_data_replay(
        self, 
        job: Job, 
        upgrade_run: UpgradeRun, 
        config: Dict[str, Any]
    ) -> DataValidationResult:
        """Run validation using historical production data"""
        
        start_time = datetime.now()
        errors = []
        warnings = []
        details = {}
        
        try:
            # Get historical data samples
            days_back = config.get("days_back", 7)
            sample_size = config.get("sample_size", 5)
            
            historical_samples = await self._get_historical_data_samples(
                job, days_back, sample_size
            )
            
            if not historical_samples:
                warnings.append("No historical data samples found")
                return DataValidationResult(
                    passed=True,
                    score=0.5,
                    errors=errors,
                    warnings=warnings,
                    details={"historical_samples": 0},
                    execution_time_seconds=0.1
                )
            
            replay_results = []
            
            for sample in historical_samples:
                logger.info(f"Replaying historical data from {sample['date']}")
                
                # Run original code with historical input
                original_output = await self._execute_job_with_historical_data(
                    job, upgrade_run.original_code, sample, "original"
                )
                
                # Run upgraded code with same historical input
                upgraded_output = await self._execute_job_with_historical_data(
                    job, upgrade_run.upgraded_code, sample, "upgraded"
                )
                
                # Compare outputs
                comparison_result = await self._compare_historical_outputs(
                    original_output, upgraded_output, sample, config
                )
                
                replay_results.append({
                    "date": sample['date'],
                    "input_size": sample.get('input_size', 'unknown'),
                    "comparison": comparison_result
                })
                
                if not comparison_result["passed"]:
                    errors.extend([f"Historical {sample['date']}: {error}" for error in comparison_result["errors"]])
                
                if comparison_result["warnings"]:
                    warnings.extend([f"Historical {sample['date']}: {warning}" for warning in comparison_result["warnings"]])
            
            # Calculate overall score
            passed_replays = sum(1 for result in replay_results if result["comparison"]["passed"])
            overall_score = passed_replays / len(replay_results) if replay_results else 0
            
            details = {
                "total_samples": len(historical_samples),
                "passed_samples": passed_replays,
                "failed_samples": len(replay_results) - passed_replays,
                "replay_results": replay_results,
                "days_back": days_back,
                "validation_method": "historical_data_replay"
            }
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return DataValidationResult(
                passed=len(errors) == 0,
                score=overall_score,
                errors=errors,
                warnings=warnings,
                details=details,
                execution_time_seconds=execution_time
            )
            
        except Exception as e:
            logger.error(f"Historical data replay failed: {str(e)}")
            errors.append(f"Historical replay error: {str(e)}")
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return DataValidationResult(
                passed=False,
                score=0.0,
                errors=errors,
                warnings=warnings,
                details={"error": str(e)},
                execution_time_seconds=execution_time
            )
    
    async def _run_schema_validation(
        self, 
        job: Job, 
        upgrade_run: UpgradeRun, 
        config: Dict[str, Any]
    ) -> DataValidationResult:
        """Validate output schema compatibility"""
        
        start_time = datetime.now()
        errors = []
        warnings = []
        
        try:
            # Get sample outputs from both versions
            original_schema = await self._extract_output_schema(
                job, upgrade_run.original_code, "original"
            )
            
            upgraded_schema = await self._extract_output_schema(
                job, upgrade_run.upgraded_code, "upgraded"
            )
            
            # Compare schemas
            schema_comparison = await self._compare_schemas(
                original_schema, upgraded_schema, config
            )
            
            # Check for breaking changes
            if not schema_comparison.schema_compatible:
                errors.append("Schema incompatibility detected between versions")
            
            if schema_comparison.missing_columns:
                errors.extend([f"Missing column: {col}" for col in schema_comparison.missing_columns])
            
            if schema_comparison.type_differences:
                for diff in schema_comparison.type_differences:
                    if diff.get("severity") == "error":
                        errors.append(f"Type mismatch in column {diff['column']}: {diff['original_type']} -> {diff['upgraded_type']}")
                    else:
                        warnings.append(f"Type change in column {diff['column']}: {diff['original_type']} -> {diff['upgraded_type']}")
            
            if schema_comparison.extra_columns:
                warnings.extend([f"New column added: {col}" for col in schema_comparison.extra_columns])
            
            details = {
                "original_schema": original_schema,
                "upgraded_schema": upgraded_schema,
                "schema_comparison": schema_comparison.__dict__,
                "compatibility_score": schema_comparison.compatibility_score
            }
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return DataValidationResult(
                passed=len(errors) == 0,
                score=schema_comparison.compatibility_score,
                errors=errors,
                warnings=warnings,
                details=details,
                execution_time_seconds=execution_time
            )
            
        except Exception as e:
            logger.error(f"Schema validation failed: {str(e)}")
            errors.append(f"Schema validation error: {str(e)}")
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return DataValidationResult(
                passed=False,
                score=0.0,
                errors=errors,
                warnings=warnings,
                details={"error": str(e)},
                execution_time_seconds=execution_time
            )
    
    async def _run_business_rule_validation(
        self, 
        job: Job, 
        upgrade_run: UpgradeRun, 
        config: Dict[str, Any]
    ) -> DataValidationResult:
        """Validate business rules and logic consistency"""
        
        start_time = datetime.now()
        errors = []
        warnings = []
        
        try:
            # Get business rules for this job
            business_rules = await self._get_business_rules(job, config)
            
            if not business_rules:
                warnings.append("No business rules defined for validation")
                return DataValidationResult(
                    passed=True,
                    score=0.5,
                    errors=errors,
                    warnings=warnings,
                    details={"business_rules": 0},
                    execution_time_seconds=0.1
                )
            
            # Run sample data through both versions
            sample_data = await self._get_business_rule_test_data(job, config)
            
            original_output = await self._execute_job_with_data(
                job, upgrade_run.original_code, sample_data, "original"
            )
            
            upgraded_output = await self._execute_job_with_data(
                job, upgrade_run.upgraded_code, sample_data, "upgraded"
            )
            
            # Validate each business rule
            rule_results = []
            
            for rule in business_rules:
                logger.info(f"Validating business rule: {rule['name']}")
                
                rule_result = await self._validate_business_rule(
                    rule, original_output, upgraded_output, sample_data
                )
                
                rule_results.append(rule_result)
                
                if not rule_result.passed:
                    if rule_result.severity == "critical":
                        errors.append(f"Critical business rule failed: {rule_result.rule_name} - {rule_result.error_message}")
                    else:
                        warnings.append(f"Business rule warning: {rule_result.rule_name} - {rule_result.error_message}")
            
            # Calculate overall score
            passed_rules = sum(1 for result in rule_results if result.passed)
            critical_failures = sum(1 for result in rule_results if not result.passed and result.severity == "critical")
            
            overall_score = passed_rules / len(rule_results) if rule_results else 0
            
            # Critical failures result in overall failure
            overall_passed = critical_failures == 0
            
            details = {
                "total_rules": len(business_rules),
                "passed_rules": passed_rules,
                "failed_rules": len(rule_results) - passed_rules,
                "critical_failures": critical_failures,
                "rule_results": [result.__dict__ for result in rule_results],
                "business_logic_score": overall_score
            }
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return DataValidationResult(
                passed=overall_passed,
                score=overall_score,
                errors=errors,
                warnings=warnings,
                details=details,
                execution_time_seconds=execution_time
            )
            
        except Exception as e:
            logger.error(f"Business rule validation failed: {str(e)}")
            errors.append(f"Business rule validation error: {str(e)}")
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return DataValidationResult(
                passed=False,
                score=0.0,
                errors=errors,
                warnings=warnings,
                details={"error": str(e)},
                execution_time_seconds=execution_time
            )
    
    async def _run_performance_comparison(
        self, 
        job: Job, 
        upgrade_run: UpgradeRun, 
        config: Dict[str, Any]
    ) -> DataValidationResult:
        """Compare performance between original and upgraded versions"""
        
        start_time = datetime.now()
        errors = []
        warnings = []
        
        try:
            # Get performance test data
            perf_test_data = await self._get_performance_test_data(job, config)
            
            # Run performance tests
            original_metrics = await self._measure_job_performance(
                job, upgrade_run.original_code, perf_test_data, "original"
            )
            
            upgraded_metrics = await self._measure_job_performance(
                job, upgrade_run.upgraded_code, perf_test_data, "upgraded"
            )
            
            # Compare performance metrics
            performance_comparison = await self._compare_performance_metrics(
                original_metrics, upgraded_metrics, config
            )
            
            # Check for performance regressions
            execution_time_threshold = config.get("execution_time_threshold_percent", 20)
            memory_threshold = config.get("memory_threshold_percent", 30)
            
            time_diff_percent = performance_comparison.get("execution_time_diff_percent", 0)
            memory_diff_percent = performance_comparison.get("memory_diff_percent", 0)
            
            if abs(time_diff_percent) > execution_time_threshold:
                if time_diff_percent > 0:
                    errors.append(f"Execution time regression: {time_diff_percent:.1f}% slower")
                else:
                    warnings.append(f"Execution time improvement: {abs(time_diff_percent):.1f}% faster")
            
            if abs(memory_diff_percent) > memory_threshold:
                if memory_diff_percent > 0:
                    warnings.append(f"Memory usage increase: {memory_diff_percent:.1f}%")
                else:
                    warnings.append(f"Memory usage decrease: {abs(memory_diff_percent):.1f}%")
            
            # Calculate performance score
            performance_score = max(0, 1 - (abs(time_diff_percent) / 100) - (abs(memory_diff_percent) / 200))
            
            details = {
                "original_metrics": original_metrics,
                "upgraded_metrics": upgraded_metrics,
                "performance_comparison": performance_comparison,
                "performance_score": performance_score,
                "thresholds": {
                    "execution_time_threshold_percent": execution_time_threshold,
                    "memory_threshold_percent": memory_threshold
                }
            }
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return DataValidationResult(
                passed=len(errors) == 0,
                score=performance_score,
                errors=errors,
                warnings=warnings,
                details=details,
                execution_time_seconds=execution_time
            )
            
        except Exception as e:
            logger.error(f"Performance comparison failed: {str(e)}")
            errors.append(f"Performance comparison error: {str(e)}")
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return DataValidationResult(
                passed=False,
                score=0.0,
                errors=errors,
                warnings=warnings,
                details={"error": str(e)},
                execution_time_seconds=execution_time
            )
    
    async def _get_test_datasets(self, job: Job, config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get predefined test datasets for the job"""
        
        # Mock implementation - would integrate with test data management system
        test_datasets = [
            {
                "name": "small_dataset",
                "description": "Small test dataset with 1000 rows",
                "input_path": f"gs://test-data/{job.name}/small_dataset.parquet",
                "expected_output_path": f"gs://test-data/{job.name}/small_dataset_expected.parquet",
                "size": "1000 rows"
            },
            {
                "name": "medium_dataset", 
                "description": "Medium test dataset with 10000 rows",
                "input_path": f"gs://test-data/{job.name}/medium_dataset.parquet",
                "expected_output_path": f"gs://test-data/{job.name}/medium_dataset_expected.parquet",
                "size": "10000 rows"
            },
            {
                "name": "edge_cases",
                "description": "Dataset with edge cases and null values",
                "input_path": f"gs://test-data/{job.name}/edge_cases.parquet",
                "expected_output_path": f"gs://test-data/{job.name}/edge_cases_expected.parquet",
                "size": "500 rows"
            }
        ]
        
        return test_datasets
    
    async def _get_historical_data_samples(
        self, 
        job: Job, 
        days_back: int, 
        sample_size: int
    ) -> List[Dict[str, Any]]:
        """Get historical data samples for replay testing"""
        
        # Mock implementation - would query actual historical data
        historical_samples = []
        
        for i in range(sample_size):
            date = datetime.now() - timedelta(days=days_back - i)
            historical_samples.append({
                "date": date.strftime("%Y-%m-%d"),
                "input_path": f"gs://historical-data/{job.name}/{date.strftime('%Y/%m/%d')}/input.parquet",
                "expected_output_path": f"gs://historical-data/{job.name}/{date.strftime('%Y/%m/%d')}/output.parquet",
                "input_size": f"{np.random.randint(1000, 50000)} rows"
            })
        
        return historical_samples
    
    async def _execute_job_with_data(
        self, 
        job: Job, 
        code: str, 
        dataset: Dict[str, Any], 
        version: str
    ) -> Dict[str, Any]:
        """Execute job code with specific dataset"""
        
        # Mock implementation - would actually execute the job
        await asyncio.sleep(1.0)  # Simulate execution time
        
        # Generate mock output data
        num_rows = np.random.randint(800, 1200)
        mock_output = {
            "output_path": f"gs://temp-outputs/{job.name}/{version}/{uuid.uuid4()}.parquet",
            "row_count": num_rows,
            "columns": ["id", "category", "value", "processed_at"],
            "data_hash": hashlib.md5(f"{version}_{dataset.get('name', 'unknown')}_{num_rows}".encode()).hexdigest(),
            "execution_time_ms": np.random.randint(5000, 15000),
            "memory_usage_mb": np.random.randint(500, 1500)
        }
        
        return mock_output
    
    async def _execute_job_with_historical_data(
        self, 
        job: Job, 
        code: str, 
        sample: Dict[str, Any], 
        version: str
    ) -> Dict[str, Any]:
        """Execute job code with historical data sample"""
        
        # Mock implementation
        await asyncio.sleep(1.5)  # Simulate execution time
        
        # Generate mock output based on historical sample
        base_rows = int(sample.get('input_size', '1000').split()[0])
        output_rows = int(base_rows * np.random.uniform(0.8, 1.2))
        
        mock_output = {
            "output_path": f"gs://temp-outputs/{job.name}/{version}/historical_{sample['date']}.parquet",
            "row_count": output_rows,
            "columns": ["id", "category", "value", "processed_at"],
            "data_hash": hashlib.md5(f"{version}_{sample['date']}_{output_rows}".encode()).hexdigest(),
            "execution_time_ms": np.random.randint(8000, 20000),
            "memory_usage_mb": np.random.randint(800, 2000)
        }
        
        return mock_output
    
    async def _compare_data_outputs(
        self, 
        original_output: Dict[str, Any], 
        upgraded_output: Dict[str, Any], 
        dataset: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Compare outputs from original and upgraded versions"""
        
        errors = []
        warnings = []
        
        # Compare row counts
        row_count_threshold = config.get("row_count_threshold", 50)
        row_diff = abs(original_output["row_count"] - upgraded_output["row_count"])
        
        if row_diff > row_count_threshold:
            errors.append(f"Row count difference exceeds threshold: {row_diff} rows")
        elif row_diff > 0:
            warnings.append(f"Minor row count difference: {row_diff} rows")
        
        # Compare data hashes (simplified comparison)
        if original_output["data_hash"] != upgraded_output["data_hash"]:
            # In real implementation, would do detailed row-by-row comparison
            warnings.append("Data content differences detected")
        
        # Compare schemas
        if original_output["columns"] != upgraded_output["columns"]:
            errors.append("Column schema mismatch")
        
        passed = len(errors) == 0
        score = 1.0 if passed else 0.5 if len(warnings) > 0 else 0.0
        
        return {
            "passed": passed,
            "score": score,
            "errors": errors,
            "warnings": warnings,
            "row_count_diff": row_diff,
            "data_hash_match": original_output["data_hash"] == upgraded_output["data_hash"],
            "schema_match": original_output["columns"] == upgraded_output["columns"]
        }
    
    async def _compare_historical_outputs(
        self, 
        original_output: Dict[str, Any], 
        upgraded_output: Dict[str, Any], 
        sample: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Compare historical replay outputs"""
        
        # Similar to _compare_data_outputs but with historical context
        return await self._compare_data_outputs(original_output, upgraded_output, sample, config)
    
    async def _extract_output_schema(
        self, 
        job: Job, 
        code: str, 
        version: str
    ) -> Dict[str, Any]:
        """Extract output schema from job execution"""
        
        # Mock implementation - would analyze actual output schema
        mock_schema = {
            "columns": [
                {"name": "id", "type": "string", "nullable": False},
                {"name": "category", "type": "string", "nullable": True},
                {"name": "value", "type": "double", "nullable": True},
                {"name": "processed_at", "type": "timestamp", "nullable": False}
            ],
            "partition_columns": [],
            "format": "parquet"
        }
        
        # Add some variation for upgraded version
        if version == "upgraded":
            # Simulate potential schema changes
            if np.random.random() < 0.1:  # 10% chance of schema change
                mock_schema["columns"].append({
                    "name": "upgrade_flag", 
                    "type": "boolean", 
                    "nullable": True
                })
        
        return mock_schema
    
    async def _compare_schemas(
        self, 
        original_schema: Dict[str, Any], 
        upgraded_schema: Dict[str, Any],
        config: Dict[str, Any]
    ) -> SchemaValidationResult:
        """Compare schemas between versions"""
        
        original_columns = {col["name"]: col for col in original_schema["columns"]}
        upgraded_columns = {col["name"]: col for col in upgraded_schema["columns"]}
        
        # Find differences
        missing_columns = [name for name in original_columns if name not in upgraded_columns]
        extra_columns = [name for name in upgraded_columns if name not in original_columns]
        
        column_differences = []
        type_differences = []
        
        for col_name in original_columns:
            if col_name in upgraded_columns:
                orig_col = original_columns[col_name]
                upg_col = upgraded_columns[col_name]
                
                if orig_col["type"] != upg_col["type"]:
                    severity = "error" if self._is_breaking_type_change(orig_col["type"], upg_col["type"]) else "warning"
                    type_differences.append({
                        "column": col_name,
                        "original_type": orig_col["type"],
                        "upgraded_type": upg_col["type"],
                        "severity": severity
                    })
                
                if orig_col["nullable"] != upg_col["nullable"]:
                    column_differences.append({
                        "column": col_name,
                        "property": "nullable",
                        "original_value": orig_col["nullable"],
                        "upgraded_value": upg_col["nullable"]
                    })
        
        # Calculate compatibility score
        total_columns = len(original_columns)
        breaking_changes = len(missing_columns) + len([diff for diff in type_differences if diff["severity"] == "error"])
        compatibility_score = max(0, 1 - (breaking_changes / total_columns)) if total_columns > 0 else 1.0
        
        schema_compatible = len(missing_columns) == 0 and breaking_changes == 0
        
        return SchemaValidationResult(
            schema_compatible=schema_compatible,
            column_differences=column_differences,
            type_differences=type_differences,
            missing_columns=missing_columns,
            extra_columns=extra_columns,
            compatibility_score=compatibility_score
        )
    
    def _is_breaking_type_change(self, original_type: str, upgraded_type: str) -> bool:
        """Determine if a type change is breaking"""
        
        # Define breaking type changes
        breaking_changes = {
            ("string", "int"): True,
            ("string", "double"): True,
            ("int", "string"): False,  # Usually safe
            ("double", "string"): False,  # Usually safe
            ("int", "double"): False,  # Safe widening
            ("double", "int"): True,  # Potential data loss
        }
        
        return breaking_changes.get((original_type, upgraded_type), False)
    
    async def _get_business_rules(self, job: Job, config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get business rules for validation"""
        
        # Mock business rules - would be loaded from configuration
        business_rules = [
            {
                "name": "total_count_consistency",
                "description": "Total record count should be consistent",
                "type": "aggregation",
                "rule": "sum(count) should be equal between versions",
                "severity": "critical"
            },
            {
                "name": "category_distribution",
                "description": "Category distribution should remain similar",
                "type": "distribution",
                "rule": "category percentages should not vary by more than 5%",
                "severity": "warning"
            },
            {
                "name": "value_ranges",
                "description": "Value ranges should be within expected bounds",
                "type": "range_check",
                "rule": "min/max values should be within 10% of original",
                "severity": "critical"
            },
            {
                "name": "null_value_handling",
                "description": "Null value handling should be consistent",
                "type": "null_check",
                "rule": "null percentages should not increase by more than 2%",
                "severity": "warning"
            }
        ]
        
        return business_rules
    
    async def _get_business_rule_test_data(self, job: Job, config: Dict[str, Any]) -> Dict[str, Any]:
        """Get test data for business rule validation"""
        
        return {
            "name": "business_rule_test_data",
            "input_path": f"gs://test-data/{job.name}/business_rules.parquet",
            "size": "5000 rows"
        }
    
    async def _validate_business_rule(
        self, 
        rule: Dict[str, Any], 
        original_output: Dict[str, Any], 
        upgraded_output: Dict[str, Any],
        test_data: Dict[str, Any]
    ) -> BusinessRuleResult:
        """Validate a specific business rule"""
        
        rule_name = rule["name"]
        rule_type = rule["type"]
        severity = rule["severity"]
        
        # Mock validation based on rule type
        if rule_type == "aggregation":
            # Check total counts
            original_count = original_output["row_count"]
            upgraded_count = upgraded_output["row_count"]
            
            if original_count == upgraded_count:
                return BusinessRuleResult(
                    rule_name=rule_name,
                    passed=True,
                    expected_value=original_count,
                    actual_value=upgraded_count,
                    error_message=None,
                    severity=severity
                )
            else:
                return BusinessRuleResult(
                    rule_name=rule_name,
                    passed=False,
                    expected_value=original_count,
                    actual_value=upgraded_count,
                    error_message=f"Count mismatch: expected {original_count}, got {upgraded_count}",
                    severity=severity
                )
        
        elif rule_type == "distribution":
            # Mock distribution check
            passed = np.random.random() > 0.1  # 90% pass rate
            return BusinessRuleResult(
                rule_name=rule_name,
                passed=passed,
                expected_value="similar distribution",
                actual_value="distribution checked",
                error_message=None if passed else "Distribution variance exceeds threshold",
                severity=severity
            )
        
        elif rule_type == "range_check":
            # Mock range check
            passed = np.random.random() > 0.05  # 95% pass rate
            return BusinessRuleResult(
                rule_name=rule_name,
                passed=passed,
                expected_value="values within range",
                actual_value="range validated",
                error_message=None if passed else "Values outside expected range",
                severity=severity
            )
        
        elif rule_type == "null_check":
            # Mock null check
            passed = np.random.random() > 0.15  # 85% pass rate
            return BusinessRuleResult(
                rule_name=rule_name,
                passed=passed,
                expected_value="consistent null handling",
                actual_value="null handling checked",
                error_message=None if passed else "Null value percentage increased",
                severity=severity
            )
        
        else:
            return BusinessRuleResult(
                rule_name=rule_name,
                passed=False,
                expected_value="unknown",
                actual_value="unknown",
                error_message=f"Unknown rule type: {rule_type}",
                severity=severity
            )
    
    async def _get_performance_test_data(self, job: Job, config: Dict[str, Any]) -> Dict[str, Any]:
        """Get data for performance testing"""
        
        return {
            "name": "performance_test_data",
            "input_path": f"gs://test-data/{job.name}/performance.parquet",
            "size": "50000 rows"
        }
    
    async def _measure_job_performance(
        self, 
        job: Job, 
        code: str, 
        test_data: Dict[str, Any], 
        version: str
    ) -> Dict[str, Any]:
        """Measure job performance metrics"""
        
        # Mock performance measurement
        await asyncio.sleep(2.0)  # Simulate execution
        
        base_time = 30000  # 30 seconds base
        base_memory = 1500  # 1.5GB base
        
        # Add some variation
        time_variation = np.random.uniform(0.8, 1.2)
        memory_variation = np.random.uniform(0.9, 1.1)
        
        if version == "upgraded":
            # Simulate potential performance changes
            time_variation *= np.random.uniform(0.9, 1.1)  # Could be faster or slower
            memory_variation *= np.random.uniform(0.95, 1.05)  # Usually similar memory
        
        return {
            "execution_time_ms": int(base_time * time_variation),
            "memory_usage_mb": int(base_memory * memory_variation),
            "cpu_utilization_percent": np.random.uniform(60, 85),
            "io_operations": np.random.randint(1000, 5000),
            "network_bytes": np.random.randint(100000, 500000),
            "version": version
        }
    
    async def _compare_performance_metrics(
        self, 
        original_metrics: Dict[str, Any], 
        upgraded_metrics: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Compare performance metrics between versions"""
        
        # Calculate percentage differences
        time_diff_percent = ((upgraded_metrics["execution_time_ms"] - original_metrics["execution_time_ms"]) 
                           / original_metrics["execution_time_ms"]) * 100
        
        memory_diff_percent = ((upgraded_metrics["memory_usage_mb"] - original_metrics["memory_usage_mb"]) 
                             / original_metrics["memory_usage_mb"]) * 100
        
        cpu_diff_percent = ((upgraded_metrics["cpu_utilization_percent"] - original_metrics["cpu_utilization_percent"]) 
                          / original_metrics["cpu_utilization_percent"]) * 100
        
        return {
            "execution_time_diff_percent": round(time_diff_percent, 2),
            "memory_diff_percent": round(memory_diff_percent, 2),
            "cpu_diff_percent": round(cpu_diff_percent, 2),
            "io_operations_diff": upgraded_metrics["io_operations"] - original_metrics["io_operations"],
            "network_bytes_diff": upgraded_metrics["network_bytes"] - original_metrics["network_bytes"],
            "performance_summary": {
                "faster": time_diff_percent < -5,
                "slower": time_diff_percent > 5,
                "memory_efficient": memory_diff_percent < -10,
                "memory_intensive": memory_diff_percent > 10
            }
        }
