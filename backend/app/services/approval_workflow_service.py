"""Approval workflow service for managing manual reviews and approvals"""

import json
from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_
from sqlalchemy.orm import selectinload
from datetime import datetime, timedelta
import uuid
import logging

from app.models.job import Job, UpgradeRun
from app.models.user import User
from app.models.approval import ApprovalRequest, ApprovalStatus, ApprovalType
from app.core.redis import redis_service
from app.services.notification_service import NotificationService
from app.services.approval_risk_analyzer import approval_risk_analyzer

logger = logging.getLogger(__name__)

class ApprovalWorkflowService:
    """Service for managing approval workflows"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_approval_request(
        self,
        run_id: str,
        approval_type: ApprovalType,
        requested_by: str,
        validation_analysis: Dict[str, Any],
        assigned_to: Optional[str] = None
    ) -> ApprovalRequest:
        """Create a new approval request with AI-powered risk analysis"""
        
        upgrade_run = await self._get_upgrade_run(run_id)
        if not upgrade_run:
            raise ValueError("Upgrade run not found")
        
        # Enhanced risk analysis using AI
        try:
            enhanced_risk_analysis = await approval_risk_analyzer.analyze_approval_risk(
                upgrade_run=upgrade_run,
                validation_results=validation_analysis,
                job_metadata=getattr(upgrade_run.job, 'metadata', None)
            )
            
            # Merge with existing validation analysis
            validation_analysis["enhanced_risk_analysis"] = enhanced_risk_analysis
            risk_level = enhanced_risk_analysis["overall_risk_level"]
            
        except Exception as e:
            logger.warning(f"Enhanced risk analysis failed: {str(e)}")
            risk_level = validation_analysis.get("risk_assessment", {}).get("level", "medium")
        
        # Determine priority based on enhanced risk level
        priority = self._determine_priority(risk_level)
        
        # Set expiration based on priority and risk
        expires_at = self._calculate_expiration(priority, risk_level)
        
        # Generate enhanced title and description
        title, description = self._generate_approval_content(
            upgrade_run, approval_type, validation_analysis
        )
        
        # Auto-assign based on risk level if not specified
        if not assigned_to:
            assigned_to = await self._auto_assign_approver(
                approval_type, upgrade_run.job, risk_level
            )
        
        approval_request = ApprovalRequest(
            run_id=run_id,
            approval_type=approval_type.value,
            requested_by=requested_by,
            assigned_to=assigned_to,
            priority=priority,
            title=title,
            description=description,
            risk_assessment=validation_analysis.get("enhanced_risk_analysis", validation_analysis.get("risk_assessment")),
            validation_results=validation_analysis,
            expires_at=expires_at
        )
        
        self.db.add(approval_request)
        await self.db.commit()
        await self.db.refresh(approval_request)
        
        # Send notification with risk context
        await self._notify_approval_request_created(approval_request)
        
        # Cache for quick access
        await redis_service.set(
            f"approval_request:{approval_request.id}",
            self._format_approval_request(approval_request),
            expire=3600
        )
        
        return approval_request
    
    async def process_approval_decision(
        self,
        request_id: str,
        approver_id: str,
        decision: ApprovalStatus,
        comments: Optional[str] = None,
        conditions: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Process an approval decision"""
        
        approval_request = await self._get_approval_request(request_id)
        if not approval_request:
            raise ValueError("Approval request not found")
        
        if approval_request.status != ApprovalStatus.PENDING.value:
            raise ValueError("Approval request is not pending")
        
        # Verify approver permissions
        if not await self._verify_approver_permissions(approver_id, approval_request):
            raise ValueError("User not authorized to approve this request")
        
        # Update approval request
        approval_request.status = decision.value
        approval_request.approved_by = approver_id
        approval_request.approval_decision = decision.value
        approval_request.approval_comments = comments
        approval_request.conditions = conditions or []
        approval_request.approved_at = datetime.now()
        
        await self.db.commit()
        
        # Update upgrade run status
        await self._update_upgrade_run_status(approval_request, decision)
        
        # Send notifications
        await self._notify_approval_decision(approval_request, decision)
        
        # Trigger next workflow step
        result = await self._trigger_post_approval_workflow(approval_request, decision)
        
        # Clear cache
        await redis_service.delete(f"approval_request:{request_id}")
        
        return {
            "request_id": request_id,
            "decision": decision.value,
            "approved_by": approver_id,
            "approved_at": approval_request.approved_at.isoformat(),
            "conditions": conditions or [],
            "next_steps": result.get("next_steps", [])
        }
    
    async def get_pending_approvals(
        self,
        user_id: str,
        approval_type: Optional[ApprovalType] = None
    ) -> List[Dict[str, Any]]:
        """Get pending approval requests for a user"""
        
        query = select(ApprovalRequest).options(
            selectinload(ApprovalRequest.run).selectinload(UpgradeRun.job),
            selectinload(ApprovalRequest.requester)
        ).where(
            and_(
                ApprovalRequest.assigned_to == user_id,
                ApprovalRequest.status == ApprovalStatus.PENDING.value
            )
        )
        
        if approval_type:
            query = query.where(ApprovalRequest.approval_type == approval_type.value)
        
        result = await self.db.execute(query)
        requests = result.scalars().all()
        
        return [self._format_approval_request(req) for req in requests]
    
    async def get_approval_history(
        self,
        run_id: str
    ) -> List[Dict[str, Any]]:
        """Get approval history for an upgrade run"""
        
        result = await self.db.execute(
            select(ApprovalRequest)
            .options(
                selectinload(ApprovalRequest.requester),
                selectinload(ApprovalRequest.assignee),
                selectinload(ApprovalRequest.approver)
            )
            .where(ApprovalRequest.run_id == run_id)
            .order_by(ApprovalRequest.created_at.desc())
        )
        
        requests = result.scalars().all()
        return [self._format_approval_request(req) for req in requests]
    
    async def escalate_approval_request(
        self,
        request_id: str,
        escalated_by: str,
        reason: str
    ) -> Dict[str, Any]:
        """Escalate an approval request to higher authority"""
        
        approval_request = await self._get_approval_request(request_id)
        if not approval_request:
            raise ValueError("Approval request not found")
        
        # Find escalation target
        escalation_target = await self._find_escalation_target(approval_request)
        if not escalation_target:
            raise ValueError("No escalation target available")
        
        # Create escalated request
        escalated_request = ApprovalRequest(
            run_id=approval_request.run_id,
            approval_type=approval_request.approval_type,
            requested_by=escalated_by,
            assigned_to=escalation_target,
            priority="high",  # Escalated requests are high priority
            title=f"ESCALATED: {approval_request.title}",
            description=f"Escalated from original request. Reason: {reason}\n\n{approval_request.description}",
            risk_assessment=approval_request.risk_assessment,
            validation_results=approval_request.validation_results,
            expires_at=datetime.now() + timedelta(hours=4)  # Shorter expiration
        )
        
        self.db.add(escalated_request)
        
        # Mark original as escalated
        approval_request.status = "escalated"
        approval_request.approval_comments = f"Escalated by {escalated_by}: {reason}"
        
        await self.db.commit()
        
        # Notify escalation
        await self._notify_escalation(escalated_request, reason)
        
        return {
            "escalated_request_id": str(escalated_request.id),
            "escalated_to": escalation_target,
            "reason": reason
        }
    
    def _determine_priority(self, risk_level: str) -> str:
        """Determine approval priority based on risk level"""
        priority_map = {
            "low": "low",
            "medium": "medium", 
            "high": "high",
            "critical": "critical"
        }
        return priority_map.get(risk_level, "medium")
    
    def _calculate_expiration(self, priority: str, risk_level: str = "medium") -> datetime:
        """Calculate expiration time based on priority and risk level"""
        
        base_hours = {
            "low": 72,      # 3 days
            "medium": 48,   # 2 days  
            "high": 24,     # 1 day
            "critical": 12  # 12 hours
        }
        
        # Adjust based on risk level
        risk_multiplier = {
            "low": 1.5,     # More time for low risk
            "medium": 1.0,  # Standard time
            "high": 0.75    # Less time for high risk (urgent)
        }
        
        hours = base_hours.get(priority, 48) * risk_multiplier.get(risk_level, 1.0)
        return datetime.now() + timedelta(hours=hours)
    
    def _generate_approval_content(
        self,
        upgrade_run: UpgradeRun,
        approval_type: ApprovalType,
        validation_analysis: Dict[str, Any]
    ) -> tuple[str, str]:
        """Generate title and description for approval request"""
        
        job_name = upgrade_run.job.name
        target_version = upgrade_run.target_version
        risk_level = validation_analysis.get("risk_assessment", {}).get("level", "unknown")
        overall_score = validation_analysis.get("overall_score", 0)
        
        title = f"{approval_type.value.replace('_', ' ').title()}: {job_name} → {target_version}"
        
        description = f"""
Upgrade Request Details:
- Job: {job_name}
- Current Version: {upgrade_run.job.current_version or 'Unknown'}
- Target Version: {target_version}
- Risk Level: {risk_level.upper()}
- Validation Score: {overall_score:.1f}/100

Risk Factors:
{self._format_risk_factors(validation_analysis.get("risk_assessment", {}))}

Validation Summary:
{self._format_validation_summary(validation_analysis.get("validation_summary", {}))}

Recommendations:
{self._format_recommendations(validation_analysis.get("recommendations", []))}
        """.strip()
        
        return title, description
    
    def _format_risk_factors(self, risk_assessment: Dict[str, Any]) -> str:
        """Format risk factors for display"""
        factors = risk_assessment.get("factors", [])
        if not factors:
            return "- No specific risk factors identified"
        
        return "\n".join(f"- {factor}" for factor in factors)
    
    def _format_validation_summary(self, validation_summary: Dict[str, Any]) -> str:
        """Format validation summary for display"""
        total = validation_summary.get("total_validations", 0)
        passed = validation_summary.get("passed_validations", 0)
        failed = validation_summary.get("failed_validations", 0)
        
        summary = f"- Total Validations: {total}\n- Passed: {passed}\n- Failed: {failed}"
        
        details = validation_summary.get("validation_details", [])
        if details:
            summary += "\n\nValidation Details:"
            for detail in details:
                status = "✓" if detail.get("passed") else "✗"
                summary += f"\n  {status} {detail.get('type', 'Unknown')}: {detail.get('score', 0):.1f}%"
        
        return summary
    
    def _format_recommendations(self, recommendations: List[str]) -> str:
        """Format recommendations for display"""
        if not recommendations:
            return "- No specific recommendations"
        
        return "\n".join(f"- {rec}" for rec in recommendations)
    
    async def _auto_assign_approver(
        self,
        approval_type: ApprovalType,
        job: Job,
        risk_level: str
    ) -> Optional[str]:
        """Auto-assign approver based on type and context"""
        
        # This would integrate with user management system
        # For now, return None to require manual assignment
        return None
    
    async def _verify_approver_permissions(
        self,
        approver_id: str,
        approval_request: ApprovalRequest
    ) -> bool:
        """Verify that user has permission to approve this request"""
        
        # This would integrate with permission system
        # For now, allow any assigned approver
        return str(approval_request.assigned_to) == approver_id
    
    async def _update_upgrade_run_status(
        self,
        approval_request: ApprovalRequest,
        decision: ApprovalStatus
    ):
        """Update upgrade run status based on approval decision"""
        
        if decision == ApprovalStatus.APPROVED:
            new_stage = "APPROVED"
            new_status = "PENDING"
        elif decision == ApprovalStatus.REJECTED:
            new_stage = "REJECTED"
            new_status = "FAILED"
        else:
            return  # No status change for other decisions
        
        await self.db.execute(
            update(UpgradeRun)
            .where(UpgradeRun.id == approval_request.run_id)
            .values(stage=new_stage, status=new_status, updated_at=datetime.now())
        )
        await self.db.commit()
    
    async def _trigger_post_approval_workflow(
        self,
        approval_request: ApprovalRequest,
        decision: ApprovalStatus
    ) -> Dict[str, Any]:
        """Trigger next workflow step after approval decision"""
        
        if decision == ApprovalStatus.APPROVED:
            # Check if there are conditions
            conditions = approval_request.conditions or []
            if conditions:
                return await self._handle_conditional_approval(approval_request, conditions)
            else:
                return await self._handle_unconditional_approval(approval_request)
        
        elif decision == ApprovalStatus.REJECTED:
            return await self._handle_rejection(approval_request)
        
        return {"next_steps": []}
    
    async def _handle_conditional_approval(
        self,
        approval_request: ApprovalRequest,
        conditions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Handle conditional approval with specific conditions"""
        
        next_steps = []
        
        for condition in conditions:
            condition_type = condition.get("type")
            
            if condition_type == "staging_validation":
                next_steps.append({
                    "step": "conditional_staging",
                    "title": "Conditional Staging Deployment",
                    "description": condition.get("description", "Deploy to staging with additional validation"),
                    "automated": True,
                    "conditions": condition.get("parameters", {})
                })
            
            elif condition_type == "limited_rollout":
                next_steps.append({
                    "step": "limited_rollout",
                    "title": "Limited Production Rollout",
                    "description": condition.get("description", "Deploy to limited production subset"),
                    "automated": False,
                    "conditions": condition.get("parameters", {})
                })
            
            elif condition_type == "monitoring_period":
                next_steps.append({
                    "step": "monitoring_period",
                    "title": "Extended Monitoring Period",
                    "description": condition.get("description", "Monitor for specified period before full rollout"),
                    "automated": True,
                    "conditions": condition.get("parameters", {})
                })
        
        return {"next_steps": next_steps}
    
    async def _handle_unconditional_approval(self, approval_request: ApprovalRequest) -> Dict[str, Any]:
        """Handle unconditional approval"""
        
        return {
            "next_steps": [
                {
                    "step": "staging_deployment",
                    "title": "Deploy to Staging",
                    "description": "Deploy to staging environment for final validation",
                    "automated": True
                },
                {
                    "step": "production_deployment",
                    "title": "Production Deployment",
                    "description": "Deploy to production environment",
                    "automated": True
                }
            ]
        }
    
    async def _handle_rejection(self, approval_request: ApprovalRequest) -> Dict[str, Any]:
        """Handle approval rejection"""
        
        return {
            "next_steps": [
                {
                    "step": "address_concerns",
                    "title": "Address Approval Concerns",
                    "description": "Address the concerns raised in the rejection",
                    "automated": False
                },
                {
                    "step": "resubmit_approval",
                    "title": "Resubmit for Approval",
                    "description": "Resubmit the upgrade for approval after addressing concerns",
                    "automated": False
                }
            ]
        }
    
    async def _find_escalation_target(self, approval_request: ApprovalRequest) -> Optional[str]:
        """Find appropriate escalation target"""
        
        # This would integrate with organizational hierarchy
        # For now, return None
        return None
    
    def _format_approval_request(self, request: ApprovalRequest) -> Dict[str, Any]:
        """Format approval request for API response"""
        
        return {
            "id": str(request.id),
            "run_id": str(request.run_id),
            "approval_type": request.approval_type,
            "status": request.status,
            "priority": request.priority,
            "title": request.title,
            "description": request.description,
            "risk_assessment": request.risk_assessment,
            "validation_results": request.validation_results,
            "conditions": request.conditions,
            "requester": {
                "id": str(request.requester.id),
                "name": request.requester.full_name,
                "email": request.requester.email
            } if request.requester else None,
            "assignee": {
                "id": str(request.assignee.id),
                "name": request.assignee.full_name,
                "email": request.assignee.email
            } if request.assignee else None,
            "approver": {
                "id": str(request.approver.id),
                "name": request.approver.full_name,
                "email": request.approver.email
            } if request.approver else None,
            "approval_comments": request.approval_comments,
            "created_at": request.created_at.isoformat(),
            "expires_at": request.expires_at.isoformat() if request.expires_at else None,
            "approved_at": request.approved_at.isoformat() if request.approved_at else None,
            "job": {
                "id": str(request.run.job.id),
                "name": request.run.job.name,
                "current_version": request.run.job.current_version,
                "target_version": request.run.target_version
            } if request.run and request.run.job else None
        }
    
    async def _cache_approval_request(self, request: ApprovalRequest):
        """Cache approval request for quick access"""
        
        await redis_service.set(
            f"approval_request:{request.id}",
            json.dumps(self._format_approval_request(request)),
            expire=86400  # 24 hours
        )
    
    async def _notify_approval_request_created(self, request: ApprovalRequest):
        """Send notification about new approval request"""
        
        if request.assigned_to:
            await notification_service.notify_approval_request_created(
                request_id=str(request.id),
                assignee_id=str(request.assigned_to),
                job_name=request.run.job.name if request.run else "Unknown",
                priority=request.priority,
                expires_at=request.expires_at
            )
    
    async def _notify_approval_decision(self, request: ApprovalRequest, decision: ApprovalStatus):
        """Send notification about approval decision"""
        
        await notification_service.notify_approval_decision(
            request_id=str(request.id),
            decision=decision.value,
            approver_id=str(request.approved_by),
            requester_id=str(request.requested_by),
            job_name=request.run.job.name if request.run else "Unknown"
        )
    
    async def _notify_escalation(self, request: ApprovalRequest, reason: str):
        """Send notification about request escalation"""
        
        if request.assigned_to:
            await notification_service.notify_approval_escalation(
                request_id=str(request.id),
                escalated_to=str(request.assigned_to),
                reason=reason,
                job_name=request.run.job.name if request.run else "Unknown"
            )
    
    async def _get_approval_request(self, request_id: str) -> Optional[ApprovalRequest]:
        """Get approval request by ID"""
        
        result = await self.db.execute(
            select(ApprovalRequest)
            .options(
                selectinload(ApprovalRequest.run).selectinload(UpgradeRun.job),
                selectinload(ApprovalRequest.requester),
                selectinload(ApprovalRequest.assignee),
                selectinload(ApprovalRequest.approver)
            )
            .where(ApprovalRequest.id == request_id)
        )
        return result.scalar_one_or_none()
    
    async def _get_upgrade_run(self, run_id: str) -> Optional[UpgradeRun]:
        """Get upgrade run with job"""
        
        result = await self.db.execute(
            select(UpgradeRun)
            .options(selectinload(UpgradeRun.job))
            .where(UpgradeRun.id == run_id)
        )
        return result.scalar_one_or_none()