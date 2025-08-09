"""Enterprise SSO and advanced RBAC service for approval workflows"""

import logging
from typing import Dict, Any, List, Optional, Set
from datetime import datetime, timedelta
import jwt
import asyncio
from enum import Enum

logger = logging.getLogger(__name__)


class SSOProvider(str, Enum):
    """Supported SSO providers"""
    OKTA = "okta"
    AZURE_AD = "azure_ad"
    GOOGLE_WORKSPACE = "google_workspace"
    AWS_COGNITO = "aws_cognito"
    GENERIC_SAML = "generic_saml"
    GENERIC_OIDC = "generic_oidc"


class Permission(str, Enum):
    """Granular permission system"""
    # Approval permissions
    APPROVALS_VIEW = "approvals:view"
    APPROVALS_CREATE = "approvals:create"
    APPROVALS_APPROVE = "approvals:approve"
    APPROVALS_REJECT = "approvals:reject"
    APPROVALS_ESCALATE = "approvals:escalate"
    APPROVALS_ADMIN = "approvals:admin"
    
    # Job permissions
    JOBS_VIEW = "jobs:view"
    JOBS_EXECUTE = "jobs:execute"
    JOBS_ADMIN = "jobs:admin"
    
    # System permissions
    SYSTEM_ADMIN = "system:admin"
    ANALYTICS_VIEW = "analytics:view"
    USERS_MANAGE = "users:manage"


class ApprovalAuthorityLevel(str, Enum):
    """Approval authority levels"""
    ENGINEER = "engineer"           # Can approve low-risk changes
    SENIOR_ENGINEER = "senior_engineer"  # Can approve medium-risk changes
    TECH_LEAD = "tech_lead"        # Can approve high-risk changes
    PRINCIPAL = "principal"         # Can approve critical changes
    DIRECTOR = "director"          # Can approve organization-wide changes


