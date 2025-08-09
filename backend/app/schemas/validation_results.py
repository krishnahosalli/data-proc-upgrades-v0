"""Pydantic schemas for validation results and approval workflows"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

class ValidationScores(BaseModel):
    test_data_score: float = Field(..., ge=0, le=100)
    historical_data_score: float = Field(..., ge=0, le=100)
    schema_compatibility_score: float = Field(..., ge=0, le=100)
    business_rules_score: float = Field(..., ge=0, le=100)
    performance_score: float = Field(..., ge=0, le=100)

class RiskAssessment(BaseModel):
    level: str = Field(..., description="Risk level: low, medium, high, critical")
    factors: List[str] = Field(default_factory=list)
    score_breakdown: Dict[str, float] = Field(default_factory=dict)
    mitigation_required: bool = False
    manual_review_required: bool = False

class ValidationSummary(BaseModel):
    total_validations: int
    passed_validations: int
    failed_validations: int
    validation_details: List[Dict[str, Any]] = Field(default_factory=list)

class NextStep(BaseModel):
    step: str
    title: str
    description: str
    automated: bool
    estimated_duration: Optional[str] = None
    conditions: Optional[Dict[str, Any]] = None

class ValidationAnalysisResponse(BaseModel):
    run_id: str
    overall_score: float = Field(..., ge=0, le=100)
    individual_scores: ValidationScores
    risk_assessment: RiskAssessment
    deployment_decision: str
    validation_summary: ValidationSummary
    recommendations: List[str] = Field(default_factory=list)
    next_steps: List[NextStep] = Field(default_factory=list)
    analyzed_at: str
    requires_approval: bool

class ApprovalCondition(BaseModel):
    type: str = Field(..., description="Type of condition: staging_validation, limited_rollout, monitoring_period")
    description: str
    parameters: Dict[str, Any] = Field(default_factory=dict)

class CreateApprovalRequest(BaseModel):
    run_id: str
    approval_type: str = Field(..., description="Type of approval: technical_review, business_approval, security_review, compliance_review")
    validation_analysis: Dict[str, Any]
    assigned_to: Optional[str] = None

class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(..., description="Decision: approved, rejected")
    comments: Optional[str] = None
    conditions: Optional[List[ApprovalCondition]] = None

class UserInfo(BaseModel):
    id: str
    name: str
    email: str

class JobInfo(BaseModel):
    id: str
    name: str
    current_version: Optional[str]
    target_version: str

class ApprovalRequestResponse(BaseModel):
    id: str
    run_id: str
    approval_type: str
    status: str
    priority: str
    title: str
    description: str
    risk_assessment: Optional[Dict[str, Any]]
    validation_results: Optional[Dict[str, Any]]
    conditions: Optional[List[Dict[str, Any]]]
    requester: Optional[UserInfo]
    assignee: Optional[UserInfo]
    approver: Optional[UserInfo]
    approval_comments: Optional[str]
    created_at: str
    expires_at: Optional[str]
    approved_at: Optional[str]
    job: Optional[JobInfo]

class ApprovalHistoryResponse(BaseModel):
    id: str
    approval_type: str
    status: str
    priority: str
    title: str
    requester: Optional[UserInfo]
    assignee: Optional[UserInfo]
    approver: Optional[UserInfo]
    approval_comments: Optional[str]
    created_at: str
    approved_at: Optional[str]
    decision: Optional[str]
