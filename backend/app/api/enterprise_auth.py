"""Enterprise authentication and authorization API endpoints"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

from app.core.database import get_db
from app.models.user import User
from app.core.security import require_permissions
from app.services.enterprise_auth_service import (
    enterprise_rbac_service,
    enterprise_sso_service,
    SSOProvider,
    Permission,
    ApprovalAuthorityLevel
)

enterprise_router = APIRouter(prefix="/enterprise", tags=["enterprise"])
security = HTTPBearer()


# Request/Response Models
class SSOConfigRequest(BaseModel):
    provider: SSOProvider
    config: Dict[str, Any]
    test_connection: bool = True


class SSOAuthRequest(BaseModel):
    provider: SSOProvider
    token: str
    context: Optional[Dict[str, Any]] = None


class AuthorityCheckRequest(BaseModel):
    risk_level: str
    approval_type: str
    context: Optional[Dict[str, Any]] = None


class PermissionCheckRequest(BaseModel):
    permissions: List[str]
    context: Optional[Dict[str, Any]] = None


# SSO Configuration Endpoints
@enterprise_router.post("/sso/configure")
async def configure_sso_provider(
    request: SSOConfigRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions([Permission.SYSTEM_ADMIN]))
):
    """Configure SSO provider"""
    
    try:
        result = await enterprise_sso_service.configure_sso_provider(
            provider=request.provider,
            config=request.config
        )
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="SSO configuration failed"
            )
        
        return {
            "success": True,
            "provider": request.provider.value,
            "configured_at": "2024-01-01T00:00:00Z",
            "test_result": result
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Configuration error: {str(e)}"
        )


@enterprise_router.post("/sso/authenticate")
async def authenticate_sso_user(
    request: SSOAuthRequest,
    db: AsyncSession = Depends(get_db)
):
    """Authenticate user via SSO"""
    
    try:
        user_info = await enterprise_sso_service.authenticate_sso_user(
            provider=request.provider,
            token=request.token,
            context=request.context
        )
        
        if not user_info:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="SSO authentication failed"
            )
        
        # Provision user if needed
        user = await enterprise_sso_service.provision_user_from_sso(
            provider=request.provider,
            user_info=user_info
        )
        
        return {
            "success": True,
            "user": user,
            "sso_provider": request.provider.value,
            "authenticated_at": user_info.get("authenticated_at")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Authentication error: {str(e)}"
        )


# RBAC Endpoints
@enterprise_router.post("/rbac/check-authority")
async def check_approval_authority(
    request: AuthorityCheckRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions([Permission.APPROVALS_VIEW]))
):
    """Check user's approval authority for given risk level"""
    
    try:
        authority_check = await enterprise_rbac_service.check_approval_authority(
            user_id=str(current_user.id),
            risk_level=request.risk_level,
            approval_type=request.approval_type,
            context=request.context
        )
        
        return {
            "user_id": str(current_user.id),
            "authority_check": authority_check,
            "checked_at": "2024-01-01T00:00:00Z"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Authority check failed: {str(e)}"
        )


@enterprise_router.post("/rbac/check-permissions")
async def check_user_permissions(
    request: PermissionCheckRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions([Permission.APPROVALS_VIEW]))
):
    """Check user's effective permissions"""
    
    try:
        effective_permissions = await enterprise_rbac_service.get_effective_permissions(
            user_id=str(current_user.id),
            context=request.context
        )
        
        # Check specific permissions
        permission_results = {}
        for permission in request.permissions:
            permission_results[permission] = permission in effective_permissions
        
        return {
            "user_id": str(current_user.id),
            "effective_permissions": list(effective_permissions),
            "permission_checks": permission_results,
            "checked_at": "2024-01-01T00:00:00Z"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Permission check failed: {str(e)}"
        )


