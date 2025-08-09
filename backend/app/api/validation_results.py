"""API endpoints for validation results and approval workflows"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from datetime import datetime, timedelta
import logging

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.models.approval import ApprovalRequest
from app.schemas.validation_results import (
    ValidationAnalysisResponse, ApprovalRequestResponse, ApprovalDecisionRequest,
    CreateApprovalRequest, ApprovalHistoryResponse
)
from app.services.validation_results_service import ValidationResultsService
from app.services.approval_workflow_service import ApprovalWorkflowService, ApprovalType, ApprovalStatus

validation_router = APIRouter()
logger = logging.getLogger(__name__)

@validation_router.get("/runs/{run_id}/analysis", response_model=ValidationAnalysisResponse)
async def get_validation_analysis(
    run_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get validation analysis results for an upgrade run"""
    
    validation_service = ValidationResultsService(db)
    analysis = await validation_service.get_validation_analysis(run_id)
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Validation analysis not found"
        )
    
    return ValidationAnalysisResponse(**analysis)

@validation_router.post("/runs/{run_id}/analyze")
async def analyze_validation_results(
    run_id: str,
    validation_results: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:execute"]))
):
    """Analyze validation results and determine next steps"""
    
    validation_service = ValidationResultsService(db)
    
    try:
        analysis = await validation_service.analyze_validation_results(
            run_id=run_id,
            validation_results=validation_results
        )
        return analysis
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@validation_router.post("/approval-requests", response_model=ApprovalRequestResponse)
async def create_approval_request(
    request: CreateApprovalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["approvals:create"]))
):
    """Create a new approval request"""
    
    approval_service = ApprovalWorkflowService(db)
    
    try:
        approval_request = await approval_service.create_approval_request(
            run_id=request.run_id,
            approval_type=ApprovalType(request.approval_type),
            requested_by=str(current_user.id),
            validation_analysis=request.validation_analysis,
            assigned_to=request.assigned_to
        )
        
        return ApprovalRequestResponse.model_validate(approval_request)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@validation_router.post("/approval-requests/{request_id}/decision")
