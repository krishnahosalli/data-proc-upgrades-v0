"""Validation results analysis and decision making service"""

from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
import asyncio
import json
from datetime import datetime, timedelta
from enum import Enum
import logging

from app.models.job import Job, UpgradeRun, ParityReport
from app.models.user import User
from app.core.redis import redis_service
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

class ValidationDecision(str, Enum):
    AUTO_APPROVE = "auto_approve"
    MANUAL_REVIEW = "manual_review"
    AUTO_REJECT = "auto_reject"
    CONDITIONAL_APPROVE = "conditional_approve"

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ValidationResultsService:
    """Service for analyzing validation results and making deployment decisions"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def analyze_validation_results(
        self, 
        run_id: str, 
        validation_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze validation results and determine next steps"""
        
        upgrade_run = await self._get_upgrade_run(run_id)
        if not upgrade_run:
            raise ValueError("Upgrade run not found")
        
        # Extract validation components
        test_data_results = validation_results.get("test_data_validation", {})
        historical_results = validation_results.get("historical_data_replay", {})
        schema_results = validation_results.get("schema_validation", {})
        business_rules_results = validation_results.get("business_rules_validation", {})
        performance_results = validation_results.get("performance_comparison", {})
        
        # Calculate individual scores
        scores = {
            "test_data_score": self._calculate_test_data_score(test_data_results),
            "historical_data_score": self._calculate_historical_score(historical_results),
            "schema_compatibility_score": self._calculate_schema_score(schema_results),
            "business_rules_score": self._calculate_business_rules_score(business_rules_results),
            "performance_score": self._calculate_performance_score(performance_results)
        }
        
        # Calculate overall validation score
        overall_score = self._calculate_overall_score(scores)
        
        # Assess risk level
        risk_assessment = self._assess_risk_level(
            scores, validation_results, upgrade_run.job
        )
        
        # Determine deployment decision
        deployment_decision = self._determine_deployment_decision(
            overall_score, risk_assessment, upgrade_run.job
        )
        
        # Generate detailed analysis
        analysis = {
            "run_id": run_id,
            "overall_score": overall_score,
            "individual_scores": scores,
            "risk_assessment": risk_assessment,
            "deployment_decision": deployment_decision,
            "validation_summary": self._generate_validation_summary(validation_results),
            "recommendations": self._generate_recommendations(
                scores, risk_assessment, deployment_decision
            ),
            "next_steps": self._determine_next_steps(deployment_decision, risk_assessment),
            "analyzed_at": datetime.now().isoformat(),
            "requires_approval": deployment_decision in [
                ValidationDecision.MANUAL_REVIEW, 
                ValidationDecision.CONDITIONAL_APPROVE
            ]
        }
        
        # Store analysis results
        await self._store_analysis_results(run_id, analysis)
        
        # Trigger appropriate workflow
        await self._trigger_post_validation_workflow(run_id, analysis)
        
        return analysis
    
    def _calculate_test_data_score(self, results: Dict[str, Any]) -> float:
        """Calculate score for test data validation"""
        if not results or not results.get("passed"):
            return 0.0
        
        total_tests = len(results.get("test_results", []))
        if total_tests == 0:
            return 0.0
        
        passed_tests = sum(1 for test in results["test_results"] if test.get("passed", False))
        base_score = (passed_tests / total_tests) * 100
        
        # Adjust for data accuracy
        avg_accuracy = results.get("average_accuracy", 1.0)
        adjusted_score = base_score * avg_accuracy
        
        return min(100.0, adjusted_score)
    
    def _calculate_historical_score(self, results: Dict[str, Any]) -> float:
        """Calculate score for historical data replay"""
        if not results or not results.get("passed"):
            return 0.0
        
        consistency_score = results.get("consistency_score", 0.0) * 100
        data_accuracy = results.get("data_accuracy", 0.0) * 100
        
        # Weight consistency higher than accuracy for historical data
        weighted_score = (consistency_score * 0.7) + (data_accuracy * 0.3)
        
        return min(100.0, weighted_score)
    
    def _calculate_schema_score(self, results: Dict[str, Any]) -> float:
        """Calculate score for schema validation"""
        if not results:
            return 100.0  # No schema changes is good
        
        compatibility_score = results.get("compatibility_score", 1.0) * 100
        
        # Penalize breaking changes heavily
        breaking_changes = results.get("breaking_changes", [])
        if breaking_changes:
            penalty = min(50.0, len(breaking_changes) * 10)
            compatibility_score -= penalty
        
        return max(0.0, compatibility_score)
    
    def _calculate_business_rules_score(self, results: Dict[str, Any]) -> float:
        """Calculate score for business rules validation"""
        if not results:
            return 100.0  # No business rules to validate
        
        rule_results = results.get("rule_results", [])
        if not rule_results:
            return 100.0
        
        total_rules = len(rule_results)
        passed_rules = sum(1 for rule in rule_results if rule.get("passed", False))
        
        base_score = (passed_rules / total_rules) * 100
        
        # Heavily penalize critical rule failures
        critical_failures = [
            rule for rule in rule_results 
            if not rule.get("passed", False) and rule.get("severity") == "critical"
        ]
        
        if critical_failures:
            penalty = len(critical_failures) * 25  # 25 points per critical failure
            base_score -= penalty
        
        return max(0.0, base_score)
    
    def _calculate_performance_score(self, results: Dict[str, Any]) -> float:
        """Calculate score for performance comparison"""
        if not results:
            return 100.0  # No performance data available
        
        metrics = results.get("performance_metrics", {})
        if not metrics:
            return 100.0
        
        # Start with base score
        score = 100.0
        
        # Check execution time regression
        execution_time_change = metrics.get("execution_time_change_percent", 0)
        if execution_time_change > 20:  # More than 20% slower
            score -= min(30, execution_time_change)
        elif execution_time_change < -10:  # More than 10% faster
            score += min(10, abs(execution_time_change) / 2)
        
        # Check memory usage
        memory_change = metrics.get("memory_usage_change_percent", 0)
        if memory_change > 30:  # More than 30% more memory
            score -= min(20, memory_change / 2)
        
        # Check CPU usage
        cpu_change = metrics.get("cpu_usage_change_percent", 0)
        if cpu_change > 25:  # More than 25% more CPU
            score -= min(15, cpu_change / 3)
        
        return max(0.0, min(100.0, score))
    
    def _calculate_overall_score(self, scores: Dict[str, float]) -> float:
        """Calculate weighted overall validation score"""
        weights = {
            "test_data_score": 0.25,
            "historical_data_score": 0.30,
            "schema_compatibility_score": 0.20,
            "business_rules_score": 0.15,
            "performance_score": 0.10
        }
        
        weighted_sum = sum(
            scores.get(key, 0) * weight 
            for key, weight in weights.items()
        )
        
        return min(100.0, weighted_sum)
    
    def _assess_risk_level(
        self, 
        scores: Dict[str, float], 
        validation_results: Dict[str, Any],
        job: Job
    ) -> Dict[str, Any]:
        """Assess overall risk level for the upgrade"""
        
        overall_score = self._calculate_overall_score(scores)
        
        # Base risk assessment on overall score
        if overall_score >= 90:
            base_risk = RiskLevel.LOW
        elif overall_score >= 75:
            base_risk = RiskLevel.MEDIUM
        elif overall_score >= 50:
            base_risk = RiskLevel.HIGH
        else:
            base_risk = RiskLevel.CRITICAL
        
        # Risk factors that can escalate risk level
        risk_factors = []
        
        # Check for critical business rule failures
        business_rules = validation_results.get("business_rules_validation", {})
        critical_rule_failures = [
            rule for rule in business_rules.get("rule_results", [])
            if not rule.get("passed", False) and rule.get("severity") == "critical"
        ]
        if critical_rule_failures:
            risk_factors.append("Critical business rule failures detected")
            base_risk = self._escalate_risk(base_risk)
        
        # Check for schema breaking changes
        schema_results = validation_results.get("schema_validation", {})
        breaking_changes = schema_results.get("breaking_changes", [])
        if breaking_changes:
            risk_factors.append(f"{len(breaking_changes)} breaking schema changes")
            base_risk = self._escalate_risk(base_risk)
        
        # Check for significant performance regression
        performance = validation_results.get("performance_comparison", {})
        metrics = performance.get("performance_metrics", {})
        execution_time_change = metrics.get("execution_time_change_percent", 0)
        if execution_time_change > 50:  # More than 50% slower
            risk_factors.append("Significant performance regression detected")
            base_risk = self._escalate_risk(base_risk)
        
        # Check job criticality
        job_metadata = job.metadata or {}
        if job_metadata.get("business_critical", False):
            risk_factors.append("Business critical job")
            base_risk = self._escalate_risk(base_risk)
        
        # Check production environment
        if job_metadata.get("environment") == "production":
            risk_factors.append("Production environment")
            if base_risk == RiskLevel.LOW:
                base_risk = RiskLevel.MEDIUM
        
        return {
            "level": base_risk.value,
            "factors": risk_factors,
            "score_breakdown": scores,
            "mitigation_required": base_risk in [RiskLevel.HIGH, RiskLevel.CRITICAL],
            "manual_review_required": base_risk in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        }
    
    def _escalate_risk(self, current_risk: RiskLevel) -> RiskLevel:
        """Escalate risk level by one step"""
        escalation_map = {
            RiskLevel.LOW: RiskLevel.MEDIUM,
            RiskLevel.MEDIUM: RiskLevel.HIGH,
            RiskLevel.HIGH: RiskLevel.CRITICAL,
            RiskLevel.CRITICAL: RiskLevel.CRITICAL  # Already at max
        }
        return escalation_map.get(current_risk, RiskLevel.CRITICAL)
    
    def _determine_deployment_decision(
        self, 
        overall_score: float, 
        risk_assessment: Dict[str, Any],
        job: Job
    ) -> ValidationDecision:
        """Determine deployment decision based on validation results"""
        
        risk_level = RiskLevel(risk_assessment["level"])
        
        # Critical risk always requires manual review
        if risk_level == RiskLevel.CRITICAL:
            return ValidationDecision.MANUAL_REVIEW
        
        # High risk with low score gets rejected
        if risk_level == RiskLevel.HIGH and overall_score < 60:
            return ValidationDecision.AUTO_REJECT
        
        # High risk with decent score needs manual review
        if risk_level == RiskLevel.HIGH:
            return ValidationDecision.MANUAL_REVIEW
        
        # Medium risk with good score can be conditionally approved
        if risk_level == RiskLevel.MEDIUM and overall_score >= 80:
            return ValidationDecision.CONDITIONAL_APPROVE
        
        # Medium risk with lower score needs review
        if risk_level == RiskLevel.MEDIUM:
            return ValidationDecision.MANUAL_REVIEW
        
        # Low risk with good score can be auto-approved
        if risk_level == RiskLevel.LOW and overall_score >= 85:
            return ValidationDecision.AUTO_APPROVE
        
        # Default to manual review for edge cases
        return ValidationDecision.MANUAL_REVIEW
    
    def _generate_validation_summary(self, validation_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate human-readable validation summary"""
        
        summary = {
            "total_validations": 0,
            "passed_validations": 0,
            "failed_validations": 0,
            "validation_details": []
        }
        
        validation_types = [
            ("test_data_validation", "Test Data Validation"),
            ("historical_data_replay", "Historical Data Replay"),
            ("schema_validation", "Schema Validation"),
            ("business_rules_validation", "Business Rules Validation"),
            ("performance_comparison", "Performance Comparison")
        ]
        
        for key, display_name in validation_types:
            if key in validation_results:
                result = validation_results[key]
                passed = result.get("passed", False)
                
                summary["total_validations"] += 1
                if passed:
                    summary["passed_validations"] += 1
                else:
                    summary["failed_validations"] += 1
                
                detail = {
                    "type": display_name,
                    "passed": passed,
                    "score": result.get("score", 0),
                    "issues": result.get("issues", []),
                    "details": result.get("summary", "")
                }
                summary["validation_details"].append(detail)
        
        return summary
    
    def _generate_recommendations(
        self, 
        scores: Dict[str, float], 
        risk_assessment: Dict[str, Any],
        decision: ValidationDecision
    ) -> List[str]:
        """Generate actionable recommendations"""
        
        recommendations = []
        
        # Score-based recommendations
        if scores.get("test_data_score", 0) < 80:
            recommendations.append(
                "Consider running additional test data validation with more comprehensive test cases"
            )
        
        if scores.get("historical_data_score", 0) < 70:
            recommendations.append(
                "Historical data replay shows inconsistencies. Review transformation logic carefully"
            )
        
        if scores.get("schema_compatibility_score", 0) < 90:
            recommendations.append(
                "Schema changes detected. Ensure downstream systems can handle the changes"
            )
        
        if scores.get("business_rules_score", 0) < 85:
            recommendations.append(
                "Business rule violations found. Review and fix critical business logic issues"
            )
        
        if scores.get("performance_score", 0) < 75:
            recommendations.append(
                "Performance regression detected. Consider optimization before deployment"
            )
        
        # Risk-based recommendations
        risk_level = risk_assessment.get("level")
        if risk_level in ["high", "critical"]:
            recommendations.append(
                "High risk upgrade detected. Consider phased rollout or additional testing"
            )
            recommendations.append(
                "Prepare rollback procedures before deployment"
            )
        
        # Decision-based recommendations
        if decision == ValidationDecision.CONDITIONAL_APPROVE:
            recommendations.append(
                "Deploy to staging environment first for additional validation"
            )
            recommendations.append(
                "Monitor closely during initial deployment phase"
            )
        
        if decision == ValidationDecision.MANUAL_REVIEW:
            recommendations.append(
                "Manual review required before proceeding with deployment"
            )
            recommendations.append(
                "Involve domain experts in the review process"
            )
        
        return recommendations
    
    def _determine_next_steps(
        self, 
        decision: ValidationDecision, 
        risk_assessment: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Determine concrete next steps based on decision"""
        
        next_steps = []
        
        if decision == ValidationDecision.AUTO_APPROVE:
            next_steps.extend([
                {
                    "step": "staging_deployment",
                    "title": "Deploy to Staging",
                    "description": "Automatically deploy to staging environment",
                    "automated": True,
                    "estimated_duration": "5-10 minutes"
                },
                {
                    "step": "staging_validation",
                    "title": "Staging Validation",
                    "description": "Run validation tests in staging environment",
                    "automated": True,
                    "estimated_duration": "10-15 minutes"
                },
                {
                    "step": "production_deployment",
                    "title": "Production Deployment",
                    "description": "Deploy to production with monitoring",
                    "automated": True,
                    "estimated_duration": "15-30 minutes"
                }
            ])
        
        elif decision == ValidationDecision.CONDITIONAL_APPROVE:
            next_steps.extend([
                {
                    "step": "staging_deployment",
                    "title": "Deploy to Staging",
                    "description": "Deploy to staging for additional validation",
                    "automated": True,
                    "estimated_duration": "5-10 minutes"
                },
                {
                    "step": "extended_validation",
                    "title": "Extended Validation",
                    "description": "Run comprehensive validation in staging",
                    "automated": True,
                    "estimated_duration": "20-30 minutes"
                },
                {
                    "step": "approval_required",
                    "title": "Approval Required",
                    "description": "Manual approval needed before production deployment",
                    "automated": False,
                    "estimated_duration": "Variable"
                }
            ])
        
        elif decision == ValidationDecision.MANUAL_REVIEW:
            next_steps.extend([
                {
                    "step": "manual_review",
                    "title": "Manual Review Required",
                    "description": "Technical review of validation results and risks",
                    "automated": False,
                    "estimated_duration": "1-4 hours"
                },
                {
                    "step": "stakeholder_approval",
                    "title": "Stakeholder Approval",
                    "description": "Business stakeholder approval for high-risk changes",
                    "automated": False,
                    "estimated_duration": "Variable"
                }
            ])
        
        elif decision == ValidationDecision.AUTO_REJECT:
            next_steps.extend([
                {
                    "step": "fix_issues",
                    "title": "Fix Validation Issues",
                    "description": "Address critical validation failures",
                    "automated": False,
                    "estimated_duration": "Variable"
                },
                {
                    "step": "rerun_validation",
                    "title": "Re-run Validation",
                    "description": "Run validation again after fixes",
                    "automated": True,
                    "estimated_duration": "30-60 minutes"
                }
            ])
        
        return next_steps
    
    async def _store_analysis_results(self, run_id: str, analysis: Dict[str, Any]):
        """Store analysis results in database and cache"""
        
        # Update upgrade run with analysis
        logs_update = {
            "validation_analysis": analysis,
            "analysis_completed_at": datetime.now().isoformat()
        }
        
        await self.db.execute(
            update(UpgradeRun)
            .where(UpgradeRun.id == run_id)
            .values(
                execution_logs=logs_update,
                updated_at=datetime.now()
            )
        )
        await self.db.commit()
        
        # Cache for quick access
        await redis_service.set(
            f"validation_analysis:{run_id}",
            json.dumps(analysis),
            expire=86400  # 24 hours
        )
    
    async def _trigger_post_validation_workflow(self, run_id: str, analysis: Dict[str, Any]):
        """Trigger appropriate post-validation workflow"""
        
        decision = ValidationDecision(analysis["deployment_decision"])
        
        if decision == ValidationDecision.AUTO_APPROVE:
            # Trigger automatic staging deployment
            await self._trigger_staging_deployment(run_id)
        
        elif decision == ValidationDecision.CONDITIONAL_APPROVE:
            # Trigger staging deployment with extended validation
            await self._trigger_conditional_staging_deployment(run_id)
        
        elif decision == ValidationDecision.MANUAL_REVIEW:
            # Create approval request
            await self._create_approval_request(run_id, analysis)
        
        elif decision == ValidationDecision.AUTO_REJECT:
            # Notify about rejection and required fixes
            await self._notify_auto_rejection(run_id, analysis)
        
        # Send notifications
        await self._send_validation_notifications(run_id, analysis)
    
    async def _trigger_staging_deployment(self, run_id: str):
        """Trigger automatic staging deployment"""
        # This would integrate with staging deployment service
        logger.info(f"Triggering staging deployment for run {run_id}")
        
        # Update run stage
        await self.db.execute(
            update(UpgradeRun)
            .where(UpgradeRun.id == run_id)
            .values(stage="STAGING_DEPLOYMENT", updated_at=datetime.now())
        )
        await self.db.commit()
    
    async def _trigger_conditional_staging_deployment(self, run_id: str):
        """Trigger conditional staging deployment with extended validation"""
        logger.info(f"Triggering conditional staging deployment for run {run_id}")
        
        await self.db.execute(
            update(UpgradeRun)
            .where(UpgradeRun.id == run_id)
            .values(stage="CONDITIONAL_STAGING", updated_at=datetime.now())
        )
        await self.db.commit()
    
    async def _create_approval_request(self, run_id: str, analysis: Dict[str, Any]):
        """Create approval request for manual review"""
        logger.info(f"Creating approval request for run {run_id}")
        
        await self.db.execute(
            update(UpgradeRun)
            .where(UpgradeRun.id == run_id)
            .values(stage="PENDING_APPROVAL", updated_at=datetime.now())
        )
        await self.db.commit()
    
    async def _notify_auto_rejection(self, run_id: str, analysis: Dict[str, Any]):
        """Notify about automatic rejection"""
        logger.info(f"Auto-rejecting run {run_id}")
        
        await self.db.execute(
            update(UpgradeRun)
            .where(UpgradeRun.id == run_id)
            .values(
                stage="VALIDATION_FAILED", 
                status="FAILED",
                updated_at=datetime.now()
            )
        )
        await self.db.commit()
    
    async def _send_validation_notifications(self, run_id: str, analysis: Dict[str, Any]):
        """Send notifications about validation results"""
        
        upgrade_run = await self._get_upgrade_run(run_id)
        if not upgrade_run:
            return
        
        decision = analysis["deployment_decision"]
        risk_level = analysis["risk_assessment"]["level"]
        overall_score = analysis["overall_score"]
        
        await notification_service.notify_validation_complete(
            job_name=upgrade_run.job.name,
            run_id=run_id,
            decision=decision,
            risk_level=risk_level,
            overall_score=overall_score,
            user_id=str(upgrade_run.initiated_by)
        )
    
    async def get_validation_analysis(self, run_id: str) -> Optional[Dict[str, Any]]:
        """Get validation analysis results"""
        
        # Try cache first
        cached = await redis_service.get(f"validation_analysis:{run_id}")
        if cached:
            return json.loads(cached)
        
        # Get from database
        upgrade_run = await self._get_upgrade_run(run_id)
        if not upgrade_run or not upgrade_run.execution_logs:
            return None
        
        return upgrade_run.execution_logs.get("validation_analysis")
    
    async def _get_upgrade_run(self, run_id: str) -> Optional[UpgradeRun]:
        """Get upgrade run with job"""
        result = await self.db.execute(
            select(UpgradeRun)
            .options(selectinload(UpgradeRun.job))
            .where(UpgradeRun.id == run_id)
        )
        return result.scalar_one_or_none()
