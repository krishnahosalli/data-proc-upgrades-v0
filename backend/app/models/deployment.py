"""Production deployment tracking models"""

from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Boolean, Integer, Float
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from datetime import datetime
from enum import Enum

from app.core.database import Base

class DeploymentStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    DEPLOYED = "deployed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    CANCELLED = "cancelled"

class DeploymentStrategy(str, Enum):
    BLUE_GREEN = "blue_green"
    CANARY = "canary"
    ROLLING = "rolling"
    RECREATE = "recreate"

class ProductionDeployment(Base):
    __tablename__ = "production_deployments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("upgrade_runs.id", ondelete="CASCADE"), nullable=False)
    deployment_name = Column(String(255), nullable=False)
    
    # Deployment configuration
    strategy = Column(String(50), nullable=False, default=DeploymentStrategy.BLUE_GREEN.value)
    target_environment = Column(String(100), nullable=False)
    cluster_name = Column(String(255), nullable=False)
    region = Column(String(100), nullable=False)
    
    # Status and progress
    status = Column(String(50), default=DeploymentStatus.PENDING.value)
    progress_percentage = Column(Float, default=0.0)
    current_phase = Column(String(100), nullable=True)
    
    # Deployment details
    deployed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    deployment_config = Column(JSONB, nullable=True)
    infrastructure_config = Column(JSONB, nullable=True)
    
    # Monitoring and validation
    health_check_config = Column(JSONB, nullable=True)
    rollback_config = Column(JSONB, nullable=True)
    monitoring_config = Column(JSONB, nullable=True)
    
    # Results and logs
    deployment_logs = Column(JSONB, nullable=True)
    validation_results = Column(JSONB, nullable=True)
    performance_metrics = Column(JSONB, nullable=True)
    error_details = Column(JSONB, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    run = relationship("UpgradeRun", back_populates="production_deployments")
    deployer = relationship("User", foreign_keys=[deployed_by])
    rollback_deployments = relationship("DeploymentRollback", back_populates="deployment")

class DeploymentPhase(Base):
    __tablename__ = "deployment_phases"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    deployment_id = Column(UUID(as_uuid=True), ForeignKey("production_deployments.id", ondelete="CASCADE"), nullable=False)
    phase_name = Column(String(100), nullable=False)
    phase_order = Column(Integer, nullable=False)
    
    # Phase status
    status = Column(String(50), default="pending")
    progress_percentage = Column(Float, default=0.0)
    
    # Phase configuration
    phase_config = Column(JSONB, nullable=True)
    validation_criteria = Column(JSONB, nullable=True)
    
    # Results
    phase_logs = Column(JSONB, nullable=True)
    validation_results = Column(JSONB, nullable=True)
    error_details = Column(JSONB, nullable=True)
    
    # Timestamps
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    deployment = relationship("ProductionDeployment", back_populates="phases")

class DeploymentRollback(Base):
    __tablename__ = "deployment_rollbacks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    deployment_id = Column(UUID(as_uuid=True), ForeignKey("production_deployments.id", ondelete="CASCADE"), nullable=False)
    
    # Rollback details
    rollback_reason = Column(Text, nullable=False)
    rollback_type = Column(String(50), nullable=False)  # manual, automatic, health_check
    initiated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Rollback configuration
    rollback_config = Column(JSONB, nullable=True)
    target_version = Column(String(100), nullable=True)
    
    # Status and results
    status = Column(String(50), default="pending")
    rollback_logs = Column(JSONB, nullable=True)
    validation_results = Column(JSONB, nullable=True)
    error_details = Column(JSONB, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    deployment = relationship("ProductionDeployment", back_populates="rollback_deployments")
    initiator = relationship("User", foreign_keys=[initiated_by])

# Add relationships to existing models
ProductionDeployment.phases = relationship("DeploymentPhase", back_populates="deployment", cascade="all, delete-orphan")
