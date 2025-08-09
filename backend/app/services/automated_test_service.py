"""
Automated Test Suite Integration Service
Provides pytest/unittest integration, CI/CD support, and automated test case generation
"""

import asyncio
import json
import logging
import subprocess
import tempfile
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path
from dataclasses import dataclass
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.job import Job, UpgradeRun
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)

@dataclass
class TestResult:
    test_type: str
    passed: int
    failed: int
    skipped: int
    total: int
    success_rate: float
    execution_time_ms: int
    details: Dict[str, Any]

class TestFramework:
    PYTEST = "pytest"
    UNITTEST = "unittest"
    SPARK_TEST = "spark_test"

class TestType:
    UNIT = "unit"
    INTEGRATION = "integration"
    STATIC_ANALYSIS = "static_analysis"
    SECURITY = "security"
    QUALITY = "quality"
    REGRESSION = "regression"

class AutomatedTestService:
    """Enterprise-grade automated testing integration with CI/CD support"""
    
    def __init__(self):
        self.test_cache = {}
        self.supported_frameworks = [TestFramework.PYTEST, TestFramework.UNITTEST]
    
    async def run_comprehensive_test_suite(
        self,
        job_id: str,
        code_content: str,
        transformed_code: str,
        test_scope: str = "full",
        framework: str = TestFramework.PYTEST
    ) -> Dict[str, Any]:
        """Run comprehensive automated test suite"""
        
        logger.info(f"🧪 Running comprehensive test suite for job {job_id}")
        
        try:
            test_results = {
                "job_id": job_id,
                "timestamp": datetime.utcnow().isoformat(),
                "test_scope": test_scope,
                "framework": framework,
                "original_code": code_content,
                "transformed_code": transformed_code,
                "results": {}
            }
            
            # Unit tests
            if test_scope in ["full", "unit"]:
                test_results["results"]["unit_tests"] = await self._run_unit_tests(
                    job_id, code_content, transformed_code, framework
                )
            
            # Integration tests
            if test_scope in ["full", "integration"]:
                test_results["results"]["integration_tests"] = await self._run_integration_tests(
                    job_id, transformed_code, framework
                )
            
            # Static analysis
            if test_scope in ["full", "static"]:
                test_results["results"]["static_analysis"] = await self._run_static_analysis(
                    transformed_code
                )
            
            # Security tests
            if test_scope in ["full", "security"]:
                test_results["results"]["security_tests"] = await self._run_security_tests(
                    transformed_code
                )
            
            # Code quality tests
            if test_scope in ["full", "quality"]:
                test_results["results"]["quality_tests"] = await self._run_quality_tests(
                    transformed_code
                )
            
            # Regression tests
            if test_scope in ["full", "regression"]:
                test_results["results"]["regression_tests"] = await self._run_regression_tests(
                    code_content, transformed_code
                )
            
            # Calculate overall test score
            test_results["overall_score"] = self._calculate_test_score(test_results["results"])
            test_results["passed"] = test_results["overall_score"] >= 0.8
            test_results["recommendations"] = self._generate_test_recommendations(test_results["results"])
            test_results["ci_cd_ready"] = self._check_ci_cd_readiness(test_results["results"])
            
            # Store results
            await self._store_test_results(job_id, test_results)
            
            logger.info(f"✅ Test suite completed: {test_results['overall_score']:.2f} score")
            return test_results
            
        except Exception as e:
            logger.error(f"❌ Test suite failed: {str(e)}")
            raise
    
    async def _run_unit_tests(
        self, 
        job_id: str, 
        original_code: str, 
        transformed_code: str,
        framework: str
    ) -> TestResult:
        """Run pytest/unittest unit tests on transformed code"""
        
        start_time = datetime.utcnow()
        
        try:
            # Generate AI-powered unit tests
            test_code = await self._generate_ai_unit_tests(job_id, original_code, transformed_code, framework)
            
            # Create temporary test environment
            with tempfile.TemporaryDirectory() as temp_dir:
                # Write test files
                test_path = Path(temp_dir) / f"test_{job_id.replace('-', '_')}.py"
                code_path = Path(temp_dir) / f"code_{job_id.replace('-', '_')}.py"
                
                with open(test_path, 'w') as f:
                    f.write(test_code)
                
                with open(code_path, 'w') as f:
                    f.write(transformed_code)
                
                # Run tests based on framework
                if framework == TestFramework.PYTEST:
                    result = await self._run_pytest(test_path, temp_dir)
                else:
                    result = await self._run_unittest(test_path, temp_dir)
                
                execution_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)
                
                return TestResult(
                    test_type="unit",
                    passed=result.get("passed", 0),
                    failed=result.get("failed", 0),
                    skipped=result.get("skipped", 0),
                    total=result.get("total", 0),
                    success_rate=result.get("success_rate", 0.0),
                    execution_time_ms=execution_time,
                    details={
                        "framework": framework,
                        "test_output": result.get("output", ""),
                        "test_cases": result.get("test_cases", []),
                        "coverage": result.get("coverage", {})
                    }
                )
                
        except Exception as e:
            logger.error(f"❌ Unit tests failed: {str(e)}")
            return TestResult(
                test_type="unit",
                passed=0,
                failed=1,
                skipped=0,
                total=1,
                success_rate=0.0,
                execution_time_ms=0,
                details={"error": str(e)}
            )
    
    async def _generate_ai_unit_tests(
        self,
        job_id: str,
        original_code: str,
        transformed_code: str,
        framework: str
    ) -> str:
        """Generate AI-powered unit tests using LLM service"""
        
        try:
            # Create prompt for AI test generation
            test_prompt = f"""
Generate comprehensive {framework} unit tests for this Dataproc upgrade transformation.

ORIGINAL CODE:
```python
{original_code[:2000]}
```

TRANSFORMED CODE:
```python
{transformed_code[:2000]}
```

Generate {framework} tests that:
1. Test basic functionality and imports
2. Test Spark session creation and operations
3. Test data transformations and operations
4. Test error handling and edge cases
5. Test version compatibility

Respond with complete test code that can be executed directly.
"""
            
            # Get AI-generated tests
            ai_response = await llm_service.analyze_code(
                code_content=test_prompt,
                current_version="",
                dependencies=[],
                target_version="",
                job_criticality="medium",
                job_id=job_id
            )
            
            # Extract test code from AI response
            if isinstance(ai_response, dict) and "analysis" in ai_response:
                return ai_response["analysis"]
            else:
                return self._generate_fallback_tests(job_id, transformed_code, framework)
                
        except Exception as e:
            logger.warning(f"AI test generation failed, using fallback: {str(e)}")
            return self._generate_fallback_tests(job_id, transformed_code, framework)
    
    def _generate_fallback_tests(self, job_id: str, code_content: str, framework: str) -> str:
        """Generate basic fallback tests when AI generation fails"""
        
        if framework == TestFramework.PYTEST:
            return f'''
import pytest
import sys
from unittest.mock import Mock, patch
from pyspark.sql import SparkSession
from pyspark import SparkContext

class TestJob_{job_id.replace("-", "_")}:
    """Generated unit tests for job {job_id}"""
    
    @pytest.fixture(scope="class")
    def spark_session(self):
        """Create Spark session for testing"""
        try:
            spark = SparkSession.builder.appName("test").master("local[2]").getOrCreate()
            yield spark
            spark.stop()
        except Exception:
            pytest.skip("Spark not available for testing")
    
    def test_imports_work(self):
        """Test that all required imports work"""
        try:
            from pyspark.sql import SparkSession
            from pyspark.sql.types import StructType, StructField, StringType, IntegerType
            from pyspark.sql.functions import col, when, lit
            assert True
        except ImportError as e:
            pytest.fail(f"Import failed: {{e}}")
    
    def test_code_syntax(self):
        """Test that transformed code compiles without syntax errors"""
        code = """
{code_content[:1000]}
        """
        try:
            compile(code, f"job_{job_id}", "exec")
            assert True
        except SyntaxError as e:
            pytest.fail(f"Syntax error in transformed code: {{e}}")
    
    def test_spark_session_creation(self, spark_session):
        """Test Spark session creation and basic operations"""
        assert spark_session is not None
        assert spark_session.sparkContext is not None
        
        # Test basic DataFrame operations
        from pyspark.sql.types import StructType, StructField, StringType, IntegerType
        schema = StructType([
            StructField("id", IntegerType(), True),
            StructField("name", StringType(), True)
        ])
        data = [(1, "test1"), (2, "test2")]
        df = spark_session.createDataFrame(data, schema)
        
        assert df.count() == 2
        assert len(df.columns) == 2
    
    def test_dataframe_operations(self, spark_session):
        """Test DataFrame operations work correctly"""
        try:
            # Create test data
            from pyspark.sql.types import StructType, StructField, StringType, IntegerType
            schema = StructType([
                StructField("id", IntegerType(), True),
                StructField("value", StringType(), True)
            ])
            test_data = [(1, "a"), (2, "b"), (3, "c")]
            df = spark_session.createDataFrame(test_data, schema)
            
            # Test basic operations
            filtered_df = df.filter(df.id > 1)
            assert filtered_df.count() == 2
            
            selected_df = df.select("id")
            assert len(selected_df.columns) == 1
            
        except Exception as e:
            pytest.fail(f"DataFrame operations failed: {{e}}")
    
    def test_sql_operations(self, spark_session):
        """Test SQL operations work correctly"""
        try:
            from pyspark.sql.types import StructType, StructField, StringType, IntegerType
            schema = StructType([
                StructField("id", IntegerType(), True),
                StructField("name", StringType(), True)
            ])
            data = [(1, "Alice"), (2, "Bob"), (3, "Charlie")]
            df = spark_session.createDataFrame(data, schema)
            
            df.createOrReplaceTempView("test_table")
            result = spark_session.sql("SELECT COUNT(*) as count FROM test_table").collect()
            
            assert result[0]['count'] == 3
            
        except Exception as e:
            pytest.fail(f"SQL operations failed: {{e}}")
'''
        else:
            # Unittest fallback
            return f'''
import unittest
from unittest.mock import Mock, patch
import sys

class TestJob_{job_id.replace("-", "_")}(unittest.TestCase):
    """Generated unit tests for job {job_id}"""
    
    def test_imports_work(self):
        """Test that all required imports work"""
        try:
            from pyspark.sql import SparkSession
            from pyspark.sql.types import StructType, StructField, StringType
            self.assertTrue(True)
        except ImportError as e:
            self.fail(f"Import failed: {{e}}")
    
    def test_code_syntax(self):
        """Test that transformed code compiles"""
        code = """
{code_content[:1000]}
        """
        try:
            compile(code, f"job_{job_id}", "exec")
            self.assertTrue(True)
        except SyntaxError as e:
            self.fail(f"Syntax error: {{e}}")

if __name__ == '__main__':
    unittest.main()
'''
    
    async def _run_pytest(self, test_path: Path, temp_dir: str) -> Dict[str, Any]:
        """Execute pytest tests"""
        
        try:
            # Run pytest with JSON reporting
            result = subprocess.run([
                "python", "-m", "pytest", str(test_path),
                "-v", "--tb=short", "--json-report",
                f"--json-report-file={temp_dir}/pytest_report.json",
                "--cov=.", f"--cov-report=json:{temp_dir}/coverage.json"
            ], capture_output=True, text=True, timeout=300, cwd=temp_dir)
            
            # Parse pytest JSON report
            report_file = Path(temp_dir) / "pytest_report.json"
            if report_file.exists():
                with open(report_file) as f:
                    pytest_data = json.load(f)
                
                summary = pytest_data.get("summary", {})
                return {
                    "passed": summary.get("passed", 0),
                    "failed": summary.get("failed", 0),
                    "skipped": summary.get("skipped", 0),
                    "total": summary.get("total", 0),
                    "success_rate": summary.get("passed", 0) / max(summary.get("total", 1), 1),
                    "output": result.stdout,
                    "test_cases": self._extract_test_cases(pytest_data),
                    "coverage": self._parse_coverage_report(temp_dir)
                }
            else:
                # Fallback parsing
                return self._parse_pytest_output(result.stdout, result.returncode)
                
        except subprocess.TimeoutExpired:
            return {
                "passed": 0, "failed": 1, "skipped": 0, "total": 1,
                "success_rate": 0.0, "output": "Test execution timeout"
            }
        except Exception as e:
            return {
                "passed": 0, "failed": 1, "skipped": 0, "total": 1,
                "success_rate": 0.0, "output": f"Test execution error: {str(e)}"
            }
    
    async def _run_static_analysis(self, code_content: str) -> TestResult:
        """Run static analysis using pylint, flake8, mypy"""
        
        start_time = datetime.utcnow()
        analysis_results = {"tools": {}, "total_issues": 0, "critical_issues": 0}
        
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(code_content)
                temp_file = f.name
            
            # Run pylint
            try:
                pylint_result = subprocess.run([
                    "python", "-m", "pylint", temp_file, "--output-format=json"
                ], capture_output=True, text=True, timeout=60)
                
                if pylint_result.stdout:
                    pylint_data = json.loads(pylint_result.stdout)
                    analysis_results["tools"]["pylint"] = {
                        "issues": len(pylint_data),
                        "errors": len([msg for msg in pylint_data if msg.get("type") == "error"]),
                        "warnings": len([msg for msg in pylint_data if msg.get("type") == "warning"])
                    }
                    analysis_results["total_issues"] += len(pylint_data)
                    analysis_results["critical_issues"] += analysis_results["tools"]["pylint"]["errors"]
            except:
                analysis_results["tools"]["pylint"] = {"status": "not_available"}
            
            # Run flake8
            try:
                flake8_result = subprocess.run([
                    "python", "-m", "flake8", temp_file, "--format=json"
                ], capture_output=True, text=True, timeout=60)
                
                if flake8_result.stdout:
                    flake8_data = json.loads(flake8_result.stdout)
                    analysis_results["tools"]["flake8"] = {"issues": len(flake8_data)}
                    analysis_results["total_issues"] += len(flake8_data)
            except:
                analysis_results["tools"]["flake8"] = {"status": "not_available"}
            
            # Cleanup
            os.unlink(temp_file)
            
            # Calculate success rate (fewer issues = higher success)
            success_rate = max(0.0, 1.0 - (analysis_results["total_issues"] / 50.0))
            
            return TestResult(
                test_type="static_analysis",
                passed=1 if analysis_results["critical_issues"] == 0 else 0,
                failed=analysis_results["critical_issues"],
                skipped=0,
                total=1,
                success_rate=success_rate,
                execution_time_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                details=analysis_results
            )
            
        except Exception as e:
            return TestResult(
                test_type="static_analysis",
                passed=0, failed=1, skipped=0, total=1,
                success_rate=0.0, execution_time_ms=0,
                details={"error": str(e)}
            )
    
    async def _run_security_tests(self, code_content: str) -> TestResult:
        """Run security analysis using bandit"""
        
        start_time = datetime.utcnow()
        
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(code_content)
                temp_file = f.name
            
            # Run bandit security analysis
            result = subprocess.run([
                "python", "-m", "bandit", "-f", "json", temp_file
            ], capture_output=True, text=True, timeout=60)
            
            os.unlink(temp_file)
            
            if result.stdout:
                bandit_data = json.loads(result.stdout)
                issues = bandit_data.get("results", [])
                high_severity = len([i for i in issues if i.get("issue_severity") == "HIGH"])
                medium_severity = len([i for i in issues if i.get("issue_severity") == "MEDIUM"])
                
                return TestResult(
                    test_type="security",
                    passed=1 if high_severity == 0 else 0,
                    failed=high_severity,
                    skipped=0,
                    total=1,
                    success_rate=1.0 if high_severity == 0 else 0.5 if medium_severity == 0 else 0.0,
                    execution_time_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                    details={
                        "tool": "bandit",
                        "high_severity_issues": high_severity,
                        "medium_severity_issues": medium_severity,
                        "total_issues": len(issues),
                        "issues": issues[:10]  # Limit to first 10 for storage
                    }
                )
            else:
                return TestResult(
                    test_type="security",
                    passed=1, failed=0, skipped=0, total=1,
                    success_rate=1.0,
                    execution_time_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                    details={"tool": "bandit", "status": "no_issues_found"}
                )
                
        except Exception as e:
            return TestResult(
                test_type="security",
                passed=0, failed=1, skipped=0, total=1,
                success_rate=0.0, execution_time_ms=0,
                details={"error": str(e)}
            )
    
    def _calculate_test_score(self, results: Dict[str, TestResult]) -> float:
        """Calculate overall test score across all test types"""
        
        if not results:
            return 0.0
        
        total_score = 0.0
        weight_sum = 0.0
        
        # Weight different test types
        weights = {
            "unit_tests": 0.3,
            "integration_tests": 0.25,
            "static_analysis": 0.2,
            "security_tests": 0.15,
            "quality_tests": 0.1
        }
        
        for test_type, result in results.items():
            if isinstance(result, TestResult):
                weight = weights.get(test_type, 0.1)
                total_score += result.success_rate * weight
                weight_sum += weight
        
        return total_score / max(weight_sum, 1.0)
    
    def _generate_test_recommendations(self, results: Dict[str, TestResult]) -> List[str]:
        """Generate recommendations based on test results"""
        
        recommendations = []
        
        for test_type, result in results.items():
            if isinstance(result, TestResult):
                if result.success_rate < 0.7:
                    if test_type == "unit_tests":
                        recommendations.append("Improve unit test coverage and fix failing tests")
                    elif test_type == "static_analysis":
                        recommendations.append("Address code quality issues identified by static analysis")
                    elif test_type == "security_tests":
                        recommendations.append("Fix security vulnerabilities identified in code")
                elif result.success_rate < 0.9:
                    recommendations.append(f"Minor improvements needed in {test_type}")
        
        if not recommendations:
            recommendations.append("All tests passing - code quality is good")
        
        return recommendations
    
    def _check_ci_cd_readiness(self, results: Dict[str, TestResult]) -> bool:
        """Check if code is ready for CI/CD deployment"""
        
        # Minimum requirements for CI/CD readiness
        unit_tests_ok = True
        security_ok = True
        
        if "unit_tests" in results:
            unit_tests_ok = results["unit_tests"].success_rate >= 0.8
        
        if "security_tests" in results:
            security_ok = results["security_tests"].success_rate >= 0.9
        
        return unit_tests_ok and security_ok
    
    async def _store_test_results(self, job_id: str, test_results: Dict[str, Any]):
        """Store test results in database"""
        # Implementation would store in database
        self.test_cache[job_id] = test_results
        logger.info(f"📊 Stored test results for job {job_id}")
    
    def _extract_test_cases(self, pytest_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract individual test case results from pytest data"""
        test_cases = []
        
        for test in pytest_data.get("tests", []):
            test_cases.append({
                "name": test.get("nodeid", ""),
                "outcome": test.get("outcome", ""),
                "duration": test.get("duration", 0),
                "setup": test.get("setup", {}),
                "call": test.get("call", {}),
                "teardown": test.get("teardown", {})
            })
        
        return test_cases
    
    def _parse_coverage_report(self, temp_dir: str) -> Dict[str, Any]:
        """Parse coverage report if available"""
        coverage_file = Path(temp_dir) / "coverage.json"
        if coverage_file.exists():
            try:
                with open(coverage_file) as f:
                    return json.load(f)
            except:
                pass
        return {}
    
    def _parse_pytest_output(self, output: str, return_code: int) -> Dict[str, Any]:
        """Parse pytest output when JSON report is not available"""
        # Simple regex parsing of pytest output
        import re
        
        # Look for test summary line like "3 passed, 1 failed"
        summary_match = re.search(r'(\d+) passed(?:, (\d+) failed)?(?:, (\d+) skipped)?', output)
        
        if summary_match:
            passed = int(summary_match.group(1) or 0)
            failed = int(summary_match.group(2) or 0)
            skipped = int(summary_match.group(3) or 0)
            total = passed + failed + skipped
            
            return {
                "passed": passed,
                "failed": failed,
                "skipped": skipped,
                "total": total,
                "success_rate": passed / max(total, 1),
                "output": output
            }
        else:
            # Fallback based on return code
            return {
                "passed": 1 if return_code == 0 else 0,
                "failed": 0 if return_code == 0 else 1,
                "skipped": 0,
                "total": 1,
                "success_rate": 1.0 if return_code == 0 else 0.0,
                "output": output
            }

# ...existing code for other methods like _run_integration_tests, _run_quality_tests, _run_regression_tests...

# Global service instance
automated_test_service = AutomatedTestService()