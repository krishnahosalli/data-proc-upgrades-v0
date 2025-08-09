"""Parity validation Pydantic schemas"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

class ParityReportBase(BaseModel):
    status: str = "PENDING"

class ParityReportCreate(BaseModel):
    run_id: uuid.UUID
    validation_config: Optional[Dict[str, Any]] = Field(default_factory=dict)

class ParityReportResponse(ParityReportBase):
    id: uuid.UUID
    run_id: uuid.UUID
    data_validation: Optional[Dict[str, Any]]
    performance_validation: Optional[Dict[str, Any]]
    failures: Optional[List[str]]
    detailed_report: Optional[Dict[str, Any]]
    report_url: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class ValidationConfig(BaseModel):
    data_validation: Optional[Dict[str, Any]] = Field(default_factory=lambda: {
        "row_count_threshold": 50,
        "quality_threshold": 0.9,
        "sample_size": 10000
    })
    performance_validation: Optional[Dict[str, Any]] = Field(default_factory=lambda: {
        "execution_time_threshold_percent": 20,
        "memory_threshold_percent": 30
    })
    schema_validation: Optional[Dict[str, Any]] = Field(default_factory=lambda: {
        "column_diff_threshold": 1
    })
    business_validation: Optional[Dict[str, Any]] = Field(default_factory=dict)

class ParityStatistics(BaseModel):
    total_reports: int
    passed_reports: int
    failed_reports: int
    pending_reports: int
    average_score: float
    success_rate: float

class ValidationSummary(BaseModel):
    overall_passed: bool
    overall_score: float
    data_score: Optional[float]
    performance_score: Optional[float]
    schema_score: Optional[float]
    business_score: Optional[float]
    total_errors: int
    total_warnings: int
    recommendations_count: int