@enterprise_router.get("/rbac/user-profile")
async def get_user_rbac_profile(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions([Permission.APPROVALS_VIEW]))
):
    """Get user's complete RBAC profile"""
    
    try:
        # Get effective permissions
        effective_permissions = await enterprise_rbac_service.get_effective_permissions(
            user_id=str(current_user.id)
        )
        
        # Get approval authority for different risk levels
        authority_checks = {}
        for risk_level in ["low", "medium", "high", "critical"]:
            authority_check = await enterprise_rbac_service.check_approval_authority(
                user_id=str(current_user.id),
                risk_level=risk_level,
                approval_type="technical_review"
            )
            authority_checks[risk_level] = authority_check
        
        return {
            "user_id": str(current_user.id),
            "user_info": {
                "name": current_user.name,
                "email": current_user.email,
                "roles": [role.name for role in current_user.roles] if hasattr(current_user, 'roles') else []
            },
            "rbac_profile": {
                "effective_permissions": list(effective_permissions),
                "approval_authority": authority_checks,
                "authority_summary": {
                    "can_approve_low": authority_checks["low"]["has_authority"],
                    "can_approve_medium": authority_checks["medium"]["has_authority"],
                    "can_approve_high": authority_checks["high"]["has_authority"],
                    "can_approve_critical": authority_checks["critical"]["has_authority"]
                }
            },
            "generated_at": "2024-01-01T00:00:00Z"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Profile generation failed: {str(e)}"
        )


# Admin Endpoints
@enterprise_router.get("/rbac/permission-matrix")
async def get_permission_matrix(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions([Permission.SYSTEM_ADMIN]))
):
    """Get complete permission matrix"""
    
    try:
        return {
            "permission_hierarchy": enterprise_rbac_service.permission_hierarchy,
            "approval_authority_matrix": enterprise_rbac_service.approval_authority_matrix,
            "available_permissions": [p.value for p in Permission],
            "approval_authority_levels": [level.value for level in ApprovalAuthorityLevel],
            "generated_at": "2024-01-01T00:00:00Z"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Matrix generation failed: {str(e)}"
        )


@enterprise_router.get("/sso/providers")
async def get_sso_providers(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions([Permission.SYSTEM_ADMIN]))
):
    """Get configured SSO providers"""
    
    try:
        configured_providers = []
        
        for provider in SSOProvider:
            config = enterprise_sso_service.sso_configs.get(provider)
            if config:
                # Return safe config info (no secrets)
                safe_config = {
                    "provider": provider.value,
                    "configured": True,
                    "domain": config.get("domain", "N/A"),
                    "client_id": config.get("client_id", "N/A")[:8] + "..." if config.get("client_id") else "N/A"
                }
                configured_providers.append(safe_config)
        
        return {
            "configured_providers": configured_providers,
            "available_providers": [p.value for p in SSOProvider],
            "total_configured": len(configured_providers)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Provider list failed: {str(e)}"
        )


# Audit Endpoints
@enterprise_router.get("/audit/rbac-decisions")
async def get_rbac_audit_log(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions([Permission.SYSTEM_ADMIN]))
):
    """Get RBAC decision audit log"""
    
    try:
        # This would query actual audit logs
        # For now, return mock audit data
        
        audit_entries = [
            {
                "timestamp": "2024-01-01T10:00:00Z",
                "user_id": "user123",
                "action": "approval_authority_check",
                "resource": "high_risk_approval",
                "decision": "granted",
                "context": {"risk_level": "high", "approval_type": "technical_review"}
            },
            {
                "timestamp": "2024-01-01T09:30:00Z",
                "user_id": "user456",
                "action": "permission_check",
                "resource": "approvals:approve",
                "decision": "denied",
                "context": {"reason": "insufficient_authority"}
            }
        ]
        
        return {
            "audit_entries": audit_entries,
            "total_entries": len(audit_entries),
            "filters": {
                "start_date": start_date,
                "end_date": end_date,
                "user_id": user_id
            },
            "generated_at": "2024-01-01T00:00:00Z"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Audit log failed: {str(e)}"
        )
