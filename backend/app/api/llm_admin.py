"""LLM Configuration Management API"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime, date, timedelta
import logging

from app.core.database import get_db
from app.core.security import get_current_active_user, require_permissions
from app.models.user import User
from app.models.llm_config import LLMProviderConfig, LLMUsageLog
from app.services.llm_config_service import llm_config_service
from pydantic import BaseModel

logger = logging.getLogger(__name__)

llm_admin_router = APIRouter()


class LLMProviderConfigCreate(BaseModel):
    """Schema for creating LLM provider configuration"""
    provider_name: str
    is_enabled: bool = True
    is_primary: bool = False
    is_secondary: bool = False
    priority_order: int = 0
    model_name: str
    max_tokens: int = 4000
    temperature: float = 0.1
    timeout_seconds: int = 60
    max_retries: int = 3
    min_confidence_threshold: float = 0.7
    max_complexity_threshold: float = 0.8
    criticality_levels: List[str] = ["high", "critical"]
    cost_per_1k_tokens: float = 0.0
    daily_token_limit: Optional[int] = None
    requests_per_minute: int = 60
    api_config: Dict[str, Any] = {}


class LLMProviderConfigUpdate(BaseModel):
    """Schema for updating LLM provider configuration"""
    is_enabled: Optional[bool] = None
    is_primary: Optional[bool] = None
    is_secondary: Optional[bool] = None
    priority_order: Optional[int] = None
    model_name: Optional[str] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None
    timeout_seconds: Optional[int] = None
    max_retries: Optional[int] = None
    min_confidence_threshold: Optional[float] = None
    max_complexity_threshold: Optional[float] = None
    criticality_levels: Optional[List[str]] = None
    cost_per_1k_tokens: Optional[float] = None
    daily_token_limit: Optional[int] = None
    requests_per_minute: Optional[int] = None
    api_config: Optional[Dict[str, Any]] = None


class LLMProviderConfigResponse(BaseModel):
    """Schema for LLM provider configuration response"""
    id: str
    provider_name: str
    is_enabled: bool
    is_primary: bool
    is_secondary: bool
    priority_order: int
    model_name: str
    max_tokens: int
    temperature: float
    timeout_seconds: int
    max_retries: int
    min_confidence_threshold: float
    max_complexity_threshold: float
    criticality_levels: List[str]
    cost_per_1k_tokens: float
    daily_token_limit: Optional[int]
    requests_per_minute: int
    api_config: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


@llm_admin_router.get("/configs", response_model=List[LLMProviderConfigResponse])
async def get_llm_configs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:llm"]))
):
    """📋 Get all LLM provider configurations"""
    
    try:
        result = await db.execute(select(LLMProviderConfig))
        configs = result.scalars().all()
        
        return [
            LLMProviderConfigResponse(
                id=str(config.id),
                provider_name=config.provider_name,
                is_enabled=config.is_enabled,
                is_primary=config.is_primary,
                is_secondary=config.is_secondary,
                priority_order=config.priority_order,
                model_name=config.model_name,
                max_tokens=config.max_tokens,
                temperature=config.temperature,
                timeout_seconds=config.timeout_seconds,
                max_retries=config.max_retries,
                min_confidence_threshold=config.min_confidence_threshold,
                max_complexity_threshold=config.max_complexity_threshold,
                criticality_levels=config.criticality_levels,
                cost_per_1k_tokens=config.cost_per_1k_tokens,
                daily_token_limit=config.daily_token_limit,
                requests_per_minute=config.requests_per_minute,
                api_config=config.api_config,
                created_at=config.created_at,
                updated_at=config.updated_at
            )
            for config in configs
        ]
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get LLM configs: {str(e)}")


@llm_admin_router.post("/configs", response_model=LLMProviderConfigResponse)
async def create_llm_config(
    config_data: LLMProviderConfigCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:llm"]))
):
    """🆕 Create new LLM provider configuration"""
    
    try:
        # Check if provider already exists
        existing = await db.execute(
            select(LLMProviderConfig).where(LLMProviderConfig.provider_name == config_data.provider_name)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail=f"Provider {config_data.provider_name} already exists")
        
        # Ensure only one primary and one secondary
        if config_data.is_primary:
            await db.execute(
                select(LLMProviderConfig).where(LLMProviderConfig.is_primary == True)
            )
            # Update existing primary to false
            result = await db.execute(
                select(LLMProviderConfig).where(LLMProviderConfig.is_primary == True)
            )
            existing_primary = result.scalar_one_or_none()
            if existing_primary:
                existing_primary.is_primary = False
        
        if config_data.is_secondary:
            result = await db.execute(
                select(LLMProviderConfig).where(LLMProviderConfig.is_secondary == True)
            )
            existing_secondary = result.scalar_one_or_none()
            if existing_secondary:
                existing_secondary.is_secondary = False
        
        # Create new configuration
        new_config = LLMProviderConfig(
            provider_name=config_data.provider_name,
            is_enabled=config_data.is_enabled,
            is_primary=config_data.is_primary,
            is_secondary=config_data.is_secondary,
            priority_order=config_data.priority_order,
            model_name=config_data.model_name,
            max_tokens=config_data.max_tokens,
            temperature=config_data.temperature,
            timeout_seconds=config_data.timeout_seconds,
            max_retries=config_data.max_retries,
            min_confidence_threshold=config_data.min_confidence_threshold,
            max_complexity_threshold=config_data.max_complexity_threshold,
            criticality_levels=config_data.criticality_levels,
            cost_per_1k_tokens=config_data.cost_per_1k_tokens,
            daily_token_limit=config_data.daily_token_limit,
            requests_per_minute=config_data.requests_per_minute,
            api_config=config_data.api_config,
            created_by=current_user.id
        )
        
        db.add(new_config)
        await db.commit()
        await db.refresh(new_config)
        
        # Invalidate cache
        await llm_config_service.get_all_configs(force_refresh=True)
        
        logger.info(f"✅ Created LLM config for {config_data.provider_name}")
        
        return LLMProviderConfigResponse(
            id=str(new_config.id),
            provider_name=new_config.provider_name,
            is_enabled=new_config.is_enabled,
            is_primary=new_config.is_primary,
            is_secondary=new_config.is_secondary,
            priority_order=new_config.priority_order,
            model_name=new_config.model_name,
            max_tokens=new_config.max_tokens,
            temperature=new_config.temperature,
            timeout_seconds=new_config.timeout_seconds,
            max_retries=new_config.max_retries,
            min_confidence_threshold=new_config.min_confidence_threshold,
            max_complexity_threshold=new_config.max_complexity_threshold,
            criticality_levels=new_config.criticality_levels,
            cost_per_1k_tokens=new_config.cost_per_1k_tokens,
            daily_token_limit=new_config.daily_token_limit,
            requests_per_minute=new_config.requests_per_minute,
            api_config=new_config.api_config,
            created_at=new_config.created_at,
            updated_at=new_config.updated_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create LLM config: {str(e)}")


@llm_admin_router.put("/configs/{provider_name}", response_model=LLMProviderConfigResponse)
async def update_llm_config(
    provider_name: str,
    config_update: LLMProviderConfigUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:llm"]))
):
    """✏️ Update LLM provider configuration"""
    
    try:
        # Get existing configuration
        result = await db.execute(
            select(LLMProviderConfig).where(LLMProviderConfig.provider_name == provider_name)
        )
        config = result.scalar_one_or_none()
        
        if not config:
            raise HTTPException(status_code=404, detail=f"Provider {provider_name} not found")
        
        # Handle primary/secondary exclusivity
        if config_update.is_primary and not config.is_primary:
            # Remove primary flag from other providers
            result = await db.execute(
                select(LLMProviderConfig).where(LLMProviderConfig.is_primary == True)
            )
            existing_primary = result.scalar_one_or_none()
            if existing_primary:
                existing_primary.is_primary = False
        
        if config_update.is_secondary and not config.is_secondary:
            # Remove secondary flag from other providers  
            result = await db.execute(
                select(LLMProviderConfig).where(LLMProviderConfig.is_secondary == True)
            )
            existing_secondary = result.scalar_one_or_none()
            if existing_secondary:
                existing_secondary.is_secondary = False
        
        # Update configuration
        update_data = config_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(config, field, value)
        
        config.updated_at = datetime.utcnow()
        
        await db.commit()
        await db.refresh(config)
        
        # Invalidate cache
        await llm_config_service.get_all_configs(force_refresh=True)
        
        logger.info(f"✅ Updated LLM config for {provider_name}")
        
        return LLMProviderConfigResponse(
            id=str(config.id),
            provider_name=config.provider_name,
            is_enabled=config.is_enabled,
            is_primary=config.is_primary,
            is_secondary=config.is_secondary,
            priority_order=config.priority_order,
            model_name=config.model_name,
            max_tokens=config.max_tokens,
            temperature=config.temperature,
            timeout_seconds=config.timeout_seconds,
            max_retries=config.max_retries,
            min_confidence_threshold=config.min_confidence_threshold,
            max_complexity_threshold=config.max_complexity_threshold,
            criticality_levels=config.criticality_levels,
            cost_per_1k_tokens=config.cost_per_1k_tokens,
            daily_token_limit=config.daily_token_limit,
            requests_per_minute=config.requests_per_minute,
            api_config=config.api_config,
            created_at=config.created_at,
            updated_at=config.updated_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update LLM config: {str(e)}")


@llm_admin_router.get("/usage/{provider_name}")
async def get_llm_usage_stats(
    provider_name: str,
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:llm"]))
):
    """📊 Get LLM usage statistics for a provider"""
    
    try:
        # Get usage statistics
        daily_stats = []
        current_date = date.today()
        
        for i in range(days):
            day = current_date - timedelta(days=i)
            stats = await llm_config_service.get_daily_usage(provider_name, day)
            daily_stats.append(stats)
        
        # Calculate totals
        total_tokens = sum(stat['total_tokens'] for stat in daily_stats)
        total_cost = sum(stat['total_cost'] for stat in daily_stats)
        total_requests = sum(stat['total_requests'] for stat in daily_stats)
        
        return {
            "provider": provider_name,
            "period_days": days,
            "total_tokens": total_tokens,
            "total_cost": total_cost,
            "total_requests": total_requests,
            "average_cost_per_day": total_cost / days if days > 0 else 0,
            "average_tokens_per_day": total_tokens / days if days > 0 else 0,
            "daily_breakdown": daily_stats
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get usage stats: {str(e)}")


@llm_admin_router.post("/refresh-cache")
async def refresh_llm_config_cache(
    current_user: User = Depends(require_permissions(["admin:llm"]))
):
    """🔄 Refresh LLM configuration cache"""
    
    try:
        await llm_config_service.get_all_configs(force_refresh=True)
        
        return {"message": "LLM configuration cache refreshed successfully"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to refresh cache: {str(e)}")


@llm_admin_router.post("/setup-defaults")
async def setup_default_llm_configs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions(["admin:llm"]))
):
    """🏗️ Setup default LLM provider configurations"""
    
    try:
        # Check if configs already exist
        result = await db.execute(select(LLMProviderConfig))
        existing_configs = result.scalars().all()
        
        if existing_configs:
            return {"message": f"LLM configurations already exist ({len(existing_configs)} providers configured)"}
        
        # Create default configurations
        default_configs = [
            LLMProviderConfig(
                provider_name="openai",
                is_enabled=True,
                is_primary=True,
                is_secondary=False,
                priority_order=1,
                model_name="gpt-4-turbo-preview",
                max_tokens=4000,
                temperature=0.1,
                timeout_seconds=60,
                max_retries=3,
                min_confidence_threshold=0.7,
                max_complexity_threshold=0.8,
                criticality_levels=["high", "critical"],
                cost_per_1k_tokens=0.03,
                daily_token_limit=None,
                requests_per_minute=60,
                api_config={},
                created_by=current_user.id
            ),
            LLMProviderConfig(
                provider_name="anthropic",
                is_enabled=True,
                is_primary=False,
                is_secondary=True,
                priority_order=2,
                model_name="claude-3-5-sonnet-20241022",
                max_tokens=4000,
                temperature=0.1,
                timeout_seconds=60,
                max_retries=3,
                min_confidence_threshold=0.7,
                max_complexity_threshold=0.8,
                criticality_levels=["high", "critical"],
                cost_per_1k_tokens=0.015,
                daily_token_limit=None,
                requests_per_minute=60,
                api_config={},
                created_by=current_user.id
            ),
            LLMProviderConfig(
                provider_name="google",
                is_enabled=False,
                is_primary=False,
                is_secondary=False,
                priority_order=3,
                model_name="gemini-1.5-pro",
                max_tokens=4000,
                temperature=0.1,
                timeout_seconds=60,
                max_retries=3,
                min_confidence_threshold=0.7,
                max_complexity_threshold=0.8,
                criticality_levels=["high", "critical"],
                cost_per_1k_tokens=0.01,
                daily_token_limit=None,
                requests_per_minute=60,
                api_config={},
                created_by=current_user.id
            ),
            LLMProviderConfig(
                provider_name="groq",
                is_enabled=False,
                is_primary=False,
                is_secondary=False,
                priority_order=4,
                model_name="llama-3.1-70b-versatile",
                max_tokens=4000,
                temperature=0.1,
                timeout_seconds=60,
                max_retries=3,
                min_confidence_threshold=0.7,
                max_complexity_threshold=0.8,
                criticality_levels=["high", "critical"],
                cost_per_1k_tokens=0.005,
                daily_token_limit=None,
                requests_per_minute=60,
                api_config={},
                created_by=current_user.id
            )
        ]
        
        for config in default_configs:
            db.add(config)
        
        await db.commit()
        
        # Refresh cache
        await llm_config_service.get_all_configs(force_refresh=True)
        
        logger.info("✅ Created default LLM configurations")
        
        return {
            "message": "Default LLM configurations created successfully",
            "configs_created": len(default_configs),
            "primary_provider": "openai",
            "secondary_provider": "anthropic"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to setup default configs: {str(e)}")


"""
LLM Admin API endpoints
"""

from fastapi import APIRouter, HTTPException
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/providers")
async def get_llm_providers():
    """Get available LLM providers and their status"""
    try:
        providers = {
            "openai": {
                "name": "OpenAI GPT-4",
                "status": "active",
                "model": "gpt-4-turbo-preview",
                "usage_limit": "100k tokens/day",
                "current_usage": "23k tokens",
                "last_used": "2024-01-15T14:30:00Z"
            },
            "anthropic": {
                "name": "Anthropic Claude",
                "status": "active", 
                "model": "claude-3-sonnet-20240229",
                "usage_limit": "50k tokens/day",
                "current_usage": "12k tokens",
                "last_used": "2024-01-15T13:45:00Z"
            },
            "google": {
                "name": "Google Gemini",
                "status": "configured",
                "model": "gemini-pro",
                "usage_limit": "75k tokens/day",
                "current_usage": "0 tokens",
                "last_used": None
            }
        }
        
        return {"success": True, "providers": providers}
        
    except Exception as e:
        logger.error(f"Failed to get LLM providers: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))