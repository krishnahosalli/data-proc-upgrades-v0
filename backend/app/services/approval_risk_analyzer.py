"""AI-powered risk analysis and recommendations for approval workflows"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import json

from app.services.llm_service import llm_service
from app.models.job import Job, UpgradeRun
from app.models.approval import ApprovalRequest

logger = logging.getLogger(__name__)


class ApprovalRiskAnalyzer:
    """AI-powered risk analysis for approval requests"""
    
    def __init__(self):
        self.risk_factors = {
            "code_complexity": {
                "weight": 0.3,
                "description": "Code complexity and transformation scope"
            },
            "infrastructure_impact": {
                "weight": 0.25,
                "description": "Infrastructure and resource impact"
            },
            "business_criticality": {
                "weight": 0.2,
                "description": "Business criticality of the job"
            },
            "historical_performance": {
                "weight": 0.15,
                "description": "Historical upgrade success rate"
            },
            "team_experience": {
                "weight": 0.1,
                "description": "Team experience with similar upgrades"
            }
        }
    
    async def analyze_approval_risk(
        self,
        upgrade_run: UpgradeRun,
        validation_results: Dict[str, Any],
        job_metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Perform comprehensive AI-powered risk analysis"""
        
        try:
            # Prepare analysis context
            context = self._prepare_analysis_context(
                upgrade_run, validation_results, job_metadata
            )
            
            # Get AI risk assessment
            ai_analysis = await self._get_ai_risk_assessment(context)
            
            # Calculate quantitative risk score
            risk_score = self._calculate_risk_score(validation_results, job_metadata)
            
            # Generate risk factors
            risk_factors = self._identify_risk_factors(validation_results, job_metadata)
            
            # Generate mitigation recommendations
            recommendations = await self._generate_mitigation_recommendations(
                ai_analysis, risk_factors, context
            )
            
            return {
                "overall_risk_level": self._classify_risk_level(risk_score),
                "risk_score": risk_score,
                "ai_analysis": ai_analysis,
                "risk_factors": risk_factors,
                "mitigation_recommendations": recommendations,
                "approval_recommendations": self._get_approval_recommendations(risk_score),
                "monitoring_suggestions": self._get_monitoring_suggestions(risk_factors),
                "analyzed_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Risk analysis failed: {str(e)}")
            return self._fallback_risk_analysis(validation_results)
    
    def _prepare_analysis_context(
        self,
        upgrade_run: UpgradeRun,
        validation_results: Dict[str, Any],
        job_metadata: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Prepare context for AI analysis"""
        
        return {
            "job_name": upgrade_run.job.name,
            "current_version": upgrade_run.job.current_version,
            "target_version": upgrade_run.target_version,
            "validation_summary": {
                "overall_score": validation_results.get("overall_score", 0),
                "syntax_validation": validation_results.get("syntax_validation", {}),
                "dependency_validation": validation_results.get("dependency_validation", {}),
                "semantic_validation": validation_results.get("semantic_validation", {}),
                "test_results": validation_results.get("test_results", {})
            },
            "infrastructure": job_metadata.get("infrastructure", {}) if job_metadata else {},
            "complexity_metrics": job_metadata.get("complexity", {}) if job_metadata else {},
            "historical_data": job_metadata.get("history", {}) if job_metadata else {}
        }
    
    async def _get_ai_risk_assessment(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Get AI-powered risk assessment"""
        
        prompt = f"""
        Analyze the risk of this Dataproc upgrade and provide a comprehensive assessment:

        Job Details:
        - Name: {context['job_name']}
        - Current Version: {context['current_version']}
        - Target Version: {context['target_version']}

        Validation Results:
        - Overall Score: {context['validation_summary']['overall_score']}/100
        - Syntax Validation: {json.dumps(context['validation_summary']['syntax_validation'], indent=2)}
        - Dependency Validation: {json.dumps(context['validation_summary']['dependency_validation'], indent=2)}
        - Semantic Validation: {json.dumps(context['validation_summary']['semantic_validation'], indent=2)}

        Infrastructure Context:
        {json.dumps(context['infrastructure'], indent=2)}

        Please provide analysis in this JSON format:
        {{
            "risk_assessment": {{
                "primary_concerns": ["concern1", "concern2"],
                "confidence_level": 0.85,
                "complexity_analysis": "analysis text",
                "impact_assessment": "impact text",
                "success_probability": 0.92
            }},
            "technical_risks": [
                {{
                    "category": "dependency",
                    "description": "risk description",
                    "probability": 0.3,
                    "impact": "medium",
                    "mitigation": "mitigation strategy"
                }}
            ],
            "business_risks": [
                {{
                    "category": "downtime",
                    "description": "risk description", 
                    "probability": 0.2,
                    "impact": "high"
                }}
            ],
            "recommendations": [
                "recommendation 1",
                "recommendation 2"
            ]
        }}
        """
        
        try:
            response = await llm_service.analyze_code(
                code=json.dumps(context, indent=2),
                current_version=context['current_version'],
                target_version=context['target_version'],
                custom_prompt=prompt
            )
            
            # Try to parse JSON response
            if isinstance(response, dict) and 'analysis' in response:
                analysis_text = response['analysis']
                # Try to extract JSON from the analysis
                try:
                    import re
                    json_match = re.search(r'\{.*\}', analysis_text, re.DOTALL)
                    if json_match:
                        return json.loads(json_match.group())
                except (json.JSONDecodeError, AttributeError):
                    pass
            
            # Fallback: structure the response
            return {
                "risk_assessment": {
                    "primary_concerns": ["Version compatibility", "Performance impact"],
                    "confidence_level": 0.8,
                    "complexity_analysis": "Moderate complexity upgrade",
                    "impact_assessment": "Medium impact expected",
                    "success_probability": 0.85
                },
                "technical_risks": [
                    {
                        "category": "compatibility",
                        "description": "API compatibility issues",
                        "probability": 0.3,
                        "impact": "medium",
                        "mitigation": "Thorough testing in staging"
                    }
                ],
                "business_risks": [
                    {
                        "category": "performance",
                        "description": "Potential performance degradation",
                        "probability": 0.2,
                        "impact": "medium"
                    }
                ],
                "recommendations": [
                    "Deploy to staging environment first",
                    "Monitor performance metrics closely",
                    "Have rollback plan ready"
                ]
            }
            
        except Exception as e:
            logger.warning(f"AI risk assessment failed: {str(e)}")
            return self._fallback_ai_analysis()
    
    def _calculate_risk_score(
        self,
        validation_results: Dict[str, Any],
        job_metadata: Optional[Dict[str, Any]]
    ) -> float:
        """Calculate quantitative risk score (0-100, higher = riskier)"""
        
        base_score = 0.0
        
        # Validation score impact (inverse relationship)
        overall_score = validation_results.get("overall_score", 50)
        validation_risk = (100 - overall_score) * 0.4
        base_score += validation_risk
        
        # Code complexity impact
        if job_metadata and "complexity" in job_metadata:
            complexity = job_metadata["complexity"]
            complexity_score = complexity.get("cyclomatic_complexity", 10)
            complexity_risk = min(complexity_score * 2, 30)  # Cap at 30
            base_score += complexity_risk
        else:
            base_score += 15  # Default moderate complexity
        
        # Infrastructure impact
        if job_metadata and "infrastructure" in job_metadata:
            infra = job_metadata["infrastructure"]
            
            # Cluster size impact
            node_count = infra.get("primary_worker_count", 2)
            if node_count > 10:
                base_score += 10
            elif node_count > 5:
                base_score += 5
            
            # Memory impact
            memory_gb = infra.get("memory_gb", 4)
            if memory_gb > 32:
                base_score += 8
            elif memory_gb > 16:
                base_score += 4
        
        # Historical performance impact
        if job_metadata and "history" in job_metadata:
            history = job_metadata["history"]
            failure_rate = history.get("failure_rate", 0.1)
            base_score += failure_rate * 20
        else:
            base_score += 5  # Default uncertainty
        
        return min(base_score, 100.0)  # Cap at 100
    
    def _identify_risk_factors(
        self,
        validation_results: Dict[str, Any],
        job_metadata: Optional[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Identify specific risk factors"""
        
        factors = []
        
        # Validation-based factors
        overall_score = validation_results.get("overall_score", 50)
        if overall_score < 70:
            factors.append({
                "category": "validation",
                "severity": "high" if overall_score < 50 else "medium",
                "description": f"Low validation score ({overall_score}/100)",
                "impact": "Code transformation may have issues"
            })
        
        # Dependency factors
        dependency_validation = validation_results.get("dependency_validation", {})
        if dependency_validation.get("has_conflicts", False):
            factors.append({
                "category": "dependencies",
                "severity": "high",
                "description": "Dependency conflicts detected",
                "impact": "May cause runtime failures"
            })
        
        # Infrastructure factors
        if job_metadata and "infrastructure" in job_metadata:
            infra = job_metadata["infrastructure"]
            
            if infra.get("primary_worker_count", 0) > 20:
                factors.append({
                    "category": "scale",
                    "severity": "medium",
                    "description": "Large cluster size",
                    "impact": "Higher cost and coordination complexity"
                })
            
            if infra.get("preemptible_worker_count", 0) > 0:
                factors.append({
                    "category": "reliability",
                    "severity": "low",
                    "description": "Uses preemptible instances",
                    "impact": "Potential for job interruption"
                })
        
        return factors
    
    async def _generate_mitigation_recommendations(
        self,
        ai_analysis: Dict[str, Any],
        risk_factors: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate specific mitigation recommendations"""
        
        recommendations = []
        
        # Add AI recommendations
        if "recommendations" in ai_analysis:
            for rec in ai_analysis["recommendations"]:
                recommendations.append({
                    "type": "ai_generated",
                    "priority": "medium",
                    "action": rec,
                    "estimated_effort": "2-4 hours"
                })
        
        # Add rule-based recommendations
        for factor in risk_factors:
            if factor["category"] == "validation" and factor["severity"] == "high":
                recommendations.append({
                    "type": "validation_improvement",
                    "priority": "high",
                    "action": "Review and fix validation failures before approval",
                    "estimated_effort": "4-8 hours"
                })
            
            elif factor["category"] == "dependencies":
                recommendations.append({
                    "type": "dependency_review",
                    "priority": "high",
                    "action": "Resolve dependency conflicts in isolated environment",
                    "estimated_effort": "2-6 hours"
                })
            
            elif factor["category"] == "scale":
                recommendations.append({
                    "type": "staged_rollout",
                    "priority": "medium",
                    "action": "Implement staged rollout starting with smaller cluster",
                    "estimated_effort": "1-2 days"
                })
        
        # Always add monitoring recommendation
        recommendations.append({
            "type": "monitoring",
            "priority": "medium",
            "action": "Set up enhanced monitoring during upgrade",
            "estimated_effort": "1-2 hours"
        })
        
        return recommendations[:5]  # Limit to top 5 recommendations
    
    def _classify_risk_level(self, risk_score: float) -> str:
        """Classify risk level based on score"""
        
        if risk_score < 25:
            return "low"
        elif risk_score < 60:
            return "medium"
        else:
            return "high"
    
    def _get_approval_recommendations(self, risk_score: float) -> Dict[str, Any]:
        """Get approval process recommendations"""
        
        if risk_score < 25:
            return {
                "approval_type": "automated",
                "required_approvers": 1,
                "staging_required": False,
                "monitoring_level": "standard"
            }
        elif risk_score < 60:
            return {
                "approval_type": "manual_review",
                "required_approvers": 1,
                "staging_required": True,
                "monitoring_level": "enhanced"
            }
        else:
            return {
                "approval_type": "senior_approval",
                "required_approvers": 2,
                "staging_required": True,
                "monitoring_level": "intensive"
            }
    
    def _get_monitoring_suggestions(self, risk_factors: List[Dict[str, Any]]) -> List[str]:
        """Get monitoring suggestions based on risk factors"""
        
        suggestions = ["Monitor job execution time and success rate"]
        
        for factor in risk_factors:
            if factor["category"] == "dependencies":
                suggestions.append("Monitor for dependency-related errors")
            elif factor["category"] == "scale":
                suggestions.append("Monitor cluster resource utilization")
            elif factor["category"] == "reliability":
                suggestions.append("Monitor for preemptible instance interruptions")
        
        return list(set(suggestions))  # Remove duplicates
    
    def _fallback_risk_analysis(self, validation_results: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback risk analysis when AI analysis fails"""
        
        overall_score = validation_results.get("overall_score", 50)
        risk_score = (100 - overall_score) * 0.6  # Conservative fallback
        
        return {
            "overall_risk_level": self._classify_risk_level(risk_score),
            "risk_score": risk_score,
            "ai_analysis": self._fallback_ai_analysis(),
            "risk_factors": [
                {
                    "category": "validation",
                    "severity": "medium",
                    "description": f"Validation score: {overall_score}/100",
                    "impact": "Standard upgrade risk"
                }
            ],
            "mitigation_recommendations": [
                {
                    "type": "standard_process",
                    "priority": "medium",
                    "action": "Follow standard upgrade validation process",
                    "estimated_effort": "2-4 hours"
                }
            ],
            "approval_recommendations": self._get_approval_recommendations(risk_score),
            "monitoring_suggestions": ["Monitor job execution and performance"],
            "analyzed_at": datetime.now().isoformat()
        }
    
    def _fallback_ai_analysis(self) -> Dict[str, Any]:
        """Fallback AI analysis when LLM service fails"""
        
        return {
            "risk_assessment": {
                "primary_concerns": ["Standard upgrade risks"],
                "confidence_level": 0.6,
                "complexity_analysis": "Unable to perform detailed analysis",
                "impact_assessment": "Moderate impact expected",
                "success_probability": 0.8
            },
            "technical_risks": [
                {
                    "category": "general",
                    "description": "Standard technical upgrade risks",
                    "probability": 0.3,
                    "impact": "medium",
                    "mitigation": "Follow standard upgrade procedures"
                }
            ],
            "business_risks": [
                {
                    "category": "general",
                    "description": "Standard business upgrade risks",
                    "probability": 0.2,
                    "impact": "medium"
                }
            ],
            "recommendations": [
                "Proceed with standard upgrade process",
                "Monitor closely during execution"
            ]
        }


# Global instance
approval_risk_analyzer = ApprovalRiskAnalyzer()