class EnterpriseRBACService:
    """Advanced RBAC service with enterprise features"""
    
    def __init__(self):
        self.permission_hierarchy = self._build_permission_hierarchy()
        self.approval_authority_matrix = self._build_approval_authority_matrix()
        self.dynamic_policies = {}
    
    def _build_permission_hierarchy(self) -> Dict[str, Set[str]]:
        """Build permission inheritance hierarchy"""
        
        return {
            # System admin inherits all permissions
            Permission.SYSTEM_ADMIN: {
                Permission.APPROVALS_VIEW, Permission.APPROVALS_CREATE, 
                Permission.APPROVALS_APPROVE, Permission.APPROVALS_REJECT,
                Permission.APPROVALS_ESCALATE, Permission.APPROVALS_ADMIN,
                Permission.JOBS_VIEW, Permission.JOBS_EXECUTE, Permission.JOBS_ADMIN,
                Permission.ANALYTICS_VIEW, Permission.USERS_MANAGE
            },
            
            # Approval admin permissions
            Permission.APPROVALS_ADMIN: {
                Permission.APPROVALS_VIEW, Permission.APPROVALS_CREATE,
                Permission.APPROVALS_APPROVE, Permission.APPROVALS_REJECT,
                Permission.APPROVALS_ESCALATE, Permission.ANALYTICS_VIEW
            },
            
            # Job admin permissions
            Permission.JOBS_ADMIN: {
                Permission.JOBS_VIEW, Permission.JOBS_EXECUTE,
                Permission.APPROVALS_VIEW, Permission.APPROVALS_CREATE
            },
            
            # Basic approver permissions
            Permission.APPROVALS_APPROVE: {
                Permission.APPROVALS_VIEW, Permission.APPROVALS_REJECT
            }
        }
    
    def _build_approval_authority_matrix(self) -> Dict[str, Dict[str, bool]]:
        """Build approval authority matrix based on role and risk level"""
        
        return {
            ApprovalAuthorityLevel.ENGINEER: {
                "low": True,
                "medium": False,
                "high": False,
                "critical": False
            },
            ApprovalAuthorityLevel.SENIOR_ENGINEER: {
                "low": True,
                "medium": True,
                "high": False,
                "critical": False
            },
            ApprovalAuthorityLevel.TECH_LEAD: {
                "low": True,
                "medium": True,
                "high": True,
                "critical": False
            },
            ApprovalAuthorityLevel.PRINCIPAL: {
                "low": True,
                "medium": True,
                "high": True,
                "critical": True
            },
            ApprovalAuthorityLevel.DIRECTOR: {
                "low": True,
                "medium": True,
                "high": True,
                "critical": True
            }
        }
    
    async def check_approval_authority(
        self,
        user_id: str,
        risk_level: str,
        approval_type: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Check if user has authority to approve based on risk and context"""
        
        try:
            # Get user's authority level
            user_authority = await self._get_user_authority_level(user_id)
            
            # Check basic authority
            has_basic_authority = self.approval_authority_matrix.get(
                user_authority, {}
            ).get(risk_level, False)
            
            # Check contextual policies
            contextual_check = await self._check_contextual_policies(
                user_id, risk_level, approval_type, context or {}
            )
            
            # Check approval limits
            limits_check = await self._check_approval_limits(user_id, context or {})
            
            return {
                "has_authority": has_basic_authority and contextual_check and limits_check,
                "authority_level": user_authority,
                "risk_level": risk_level,
                "contextual_restrictions": not contextual_check,
                "limits_exceeded": not limits_check,
                "required_authority": self._get_required_authority(risk_level),
                "escalation_required": not has_basic_authority
            }
            
        except Exception as e:
            logger.error(f"Authority check failed: {str(e)}")
            return {
                "has_authority": False,
                "error": str(e),
                "fallback_required": True
            }
    
    async def get_effective_permissions(
        self,
        user_id: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Set[str]:
        """Get user's effective permissions including inherited ones"""
        
        try:
            # Get user's direct permissions
            direct_permissions = await self._get_user_permissions(user_id)
            
            # Expand permissions based on hierarchy
            effective_permissions = set(direct_permissions)
            
            for permission in direct_permissions:
                inherited = self.permission_hierarchy.get(permission, set())
                effective_permissions.update(inherited)
            
            # Apply contextual restrictions
            if context:
                effective_permissions = await self._apply_contextual_restrictions(
                    effective_permissions, user_id, context
                )
            
            return effective_permissions
            
        except Exception as e:
            logger.error(f"Permission lookup failed: {str(e)}")
            return set()
    
    async def _get_user_authority_level(self, user_id: str) -> str:
        """Get user's approval authority level"""
        
        # This would integrate with user management system
        # For now, return mock data based on user_id patterns
        
        if "director" in user_id.lower():
            return ApprovalAuthorityLevel.DIRECTOR
        elif "principal" in user_id.lower():
            return ApprovalAuthorityLevel.PRINCIPAL
        elif "lead" in user_id.lower():
            return ApprovalAuthorityLevel.TECH_LEAD
        elif "senior" in user_id.lower():
            return ApprovalAuthorityLevel.SENIOR_ENGINEER
        else:
            return ApprovalAuthorityLevel.ENGINEER
    
    async def _get_user_permissions(self, user_id: str) -> List[str]:
        """Get user's direct permissions"""
        
        # This would integrate with user management system
        # For now, return mock permissions based on user_id
        
        authority_level = await self._get_user_authority_level(user_id)
        
        if authority_level == ApprovalAuthorityLevel.DIRECTOR:
            return [Permission.SYSTEM_ADMIN]
        elif authority_level == ApprovalAuthorityLevel.PRINCIPAL:
            return [Permission.APPROVALS_ADMIN, Permission.JOBS_ADMIN]
        elif authority_level == ApprovalAuthorityLevel.TECH_LEAD:
            return [Permission.APPROVALS_APPROVE, Permission.JOBS_EXECUTE]
        else:
            return [Permission.APPROVALS_VIEW, Permission.JOBS_VIEW]
    
    async def _check_contextual_policies(
        self,
        user_id: str,
        risk_level: str,
        approval_type: str,
        context: Dict[str, Any]
    ) -> bool:
        """Check contextual approval policies"""
        
        # Time-based restrictions
        current_hour = datetime.now().hour
        if risk_level == "high" and current_hour < 8 or current_hour > 18:
            # High-risk approvals only during business hours
            return False
        
        # Project-based restrictions
        project_id = context.get("project_id")
        if project_id and project_id in ["critical-prod", "financial-systems"]:
            # Critical projects require higher authority
            user_authority = await self._get_user_authority_level(user_id)
            return user_authority in [ApprovalAuthorityLevel.PRINCIPAL, ApprovalAuthorityLevel.DIRECTOR]
        
        # Cost-based restrictions
        estimated_cost = context.get("estimated_cost", 0)
        if estimated_cost > 10000:  # $10k threshold
            user_authority = await self._get_user_authority_level(user_id)
            return user_authority in [ApprovalAuthorityLevel.PRINCIPAL, ApprovalAuthorityLevel.DIRECTOR]
        
        return True
    
    async def _check_approval_limits(self, user_id: str, context: Dict[str, Any]) -> bool:
        """Check approval limits (daily/monthly quotas)"""
        
        # This would check against user's approval history
        # For now, return True (no limits exceeded)
        return True
    
    def _get_required_authority(self, risk_level: str) -> str:
        """Get minimum authority level required for risk level"""
        
        mapping = {
            "low": ApprovalAuthorityLevel.ENGINEER,
            "medium": ApprovalAuthorityLevel.SENIOR_ENGINEER,
            "high": ApprovalAuthorityLevel.TECH_LEAD,
            "critical": ApprovalAuthorityLevel.PRINCIPAL
        }
        
        return mapping.get(risk_level, ApprovalAuthorityLevel.SENIOR_ENGINEER)
    
    async def _apply_contextual_restrictions(
        self,
        permissions: Set[str],
        user_id: str,
        context: Dict[str, Any]
    ) -> Set[str]:
        """Apply contextual restrictions to permissions"""
        
        # Example: Restrict approvals outside business hours
        current_hour = datetime.now().hour
        if current_hour < 8 or current_hour > 18:
            permissions.discard(Permission.APPROVALS_APPROVE)
        
        return permissions


class EnterpriseSSOService:
    """Enterprise SSO integration service"""
    
    def __init__(self):
        self.sso_configs = {}
        self.token_cache = {}
    
    async def configure_sso_provider(
        self,
        provider: SSOProvider,
        config: Dict[str, Any]
    ) -> bool:
        """Configure SSO provider"""
        
        try:
            # Validate configuration
            if not self._validate_sso_config(provider, config):
                return False
            
            # Store configuration (encrypted in production)
            self.sso_configs[provider] = config
            
            # Test connection
            test_result = await self._test_sso_connection(provider, config)
            
            return test_result
            
        except Exception as e:
            logger.error(f"SSO configuration failed: {str(e)}")
            return False
    
    async def authenticate_sso_user(
        self,
        provider: SSOProvider,
        token: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """Authenticate user via SSO"""
        
        try:
            # Validate token
            user_info = await self._validate_sso_token(provider, token)
            
            if not user_info:
                return None
            
            # Enrich with enterprise attributes
            enriched_user = await self._enrich_user_attributes(provider, user_info)
            
            # Cache token for session management
            self._cache_user_session(token, enriched_user)
            
            return enriched_user
            
        except Exception as e:
            logger.error(f"SSO authentication failed: {str(e)}")
            return None
    
    async def provision_user_from_sso(
        self,
        provider: SSOProvider,
        user_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Provision user from SSO attributes"""
        
        try:
            # Map SSO attributes to internal user model
            user_data = {
                "external_id": user_info.get("sub") or user_info.get("uid"),
                "email": user_info.get("email"),
                "name": user_info.get("name") or user_info.get("displayName"),
                "department": user_info.get("department"),
                "manager": user_info.get("manager"),
                "sso_provider": provider.value,
                "groups": user_info.get("groups", []),
                "roles": self._map_sso_groups_to_roles(user_info.get("groups", []))
            }
            
            # Create or update user
            user = await self._create_or_update_user(user_data)
            
            return user
            
        except Exception as e:
            logger.error(f"User provisioning failed: {str(e)}")
            raise
    
    def _validate_sso_config(self, provider: SSOProvider, config: Dict[str, Any]) -> bool:
        """Validate SSO provider configuration"""
        
        required_fields = {
            SSOProvider.OKTA: ["domain", "client_id", "client_secret"],
            SSOProvider.AZURE_AD: ["tenant_id", "client_id", "client_secret"],
            SSOProvider.GOOGLE_WORKSPACE: ["client_id", "client_secret", "domain"],
            SSOProvider.AWS_COGNITO: ["user_pool_id", "client_id", "region"],
            SSOProvider.GENERIC_SAML: ["metadata_url", "entity_id"],
            SSOProvider.GENERIC_OIDC: ["issuer", "client_id", "client_secret"]
        }
        
        required = required_fields.get(provider, [])
        return all(field in config for field in required)
    
    async def _test_sso_connection(self, provider: SSOProvider, config: Dict[str, Any]) -> bool:
        """Test SSO provider connection"""
        
        # This would implement actual connection testing
        # For now, return True if config is valid
        return True
    
    async def _validate_sso_token(
        self,
        provider: SSOProvider,
        token: str
    ) -> Optional[Dict[str, Any]]:
        """Validate SSO token and extract user info"""
        
        try:
            config = self.sso_configs.get(provider)
            if not config:
                return None
            
            # Token validation logic depends on provider
            if provider == SSOProvider.OKTA:
                return await self._validate_okta_token(token, config)
            elif provider == SSOProvider.AZURE_AD:
                return await self._validate_azure_token(token, config)
            # Add other providers...
            
            return None
            
        except Exception as e:
            logger.error(f"Token validation failed: {str(e)}")
            return None
    
    async def _validate_okta_token(self, token: str, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Validate Okta JWT token"""
        
        try:
            # Decode JWT (simplified - would use proper key validation)
            payload = jwt.decode(token, options={"verify_signature": False})
            
            # Validate issuer
            expected_issuer = f"https://{config['domain']}/oauth2/default"
            if payload.get("iss") != expected_issuer:
                return None
            
            # Extract user info
            return {
                "sub": payload.get("sub"),
                "email": payload.get("email"),
                "name": payload.get("name"),
                "groups": payload.get("groups", [])
            }
            
        except Exception as e:
            logger.error(f"Okta token validation failed: {str(e)}")
            return None
    
    async def _validate_azure_token(self, token: str, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Validate Azure AD JWT token"""
        
        try:
            # Decode JWT (simplified)
            payload = jwt.decode(token, options={"verify_signature": False})
            
            # Validate tenant
            if payload.get("tid") != config["tenant_id"]:
                return None
            
            return {
                "sub": payload.get("oid"),  # Azure uses 'oid' as user ID
                "email": payload.get("email") or payload.get("upn"),
                "name": payload.get("name"),
                "groups": payload.get("groups", [])
            }
            
        except Exception as e:
            logger.error(f"Azure token validation failed: {str(e)}")
            return None
    
    async def _enrich_user_attributes(
        self,
        provider: SSOProvider,
        user_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Enrich user info with additional attributes"""
        
        # Add provider-specific enrichment
        user_info["sso_provider"] = provider.value
        user_info["authenticated_at"] = datetime.now().isoformat()
        
        # Add enterprise-specific attributes
        user_info["approval_authority"] = self._determine_approval_authority(user_info)
        
        return user_info
    
    def _determine_approval_authority(self, user_info: Dict[str, Any]) -> str:
        """Determine user's approval authority from SSO attributes"""
        
        groups = user_info.get("groups", [])
        
        # Map groups to authority levels
        if any("director" in group.lower() for group in groups):
            return ApprovalAuthorityLevel.DIRECTOR
        elif any("principal" in group.lower() for group in groups):
            return ApprovalAuthorityLevel.PRINCIPAL
        elif any("lead" in group.lower() for group in groups):
            return ApprovalAuthorityLevel.TECH_LEAD
        elif any("senior" in group.lower() for group in groups):
            return ApprovalAuthorityLevel.SENIOR_ENGINEER
        else:
            return ApprovalAuthorityLevel.ENGINEER
    
    def _map_sso_groups_to_roles(self, groups: List[str]) -> List[str]:
        """Map SSO groups to internal roles"""
        
        role_mapping = {
            "dataproc-admins": "admin",
            "dataproc-approvers": "approver",
            "dataproc-engineers": "engineer",
            "dataproc-viewers": "viewer"
        }
        
        roles = []
        for group in groups:
            if group in role_mapping:
                roles.append(role_mapping[group])
        
        return roles or ["viewer"]  # Default role
    
    def _cache_user_session(self, token: str, user_info: Dict[str, Any]):
        """Cache user session"""
        
        # In production, use Redis or similar
        self.token_cache[token] = {
            "user_info": user_info,
            "expires_at": datetime.now() + timedelta(hours=8)
        }
    
    async def _create_or_update_user(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create or update user in database"""
        
        # This would integrate with the user service
        # For now, return the user data
        user_data["id"] = user_data.get("external_id", "mock-user-id")
        user_data["created_at"] = datetime.now().isoformat()
        
        return user_data


# Global instances
enterprise_rbac_service = EnterpriseRBACService()
enterprise_sso_service = EnterpriseSSOService()
