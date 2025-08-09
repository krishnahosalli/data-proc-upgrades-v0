from typing import List, Optional
from datetime import datetime

class NotificationService:
    async def _send_notification(
        self,
        notification_type: str,
        title: str,
        message: str,
        recipients: List[str],
        metadata: dict
    ):
        # Placeholder for sending notification logic
        pass

    async def notify_production_deployment_started(
        self,
        deployment_id: str,
        job_name: str,
        deployer_id: str,
        target_environment: str
    ):
        """Notify about production deployment start"""
        
        message = f"🚀 Production deployment started for {job_name} to {target_environment}"
        
        await self._send_notification(
            notification_type="production_deployment_started",
            title="Production Deployment Started",
            message=message,
            recipients=[deployer_id],
            metadata={
                "deployment_id": deployment_id,
                "job_name": job_name,
                "target_environment": target_environment
            }
        )

    async def notify_deployment_promoted(
        self,
        deployment_id: str,
        job_name: str,
        promoted_by: str,
        from_phase: str,
        to_phase: str
    ):
        """Notify about deployment promotion"""
        
        message = f"✅ Deployment for {job_name} promoted from {from_phase} to {to_phase}"
        
        await self._send_notification(
            notification_type="deployment_promoted",
            title="Deployment Promoted",
            message=message,
            recipients=[promoted_by],
            metadata={
                "deployment_id": deployment_id,
                "job_name": job_name,
                "from_phase": from_phase,
                "to_phase": to_phase
            }
        )

    async def notify_deployment_rollback(
        self,
        deployment_id: str,
        job_name: str,
        initiated_by: str,
        reason: str,
        rollback_type: str
    ):
        """Notify about deployment rollback"""
        
        message = f"⚠️ Rollback initiated for {job_name} deployment. Reason: {reason}"
        
        await self._send_notification(
            notification_type="deployment_rollback",
            title="Deployment Rollback",
            message=message,
            recipients=[initiated_by],
            metadata={
                "deployment_id": deployment_id,
                "job_name": job_name,
                "reason": reason,
                "rollback_type": rollback_type
            }
        )

    async def notify_validation_complete(
        self,
        run_id: str,
        job_name: str,
        validation_score: float,
        overall_passed: bool,
        recipients: List[str]
    ):
        """Notify about validation completion"""
        
        status_emoji = "✅" if overall_passed else "❌"
        status_text = "passed" if overall_passed else "failed"
        
        message = f"{status_emoji} Validation {status_text} for {job_name} (Score: {validation_score:.1f}%)"
        
        await self._send_notification(
            notification_type="validation_complete",
            title="Validation Complete",
            message=message,
            recipients=recipients,
            metadata={
                "run_id": run_id,
                "job_name": job_name,
                "validation_score": validation_score,
                "overall_passed": overall_passed
            }
        )

    async def notify_approval_request_created(
        self,
        request_id: str,
        assignee_id: str,
        job_name: str,
        priority: str,
        expires_at: Optional[datetime] = None
    ):
        """Notify about new approval request"""
        
        priority_emoji = {"low": "🔵", "medium": "🟡", "high": "🟠", "critical": "🔴"}.get(priority, "🟡")
        expiry_text = f" (expires {expires_at.strftime('%Y-%m-%d %H:%M')})" if expires_at else ""
        
        message = f"{priority_emoji} New approval request for {job_name}{expiry_text}"
        
        await self._send_notification(
            notification_type="approval_request_created",
            title="New Approval Request",
            message=message,
            recipients=[assignee_id],
            metadata={
                "request_id": request_id,
                "job_name": job_name,
                "priority": priority,
                "expires_at": expires_at.isoformat() if expires_at else None
            }
        )

    async def notify_approval_decision(
        self,
        request_id: str,
        decision: str,
        approver_id: str,
        requester_id: str,
        job_name: str
    ):
        """Notify about approval decision"""
        
        decision_emoji = {"approved": "✅", "rejected": "❌", "expired": "⏰"}.get(decision, "❓")
        
        message = f"{decision_emoji} Approval request for {job_name} has been {decision}"
        
        await self._send_notification(
            notification_type="approval_decision",
            title="Approval Decision",
            message=message,
            recipients=[requester_id],
            metadata={
                "request_id": request_id,
                "decision": decision,
                "approver_id": approver_id,
                "job_name": job_name
            }
        )

    async def notify_approval_escalation(
        self,
        request_id: str,
        escalated_to: str,
        reason: str,
        job_name: str
    ):
        """Notify about approval escalation"""
        
        message = f"🔺 Approval request for {job_name} has been escalated. Reason: {reason}"
        
        await self._send_notification(
            notification_type="approval_escalation",
            title="Approval Escalated",
            message=message,
            recipients=[escalated_to],
            metadata={
                "request_id": request_id,
                "reason": reason,
                "job_name": job_name
            }
        )
