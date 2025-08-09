"""LLM Provider Configuration Model"""

from sqlalchemy import Column, String, Boolean, Float, Integer, Text, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.core.database import Base
import uuid
from datetime import datetime


class LLMProviderConfig(Base):
    """Dynamic LLM provider configuration stored in database"""
    
    __tablename__ = "llm_provider_configs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_name = Column(String(50), unique=True, nullable=False, index=True)  # openai, anthropic, google, groq
    
    # Provider Settings
    is_enabled = Column(Boolean, default=True, nullable=False)
    is_primary = Column(Boolean, default=False, nullable=False)
    is_secondary = Column(Boolean, default=False, nullable=False)
    priority_order = Column(Integer, default=0, nullable=False)  # Lower = higher priority
    
    # Model Configuration
    model_name = Column(String(100), nullable=False)
    max_tokens = Column(Integer, default=4000, nullable=False)
    temperature = Column(Float, default=0.1, nullable=False)
    timeout_seconds = Column(Integer, default=60, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    
    # Usage Rules
    min_confidence_threshold = Column(Float, default=0.7, nullable=False)  # When to trigger secondary
    max_complexity_threshold = Column(Float, default=0.8, nullable=False)  # When to trigger secondary
    criticality_levels = Column(JSONB, default=["high", "critical"])  # Which levels trigger secondary
    
    # Cost & Rate Limiting
    cost_per_1k_tokens = Column(Float, default=0.0, nullable=False)
    daily_token_limit = Column(Integer, nullable=True)  # Optional daily limit
    requests_per_minute = Column(Integer, default=60, nullable=False)
    
    # Provider-specific configuration
    api_config = Column(JSONB, default={})  # Provider-specific settings
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(UUID(as_uuid=True), nullable=True)
    
    def __repr__(self):
        return f"<LLMProviderConfig(provider={self.provider_name}, model={self.model_name}, primary={self.is_primary})>"


class LLMUsageLog(Base):
    """Track LLM usage for monitoring and cost control"""
    
    __tablename__ = "llm_usage_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_name = Column(String(50), nullable=False, index=True)
    model_name = Column(String(100), nullable=False)
    
    # Request Details
    operation_type = Column(String(50), nullable=False)  # analyze, transform, validate
    job_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    user_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    
    # Usage Metrics
    tokens_used = Column(Integer, nullable=False)
    response_time_ms = Column(Integer, nullable=False)
    success = Column(Boolean, nullable=False)
    confidence_score = Column(Float, nullable=True)
    
    # Cost Tracking
    estimated_cost = Column(Float, nullable=False)
    
    # Request/Response metadata
    request_metadata = Column(JSONB, default={})
    error_details = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    def __repr__(self):
        return f"<LLMUsageLog(provider={self.provider_name}, tokens={self.tokens_used}, cost=${self.estimated_cost})>"