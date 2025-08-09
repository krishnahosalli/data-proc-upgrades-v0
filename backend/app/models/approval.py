"""Approval workflow models"""

from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from datetime import datetime
from enum import Enum

from app.core.database import Base

class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    ESCALATED = "escalated"

class ApprovalType(str, Enum):
    TECHNICAL_REVIEW = "technical_review"
    BUSINESS_APPROVAL = "business_approval"
    SECURITY_REVIEW = "security_review"
    COMPLIANCE_REVIEW = "compliance_review"

class ApprovalRequest(Base):
    __tablename__ = "approval_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("upgrade_runs.id", ondelete="CASCADE"), nullable=False)
    approval_type = Column(String(50), nullable=False)
    status = Column(String(20), default=ApprovalStatus.PENDING.value)
    
    # Approval details
    requested_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    assigned_to = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    priority = Column(String(20), default="medium")
    
    # Content
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    risk_assessment = Column(JSONB, nullable=True)
    validation_results = Column(JSONB, nullable=True)
    
    # Approval decision
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approval_decision = Column(String(20), nullable=True)
    approval_comments = Column(Text, nullable=True)
    conditions = Column(JSONB, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    run = relationship("UpgradeRun", back_populates="approval_requests")
    requester = relationship("User", foreign_keys=[requested_by])
    assignee = relationship("User", foreign_keys=[assigned_to])
    approver = relationship("User", foreign_keys=[approved_by])

class ApprovalEscalation(Base):
    __tablename__ = "approval_escalations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    original_request_id = Column(UUID(as_uuid=True), ForeignKey("approval_requests.id", ondelete="CASCADE"), nullable=False)
    escalated_request_id = Column(UUID(as_uuid=True), ForeignKey("approval_requests.id", ondelete="CASCADE"), nullable=False)
    escalated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    escalation_reason = Column(Text, nullable=False)
    escalation_level = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    original_request = relationship("ApprovalRequest", foreign_keys=[original_request_id])
    escalated_request = relationship("ApprovalRequest", foreign_keys=[escalated_request_id])
    escalator = relationship("User", foreign_keys=[escalated_by])
