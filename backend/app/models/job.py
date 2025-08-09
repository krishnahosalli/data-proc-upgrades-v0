"""Job-related models"""

from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Integer, JSON, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List, TYPE_CHECKING

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.approval import ApprovalRequest
    from app.models.deployment import ProductionDeployment

class Job(Base):
    __tablename__ = "jobs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Version information
    current_version = Column(String(50), nullable=True)
    target_version = Column(String(50), nullable=True)
    
    # Status and ownership
    status = Column(String(50), nullable=False, default="DISCOVERED", index=True)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Project and team organization
    team = Column(String(100), nullable=True, index=True)
    project = Column(String(100), nullable=True, index=True)
    
    # 🔗 REPOSITORY INFORMATION - ENHANCED
    repository_url = Column(String(500), nullable=True, index=True)
    file_path = Column(String(500), nullable=True)
    repository_branch = Column(String(100), nullable=True, default="main")
    repository_type = Column(String(50), nullable=True)  # github, gitlab, bitbucket, gcs
    repository_status = Column(String(50), nullable=True, default="unknown")  # valid, invalid, unknown
    repository_last_checked = Column(DateTime, nullable=True)
    repository_metadata = Column(JSON, nullable=True, default=dict)
    
    # 🤖 DISCOVERY AND DETECTION METADATA
    discovery_method = Column(String(50), nullable=True)  # manual, auto_dataproc, auto_gcs
    repository_detection_method = Column(String(50), nullable=True)  # auto, manual, hybrid
    repository_detection_confidence = Column(String(10), nullable=True)  # high, medium, low
    auto_detect_repository = Column(Boolean, default=True)
    
    # Job execution and metadata
    last_run_time = Column(DateTime, nullable=True)
    dependencies = Column(JSON, nullable=True, default=list)
    job_metadata = Column(JSON, nullable=True, default=dict)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    owner = relationship("User", back_populates="jobs")
    upgrade_runs = relationship("UpgradeRun", back_populates="job", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Job(id={self.id}, name='{self.name}', status='{self.status}')>"
    
    @property
    def has_repository(self) -> bool:
        """Check if job has a linked repository"""
        return bool(self.repository_url)
    
    @property
    def repository_accessible(self) -> bool:
        """Check if repository is accessible"""
        return self.repository_status == "valid"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert job to dictionary"""
        return {
            'id': str(self.id),
            'name': self.name,
            'description': self.description,
            'current_version': self.current_version,
            'target_version': self.target_version,
            'status': self.status,
            'team': self.team,
            'project': self.project,
            'repository_url': self.repository_url,
            'file_path': self.file_path,
            'repository_branch': self.repository_branch,
            'repository_type': self.repository_type,
            'repository_status': self.repository_status,
            'repository_last_checked': self.repository_last_checked.isoformat() if self.repository_last_checked else None,
            'repository_metadata': self.repository_metadata or {},
            'discovery_method': self.discovery_method,
            'repository_detection_method': self.repository_detection_method,
            'repository_detection_confidence': self.repository_detection_confidence,
            'last_run_time': self.last_run_time.isoformat() if self.last_run_time else None,
            'dependencies': self.dependencies or [],
            'job_metadata': self.job_metadata or {},
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class UpgradeRun(Base):
    __tablename__ = "upgrade_runs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    initiated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    target_version = Column(String(50), nullable=False)
    stage = Column(String(50), default="INITIATED")
    status = Column(String(50), default="PENDING")
    llm_upgrade_summary = Column(Text)
    original_code = Column(Text)
    upgraded_code = Column(Text)
    code_diff = Column(Text)
    rationale = Column(Text)
    execution_logs = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    job = relationship("Job", back_populates="upgrade_runs")
    initiator = relationship("User", back_populates="initiated_runs")
    parity_reports = relationship("ParityReport", back_populates="run", cascade="all, delete-orphan")
    pull_requests = relationship("PullRequest", back_populates="run", cascade="all, delete-orphan")
    approval_requests = relationship("ApprovalRequest", back_populates="run", cascade="all, delete-orphan")
    production_deployments = relationship("ProductionDeployment", back_populates="run", cascade="all, delete-orphan")

class ParityReport(Base):
    __tablename__ = "parity_reports"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("upgrade_runs.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(50), default="PENDING")
    data_validation = Column(JSON, default=dict)
    performance_validation = Column(JSON, default=dict)
    failures = Column(JSON, default=list)
    detailed_report = Column(JSON, default=dict)
    report_url = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    run = relationship("UpgradeRun", back_populates="parity_reports")

class PullRequest(Base):
    __tablename__ = "pull_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("upgrade_runs.id", ondelete="CASCADE"), nullable=False)
    repository = Column(String(255), nullable=False)
    branch = Column(String(255), nullable=False)
    pr_number = Column(Integer)
    pr_url = Column(String(500))
    status = Column(String(50), default="DRAFT")
    title = Column(String(255))
    description = Column(Text)
    diff_summary = Column(Text)
    rationale = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    run = relationship("UpgradeRun", back_populates="pull_requests")