async def process_approval_decision(
    request_id: str,
    decision_request: ApprovalDecisionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["approvals:approve"]))
):
    """Process an approval decision"""
    
    approval_service = ApprovalWorkflowService(db)
    
    try:
        result = await approval_service.process_approval_decision(
            request_id=request_id,
            approver_id=str(current_user.id),
            decision=ApprovalStatus(decision_request.decision),
            comments=decision_request.comments,
            conditions=decision_request.conditions
        )
        
        return result
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@validation_router.get("/approval-requests/pending", response_model=List[ApprovalRequestResponse])
async def get_pending_approvals(
    approval_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get pending approval requests for current user"""
    
    approval_service = ApprovalWorkflowService(db)
    
    approval_type_enum = None
    if approval_type:
        try:
            approval_type_enum = ApprovalType(approval_type)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid approval type: {approval_type}"
            )
    
    requests = await approval_service.get_pending_approvals(
        user_id=str(current_user.id),
        approval_type=approval_type_enum
    )
    
    return [ApprovalRequestResponse(**req) for req in requests]

@validation_router.get("/runs/{run_id}/approval-history", response_model=List[ApprovalHistoryResponse])
async def get_approval_history(
    run_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get approval history for an upgrade run"""
    
    approval_service = ApprovalWorkflowService(db)
    history = await approval_service.get_approval_history(run_id)
    
    return [ApprovalHistoryResponse(**item) for item in history]

@validation_router.post("/approval-requests/{request_id}/escalate")
async def escalate_approval_request(
    request_id: str,
    reason: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["approvals:escalate"]))
):
    """Escalate an approval request"""
    
    approval_service = ApprovalWorkflowService(db)
    
    try:
        result = await approval_service.escalate_approval_request(
            request_id=request_id,
            escalated_by=str(current_user.id),
            reason=reason
        )
        
        return result
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@validation_router.get("/approval-requests/analytics")
async def get_approval_analytics(
    time_range: str = Query("30d", description="Time range: 7d, 30d, 90d"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["approvals:view"]))
):
    """Get approval analytics and metrics"""
    
    # Calculate date range
    days_mapping = {"7d": 7, "30d": 30, "90d": 90}
    days = days_mapping.get(time_range, 30)
    start_date = datetime.now() - timedelta(days=days)
    
    approval_service = ApprovalWorkflowService(db)
    
    try:
        # Get all requests in time range
        requests_result = await db.execute(
            select(ApprovalRequest)
            .where(ApprovalRequest.created_at >= start_date)
            .options(selectinload(ApprovalRequest.run))
        )
        requests = requests_result.scalars().all()
        
        total_requests = len(requests)
        if total_requests == 0:
            # Return empty analytics
            return {
                "overview": {
                    "total_requests": 0,
                    "pending_count": 0,
                    "approved_count": 0,
                    "rejected_count": 0,
                    "avg_approval_time": 0,
                    "approval_rate": 0
                },
                "trends": {
                    "weekly_requests": [],
                    "approval_times": [],
                    "approval_rates": []
                },
                "breakdown": {
                    "by_type": {},
                    "by_risk_level": {},
                    "by_approver": []
                },
                "performance": {
                    "sla_compliance": 100,
                    "escalation_rate": 0,
                    "rework_rate": 0,
                    "user_satisfaction": 5.0
                }
            }
        
        # Calculate overview metrics
        pending_count = len([r for r in requests if r.status == "pending"])
        approved_count = len([r for r in requests if r.status == "approved"])
        rejected_count = len([r for r in requests if r.status == "rejected"])
        escalated_count = len([r for r in requests if r.status == "escalated"])
        
        # Calculate average approval time (for completed requests)
        completed_requests = [r for r in requests if r.approved_at and r.created_at]
        avg_approval_time = 0
        if completed_requests:
            total_time = sum(
                (r.approved_at - r.created_at).total_seconds() / 3600 
                for r in completed_requests
            )
            avg_approval_time = round(total_time / len(completed_requests), 1)
        
        approval_rate = round((approved_count / total_requests) * 100, 1) if total_requests > 0 else 0
        
        # Breakdown by type
        type_breakdown = {}
        for request in requests:
            type_key = request.approval_type
            type_breakdown[type_key] = type_breakdown.get(type_key, 0) + 1
        
        # Breakdown by risk level
        risk_breakdown = {"low": 0, "medium": 0, "high": 0}
        for request in requests:
            risk_level = "medium"  # default
            if request.risk_assessment and isinstance(request.risk_assessment, dict):
                risk_level = request.risk_assessment.get("level", "medium")
            risk_breakdown[risk_level] = risk_breakdown.get(risk_level, 0) + 1
        
        # Approver performance (mock data for now)
        approver_performance = [
            {"name": "Senior Engineer A", "count": approved_count // 3, "avg_time": avg_approval_time * 0.8},
            {"name": "Tech Lead B", "count": approved_count // 3, "avg_time": avg_approval_time * 1.1},
            {"name": "Principal Engineer C", "count": approved_count // 3, "avg_time": avg_approval_time * 0.9},
        ]
        
        # Performance metrics
        sla_compliance = 85  # Mock: percentage meeting SLA
        escalation_rate = round((escalated_count / total_requests) * 100, 1) if total_requests > 0 else 0
        rework_rate = 5  # Mock: percentage requiring rework
        user_satisfaction = 4.2  # Mock: user satisfaction score
        
        return {
            "overview": {
                "total_requests": total_requests,
                "pending_count": pending_count,
                "approved_count": approved_count,
                "rejected_count": rejected_count,
                "avg_approval_time": avg_approval_time,
                "approval_rate": approval_rate
            },
            "trends": {
                "weekly_requests": [
                    {"week": "Week 1", "count": total_requests // 4},
                    {"week": "Week 2", "count": total_requests // 3},
                    {"week": "Week 3", "count": total_requests // 3},
                    {"week": "Week 4", "count": total_requests // 4}
                ],
                "approval_times": [
                    {"date": "2024-01-01", "avg_time": avg_approval_time * 1.2},
                    {"date": "2024-01-15", "avg_time": avg_approval_time * 0.9},
                    {"date": "2024-02-01", "avg_time": avg_approval_time}
                ],
                "approval_rates": [
                    {"month": "Jan", "rate": approval_rate * 0.9},
                    {"month": "Feb", "rate": approval_rate}
                ]
            },
            "breakdown": {
                "by_type": type_breakdown,
                "by_risk_level": risk_breakdown,
                "by_approver": approver_performance
            },
            "performance": {
                "sla_compliance": sla_compliance,
                "escalation_rate": escalation_rate,
                "rework_rate": rework_rate,
                "user_satisfaction": user_satisfaction
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch analytics: {str(e)}"
        )

@validation_router.get("/approval-requests/stats")
async def get_approval_stats():
    """
    Get approval request statistics
    """
    try:
        # Mock approval stats - replace with real database query
        stats = {
            "total_requests": 47,
            "pending_requests": 12,
            "approved_requests": 31,
            "rejected_requests": 4,
            "approval_rate": 88.6,
            "avg_approval_time": "2.4 hours",
            "pending_by_priority": {
                "high": 3,
                "medium": 6,
                "low": 3
            },
            "recent_activity": [
                {
                    "id": "req-001",
                    "job_name": "Spark 2.4 to 3.0 Migration",
                    "status": "approved",
                    "approver": "John Smith",
                    "timestamp": (datetime.utcnow() - timedelta(hours=2)).isoformat()
                },
                {
                    "id": "req-002",
                    "job_name": "Hadoop Cluster Upgrade",
                    "status": "pending",
                    "requested_by": "Alice Johnson",
                    "timestamp": (datetime.utcnow() - timedelta(hours=4)).isoformat()
                }
            ],
            "approval_trends": {
                "last_7_days": [12, 15, 8, 11, 9, 14, 16],
                "last_30_days_total": 284
            }
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get approval stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get approval stats: {str(e)}")

@validation_router.get("/approval-requests/pending")
async def get_pending_approval_requests():
    """
    Get pending approval requests
    """
    try:
        # Mock pending requests - replace with real database query
        pending_requests = [
            {
                "id": "req-001",
                "job_id": "job-spark-001",
                "job_name": "Production Spark ETL Upgrade",
                "requested_by": "Alice Johnson",
                "requested_by_email": "alice.johnson@company.com",
                "request_type": "upgrade_approval",
                "priority": "high",
                "current_version": "Spark 2.4",
                "target_version": "Spark 3.0",
                "estimated_risk": "medium",
                "business_impact": "high",
                "created_at": (datetime.utcnow() - timedelta(hours=6)).isoformat(),
                "expires_at": (datetime.utcnow() + timedelta(hours=18)).isoformat(),
                "validation_results": {
                    "syntax_score": 0.95,
                    "dependency_score": 0.88,
                    "semantic_score": 0.92,
                    "performance_score": 0.89,
                    "overall_score": 0.92
                },
                "estimated_downtime": "2 hours",
                "rollback_plan": True,
                "test_coverage": 85.4
            },
            {
                "id": "req-002",
                "job_id": "job-hadoop-002",
                "job_name": "Analytics Hadoop Pipeline",
                "requested_by": "Bob Smith",
                "requested_by_email": "bob.smith@company.com",
                "request_type": "upgrade_approval",
                "priority": "medium",
                "current_version": "Hadoop 2.8",
                "target_version": "Hadoop 3.2",
                "estimated_risk": "high",
                "business_impact": "medium",
                "created_at": (datetime.utcnow() - timedelta(hours=12)).isoformat(),
                "expires_at": (datetime.utcnow() + timedelta(hours=12)).isoformat(),
                "validation_results": {
                    "syntax_score": 0.89,
                    "dependency_score": 0.76,
                    "semantic_score": 0.84,
                    "performance_score": 0.81,
                    "overall_score": 0.83
                },
                "estimated_downtime": "4 hours",
                "rollback_plan": True,
                "test_coverage": 72.1
            },
            {
                "id": "req-003",
                "job_id": "job-dataproc-003",
                "job_name": "Staging Dataproc Test",
                "requested_by": "Carol Davis",
                "requested_by_email": "carol.davis@company.com",
                "request_type": "upgrade_approval",
                "priority": "low",
                "current_version": "Dataproc 1.5",
                "target_version": "Dataproc 2.0",
                "estimated_risk": "low",
                "business_impact": "low",
                "created_at": (datetime.utcnow() - timedelta(hours=24)).isoformat(),
                "expires_at": (datetime.utcnow() + timedelta(hours=48)).isoformat(),
                "validation_results": {
                    "syntax_score": 0.97,
                    "dependency_score": 0.94,
                    "semantic_score": 0.96,
                    "performance_score": 0.93,
                    "overall_score": 0.96
                },
                "estimated_downtime": "30 minutes",
                "rollback_plan": True,
                "test_coverage": 91.8
            }
        ]
        
        return {
            "success": True,
            "pending_requests": pending_requests,
            "total_count": len(pending_requests)
        }
        
    except Exception as e:
        logger.error(f"Failed to get pending requests: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get pending requests: {str(e)}")

@validation_router.post("/approval-requests/{request_id}/approve")
async def approve_request(request_id: str, approval_data: dict):
    """
    Approve an upgrade request
    """
    try:
        logger.info(f"Approving request {request_id}")
        
        # Mock approval process - replace with real logic
        approval_result = {
            "id": request_id,
            "status": "approved",
            "approved_by": approval_data.get("approver", "System"),
            "approved_at": datetime.utcnow().isoformat(),
            "comments": approval_data.get("comments", ""),
            "conditions": approval_data.get("conditions", []),
            "next_steps": [
                "Begin upgrade process",
                "Monitor system performance",
                "Validate upgrade completion"
            ]
        }
        
        return {
            "success": True,
            "approval": approval_result,
            "message": "Request approved successfully"
        }
        
    except Exception as e:
        logger.error(f"Failed to approve request {request_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to approve request: {str(e)}")

@validation_router.post("/approval-requests/{request_id}/reject")
async def reject_request(request_id: str, rejection_data: dict):
    """
    Reject an upgrade request
    """
    try:
        logger.info(f"Rejecting request {request_id}")
        
        # Mock rejection process - replace with real logic
        rejection_result = {
            "id": request_id,
            "status": "rejected",
            "rejected_by": rejection_data.get("rejector", "System"),
            "rejected_at": datetime.utcnow().isoformat(),
            "reason": rejection_data.get("reason", ""),
            "comments": rejection_data.get("comments", ""),
            "recommendations": rejection_data.get("recommendations", [])
        }
        
        return {
            "success": True,
            "rejection": rejection_result,
            "message": "Request rejected"
        }
        
    except Exception as e:
        logger.error(f"Failed to reject request {request_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to reject request: {str(e)}")

@validation_router.get("/results/{job_id}")
async def get_validation_results(job_id: str):
    """
    Get validation results for a specific job
    """
    try:
        # Mock validation results - replace with real database query
        validation_results = {
            "job_id": job_id,
            "validation_id": f"val-{job_id}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            "status": "completed",
            "created_at": (datetime.utcnow() - timedelta(hours=1)).isoformat(),
            "completed_at": datetime.utcnow().isoformat(),
            "overall_score": 0.92,
            "scores": {
                "syntax_validation": 0.95,
                "dependency_analysis": 0.88,
                "semantic_analysis": 0.92,
                "performance_validation": 0.89,
                "security_validation": 0.94
            },
            "issues": [
                {
                    "type": "warning",
                    "category": "dependency",
                    "message": "Deprecated API usage detected in spark.sql.functions",
                    "file": "etl_pipeline.py",
                    "line": 42,
                    "severity": "medium"
                },
                {
                    "type": "error",
                    "category": "syntax",
                    "message": "Unsupported configuration parameter",
                    "file": "spark_config.py",
                    "line": 15,
                    "severity": "high"
                }
            ],
            "recommendations": [
                "Update deprecated API calls before upgrade",
                "Test configuration changes in staging environment",
                "Consider gradual rollout strategy"
            ],
            "test_results": {
                "total_tests": 156,
                "passed_tests": 148,
                "failed_tests": 8,
                "success_rate": 0.949
            }
        }
        
        return validation_results
        
    except Exception as e:
        logger.error(f"Failed to get validation results for job {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get validation results: {str(e)}")
