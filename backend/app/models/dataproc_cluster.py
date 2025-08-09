"""Dataproc cluster models for real discovery data"""

from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, DECIMAL, Date
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from app.core.database import Base


class DataprocCluster(Base):
    __tablename__ = "dataproc_clusters"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Core cluster identification
    dp_region = Column(String(50), index=True)
    dp_project_id = Column(String(100), index=True)
    dp_cluster_name = Column(String(255), index=True)
    dp_cluster_name_prefix = Column(String(100))
    dp_cluster_create_request_cluster_uuid = Column(String(100))
    dp_cluster_creator = Column(String(255))
    drvd_cluster_key = Column(String(500), unique=True)
    
    # Application/Job labeling
    dp_label_app_id = Column(String(100), index=True)
    dp_label_app_name = Column(String(255))
    dp_label_wf_name = Column(String(255))
    dp_label_wf_id = Column(String(100))
    dp_label_job_name = Column(String(255))
    dp_label_job_id = Column(String(100))
    dp_label_operator_id = Column(String(100))
    dp_label_gcp_uid = Column(String(100))
    dp_label_platform = Column(String(100))
    dp_label_sched_type = Column(String(100))
    
    # Version and image information
    dp_image_uri = Column(String(500))
    dp_image_version = Column(String(50), index=True)  # Key field for upgrade targeting
    dp_init_action_count = Column(Integer)
    
    # Infrastructure configuration
    dp_master_machine_type = Column(String(100))
    dp_master_cores = Column(Integer)
    dp_master_memory_gb = Column(DECIMAL(10, 2))
    dp_master_bootdisk_gb = Column(Integer)
    dp_master_bootdisk_type = Column(String(50))
    dp_master_lssd_count = Column(Integer)
    dp_master_lssd_interface = Column(String(50))
    
    dp_worker_machine_type = Column(String(100))
    dp_worker_instances = Column(Integer)
    dp_worker_cores = Column(Integer)
    dp_worker_memory_gb = Column(DECIMAL(10, 2))
    dp_worker_bootdisk_gb = Column(Integer)
    dp_worker_bootdisk_type = Column(String(50))
    dp_worker_lssd_count = Column(Integer)
    dp_worker_lssd_interface = Column(String(50))
    
    # Scaling configuration
    dp_is_auto_scaling = Column(Boolean, default=False)
    dp_auto_scaling_policy_uri = Column(String(500))
    
    # Timestamps and lifecycle
    dp_cluster_create_request_day = Column(Date)
    dp_cluster_create_request_time_stamp = Column(DateTime(timezone=True))
    dp_cluster_create_response_time_stamp = Column(DateTime(timezone=True))
    dp_delete_request_day = Column(Date)
    dp_delete_request_time_stamp = Column(DateTime(timezone=True))
    is_dp_alive = Column(Boolean, default=True, index=True)
    
    # Status information
    dp_cluster_create_status = Column(String(50))
    dp_cluster_create_status_code = Column(Integer)
    dp_cluster_create_status_message = Column(Text)
    
    # Performance and efficiency metrics
    dp_duration_secs = Column(Integer)
    dp_creation_duration_secs = Column(Integer)
    dp_uptime_duration_secs = Column(Integer)
    dp_vcores = Column(Integer)
    dp_vcore_secs = Column(Integer)  # Using Integer for BIGINT
    dp_memory_gb = Column(DECIMAL(10, 2))
    dp_memory_gb_secs = Column(Integer)  # Using Integer for BIGINT
    
    # Derived efficiency metrics
    drvd_cluster_type = Column(String(50), index=True)
    drvd_opinion = Column(String(50), index=True)
    drvd_current_efficiency_vcores = Column(DECIMAL(10, 4))
    drvd_current_efficiency_memory = Column(DECIMAL(10, 4))
    drvd_current_efficiency_min_disk = Column(DECIMAL(10, 4))
    drvd_current_efficiency_max_disk = Column(DECIMAL(10, 4))
    drvd_cluster_idle_duration_secs = Column(Integer)
    
    # Optimization eligibility
    drvd_ac_eligible = Column(String(10))  # AC = Auto-Configuration
    drvd_oc_eligible = Column(String(10))  # OC = Over-Configuration  
    drvd_as_eligible = Column(String(10))  # AS = Auto-Scaling
    
    # Application workload information
    dp_submit_spark_main_classes = Column(Text)
    dp_submit_job_count = Column(Integer)
    yarn_app_types = Column(String(255))
    yarn_apps = Column(Integer)
    yarn_app_states = Column(String(255))
    
    # Spark configuration details
    spark_job_types = Column(String(255))
    spark_config_count = Column(Integer)
    sample_spark_config = Column(Text)
    spark_driver_memory_mb = Column(Integer)
    spark_executor_instances = Column(Integer)
    spark_executor_cores = Column(Integer)
    spark_executor_memory_mb = Column(Integer)
    spark_dynamicallocation_enabled = Column(Boolean)
    
    # Billing information
    billing_subtotal = Column(DECIMAL(12, 4))
    billing_cpu_details = Column(Text)
    billing_ram_details = Column(Text)
    billing_disk_details = Column(Text)
    
    # Metadata and timestamps
    last_refreshed_at = Column(DateTime(timezone=True), default=func.now())
    created_at = Column(DateTime(timezone=True), default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<DataprocCluster {self.dp_cluster_name} ({self.dp_image_version})>"

    @property
    def total_vcores(self) -> int:
        """Calculate total vCPUs across master and workers"""
        master_cores = self.dp_master_cores or 0
        worker_cores = (self.dp_worker_cores or 0) * (self.dp_worker_instances or 0)
        return master_cores + worker_cores

    @property
    def total_memory_gb(self) -> float:
        """Calculate total memory across master and workers"""
        master_memory = float(self.dp_master_memory_gb or 0)
        worker_memory = float(self.dp_worker_memory_gb or 0) * (self.dp_worker_instances or 0)
        return master_memory + worker_memory

    @property
    def cluster_cost_per_hour(self) -> float:
        """Estimate hourly cost based on billing data"""
        if self.billing_subtotal and self.dp_uptime_duration_secs:
            hours = self.dp_uptime_duration_secs / 3600
            return float(self.billing_subtotal) / hours if hours > 0 else 0
        return 0

    @property
    def efficiency_score(self) -> float:
        """Combined efficiency score (0-100)"""
        cpu_eff = float(self.drvd_current_efficiency_vcores or 0)
        mem_eff = float(self.drvd_current_efficiency_memory or 0)
        return (cpu_eff + mem_eff) / 2 if cpu_eff > 0 and mem_eff > 0 else 0

    @property
    def upgrade_priority_score(self) -> int:
        """Calculate upgrade priority score (higher = more urgent)"""
        score = 0
        
        # Version age penalty
        version_penalties = {
            '1-5': 100,  # Critical - very old
            '2-0': 50,   # High priority
            '2-1': 20,   # Medium priority
            '3-0': 5,    # Low priority
            '3-1': 0     # Current
        }
        score += version_penalties.get(self.dp_image_version, 0)
        
        # Cost impact (higher cost = higher priority)
        if self.billing_subtotal:
            cost = float(self.billing_subtotal)
            if cost > 10: score += 30
            elif cost > 5: score += 20
            elif cost > 1: score += 10
        
        # Efficiency penalty (lower efficiency = higher priority)
        eff_score = self.efficiency_score
        if eff_score < 40: score += 30
        elif eff_score < 60: score += 20
        elif eff_score < 80: score += 10
        
        # Active cluster bonus
        if self.is_dp_alive: score += 20
        
        return score

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            'id': str(self.id),
            'cluster_name': self.dp_cluster_name,
            'project_id': self.dp_project_id,
            'region': self.dp_region,
            'current_version': self.dp_image_version,
            'app_id': self.dp_label_app_id,
            'app_name': self.dp_label_app_name,
            'cluster_type': self.drvd_cluster_type,
            'opinion': self.drvd_opinion,
            'is_alive': self.is_dp_alive,
            'total_vcores': self.total_vcores,
            'total_memory_gb': self.total_memory_gb,
            'efficiency_score': self.efficiency_score,
            'upgrade_priority_score': self.upgrade_priority_score,
            'cost_per_hour': self.cluster_cost_per_hour,
            'auto_scaling_enabled': self.dp_is_auto_scaling,
            'worker_instances': self.dp_worker_instances,
            'spark_main_classes': self.dp_submit_spark_main_classes,
            'last_refreshed_at': self.last_refreshed_at.isoformat() if self.last_refreshed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class DataprocVersionMapping(Base):
    __tablename__ = "dataproc_version_mappings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Version information
    current_version = Column(String(50), nullable=False, index=True)
    target_version = Column(String(50), nullable=False)
    
    # Upgrade priority and risk assessment
    upgrade_priority = Column(String(20), nullable=False, index=True)  # CRITICAL, HIGH, MEDIUM, LOW
    upgrade_complexity = Column(String(20), nullable=False)  # SIMPLE, MODERATE, COMPLEX, RISKY
    
    # Compatibility and requirements
    breaking_changes = Column(Boolean, default=False)
    requires_manual_review = Column(Boolean, default=False)
    min_cluster_age_days = Column(Integer, default=0)
    
    # Configuration
    is_active = Column(Boolean, default=True, index=True)
    auto_upgrade_eligible = Column(Boolean, default=True)
    
    # Documentation
    upgrade_notes = Column(Text)
    compatibility_notes = Column(Text)
    testing_requirements = Column(Text)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    created_by = Column(String(255))

    def __repr__(self):
        return f"<VersionMapping {self.current_version} -> {self.target_version} ({self.upgrade_priority})>"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            'id': str(self.id),
            'current_version': self.current_version,
            'target_version': self.target_version,
            'upgrade_priority': self.upgrade_priority,
            'upgrade_complexity': self.upgrade_complexity,
            'breaking_changes': self.breaking_changes,
            'requires_manual_review': self.requires_manual_review,
            'auto_upgrade_eligible': self.auto_upgrade_eligible,
            'upgrade_notes': self.upgrade_notes,
            'compatibility_notes': self.compatibility_notes,
            'is_active': self.is_active
        }
