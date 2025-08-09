"""Parity validation API routes"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.schemas.parity import (
    ParityReportCreate, ParityReportResponse, ValidationConfig,
    ParityStatistics, ValidationSummary
)
from app.services.parity_service import ParityValidationService

parity_router = APIRouter()

@parity_router.post("/runs/{run_id}/validate", response_model=ParityReportResponse)
async def create_parity_validation(
    run_id: str,
    validation_config: ValidationConfig,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:validate"]))
):
    """Create and start parity validation for an upgrade run"""
    parity_service = ParityValidationService(db)
    
    try:
        parity_report = await parity_service.create_parity_report(
            run_id=run_id,
            validation_config=validation_config.model_dump()
        )
        
        return ParityReportResponse.model_validate(parity_report)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create parity validation: {str(e)}"
        )

@parity_router.get("/reports/{report_id}", response_model=ParityReportResponse)
async def get_parity_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get parity report details"""
    parity_service = ParityValidationService(db)
    
    parity_report = await parity_service.get_parity_report(report_id)
    if not parity_report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parity report not found"
        )
    
    # TODO: Add permission check for report access
    
    return ParityReportResponse.model_validate(parity_report)

@parity_router.get("/runs/{run_id}/reports", response_model=List[ParityReportResponse])
async def get_run_parity_reports(
    run_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all parity reports for an upgrade run"""
    parity_service = ParityValidationService(db)
    
    # TODO: Add permission check for run access
    
    parity_reports = await parity_service.get_run_parity_reports(run_id)
    return [ParityReportResponse.model_validate(report) for report in parity_reports]

@parity_router.get("/reports/{report_id}/summary", response_model=ValidationSummary)
async def get_validation_summary(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get validation summary for a parity report"""
    parity_service = ParityValidationService(db)
    
    parity_report = await parity_service.get_parity_report(report_id)
    if not parity_report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parity report not found"
        )
    
    # Extract summary from detailed report
    detailed_report = parity_report.detailed_report or {}
    summary = detailed_report.get("summary", {})
    validation_results = detailed_report.get("validation_results", {})
    
    # Calculate scores
    data_score = validation_results.get("data_validation", {}).get("score")
    performance_score = validation_results.get("performance_validation", {}).get("score")
    schema_score = validation_results.get("schema_validation", {}).get("score")
    business_score = validation_results.get("business_validation", {}).get("score")
    
    # Count errors and warnings
    total_errors = sum(
        len(result.get("errors", [])) 
        for result in validation_results.values()
    )
    total_warnings = sum(
        len(result.get("warnings", [])) 
        for result in validation_results.values()
    )
    
    recommendations_count = len(detailed_report.get("recommendations", []))
    
    return ValidationSummary(
        overall_passed=summary.get("overall_passed", False),
        overall_score=summary.get("overall_score", 0.0),
        data_score=data_score,
        performance_score=performance_score,
        schema_score=schema_score,
        business_score=business_score,
        total_errors=total_errors,
        total_warnings=total_warnings,
        recommendations_count=recommendations_count
    )

@parity_router.get("/statistics", response_model=ParityStatistics)
async def get_parity_statistics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["jobs:read"]))
):
    """Get parity validation statistics"""
    # TODO: Implement statistics calculation from database
    return ParityStatistics(
        total_reports=0,
        passed_reports=0,
        failed_reports=0,
        pending_reports=0,
        average_score=0.0,
        success_rate=0.0
    )
