"""Dynamic LLM Provider Configuration Service"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from datetime import datetime, timedelta

from app.models.llm_config import LLMProviderConfig, LLMUsageLog
from app.core.database import AsyncSessionLocal
from app.core.redis import redis_service

logger = logging.getLogger(__name__)


class LLMConfigService:
    """Manages dynamic LLM provider configuration"""
    
    def __init__(self, db: AsyncSession = None):
        self.db = db
        self._config_cache = {}
        self._cache_ttl = 300  # 5 minutes cache
        self._last_cache_update = None
    
    async def get_provider_config(self, provider_name: str) -> Optional[Dict[str, Any]]:
        """Get configuration for specific provider"""
        
        configs = await self.get_all_configs()
        return configs.get(provider_name)
    
    async def get_primary_provider(self) -> Optional[str]:
        """Get current primary provider"""
        
        configs = await self.get_all_configs()
        for provider, config in configs.items():
            if config.get('is_primary') and config.get('is_enabled'):
                return provider
        return None
    
    async def get_secondary_provider(self) -> Optional[str]:
        """Get current secondary provider"""
        
        configs = await self.get_all_configs()
        for provider, config in configs.items():
            if config.get('is_secondary') and config.get('is_enabled'):
                return provider
        return None
    
    async def get_enabled_providers(self) -> List[str]:
        """Get all enabled providers in priority order"""
        
        configs = await self.get_all_configs()
        enabled = [
            (provider, config.get('priority_order', 999)) 
            for provider, config in configs.items() 
            if config.get('is_enabled', False)
        ]
        # Sort by priority (lower number = higher priority)
        enabled.sort(key=lambda x: x[1])
        return [provider for provider, _ in enabled]
    
    async def should_use_secondary(
        self, 
        primary_confidence: float, 
        complexity: float, 
        criticality: str,
        primary_provider: str
    ) -> bool:
        """Determine if secondary provider should be used"""
        
        primary_config = await self.get_provider_config(primary_provider)
        if not primary_config:
            return False
        
        # Check confidence threshold
        if primary_confidence < primary_config.get('min_confidence_threshold', 0.7):
            return True
        
        # Check complexity threshold  
        if complexity > primary_config.get('max_complexity_threshold', 0.8):
            return True
        
        # Check criticality levels
        criticality_levels = primary_config.get('criticality_levels', ['high', 'critical'])
        if criticality in criticality_levels:
            return True
        
        return False
    
    async def get_all_configs(self, force_refresh: bool = False) -> Dict[str, Dict[str, Any]]:
        """Get all provider configurations with caching"""
        
        # Check cache
        if not force_refresh and self._is_cache_valid():
            return self._config_cache
        
        # Refresh from database
        await self._refresh_config_cache()
        return self._config_cache
    
    async def _refresh_config_cache(self):
        """Refresh configuration cache from database"""
        
        try:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(LLMProviderConfig).where(LLMProviderConfig.is_enabled == True)
                )
                configs = result.scalars().all()
                
                self._config_cache = {}
                for config in configs:
                    self._config_cache[config.provider_name] = {
                        'provider_name': config.provider_name,
                        'is_enabled': config.is_enabled,
                        'is_primary': config.is_primary,
                        'is_secondary': config.is_secondary,
                        'priority_order': config.priority_order,
                        'model_name': config.model_name,
                        'max_tokens': config.max_tokens,
                        'temperature': config.temperature,
                        'timeout_seconds': config.timeout_seconds,
                        'max_retries': config.max_retries,
                        'min_confidence_threshold': config.min_confidence_threshold,
                        'max_complexity_threshold': config.max_complexity_threshold,
                        'criticality_levels': config.criticality_levels,
                        'cost_per_1k_tokens': config.cost_per_1k_tokens,
                        'daily_token_limit': config.daily_token_limit,
                        'requests_per_minute': config.requests_per_minute,
                        'api_config': config.api_config or {}
                    }
                
                self._last_cache_update = datetime.utcnow()
                logger.info(f"✅ Refreshed LLM config cache with {len(self._config_cache)} providers")
                
        except Exception as e:
            logger.error(f"❌ Failed to refresh LLM config cache: {str(e)}")
            # Use fallback defaults if database fails
            await self._load_fallback_config()
    
    def _is_cache_valid(self) -> bool:
        """Check if configuration cache is still valid"""
        
        if not self._last_cache_update or not self._config_cache:
            return False
        
        cache_age = (datetime.utcnow() - self._last_cache_update).total_seconds()
        return cache_age < self._cache_ttl
    
    async def _load_fallback_config(self):
        """Load fallback configuration when database is unavailable"""
        
        logger.warning("🔄 Loading fallback LLM configuration")
        
        self._config_cache = {
            'openai': {
                'provider_name': 'openai',
                'is_enabled': True,
                'is_primary': True,
                'is_secondary': False,
                'priority_order': 1,
                'model_name': 'gpt-4-turbo-preview',
                'max_tokens': 4000,
                'temperature': 0.1,
                'timeout_seconds': 60,
                'max_retries': 3,
                'min_confidence_threshold': 0.7,
                'max_complexity_threshold': 0.8,
                'criticality_levels': ['high', 'critical'],
                'cost_per_1k_tokens': 0.03,
                'daily_token_limit': None,
                'requests_per_minute': 60,
                'api_config': {}
            },
            'anthropic': {
                'provider_name': 'anthropic',
                'is_enabled': True,
                'is_primary': False,
                'is_secondary': True,
                'priority_order': 2,
                'model_name': 'claude-3-5-sonnet-20241022',
                'max_tokens': 4000,
                'temperature': 0.1,
                'timeout_seconds': 60,
                'max_retries': 3,
                'min_confidence_threshold': 0.7,
                'max_complexity_threshold': 0.8,
                'criticality_levels': ['high', 'critical'],
                'cost_per_1k_tokens': 0.015,
                'daily_token_limit': None,
                'requests_per_minute': 60,
                'api_config': {}
            }
        }
        
        self._last_cache_update = datetime.utcnow()
    
    async def log_usage(
        self,
        provider_name: str,
        model_name: str,
        operation_type: str,
        tokens_used: int,
        response_time_ms: int,
        success: bool,
        confidence_score: Optional[float] = None,
        job_id: Optional[str] = None,
        user_id: Optional[str] = None,
        error_details: Optional[str] = None,
        request_metadata: Optional[Dict[str, Any]] = None
    ):
        """Log LLM usage for monitoring and cost tracking"""
        
        try:
            # Calculate estimated cost
            config = await self.get_provider_config(provider_name)
            cost_per_1k = config.get('cost_per_1k_tokens', 0.0) if config else 0.0
            estimated_cost = (tokens_used / 1000.0) * cost_per_1k
            
            usage_log = LLMUsageLog(
                provider_name=provider_name,
                model_name=model_name,
                operation_type=operation_type,
                job_id=job_id,
                user_id=user_id,
                tokens_used=tokens_used,
                response_time_ms=response_time_ms,
                success=success,
                confidence_score=confidence_score,
                estimated_cost=estimated_cost,
                request_metadata=request_metadata or {},
                error_details=error_details
            )
            
            async with AsyncSessionLocal() as db:
                db.add(usage_log)
                await db.commit()
                
            logger.info(f"📊 Logged LLM usage: {provider_name} - {tokens_used} tokens - ${estimated_cost:.4f}")
            
        except Exception as e:
            logger.error(f"❌ Failed to log LLM usage: {str(e)}")
    
    async def get_daily_usage(self, provider_name: str, date: datetime = None) -> Dict[str, Any]:
        """Get daily usage statistics for a provider"""
        
        if not date:
            date = datetime.utcnow().date()
        
        start_date = datetime.combine(date, datetime.min.time())
        end_date = start_date + timedelta(days=1)
        
        try:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(LLMUsageLog)
                    .where(
                        and_(
                            LLMUsageLog.provider_name == provider_name,
                            LLMUsageLog.created_at >= start_date,
                            LLMUsageLog.created_at < end_date
                        )
                    )
                )
                logs = result.scalars().all()
                
                total_tokens = sum(log.tokens_used for log in logs)
                total_cost = sum(log.estimated_cost for log in logs)
                total_requests = len(logs)
                successful_requests = sum(1 for log in logs if log.success)
                
                return {
                    'date': date.isoformat(),
                    'provider': provider_name,
                    'total_tokens': total_tokens,
                    'total_cost': total_cost,
                    'total_requests': total_requests,
                    'successful_requests': successful_requests,
                    'success_rate': successful_requests / total_requests if total_requests > 0 else 0.0,
                    'average_tokens_per_request': total_tokens / total_requests if total_requests > 0 else 0
                }
                
        except Exception as e:
            logger.error(f"❌ Failed to get daily usage for {provider_name}: {str(e)}")
            return {
                'date': date.isoformat(),
                'provider': provider_name,
                'total_tokens': 0,
                'total_cost': 0.0,
                'total_requests': 0,
                'successful_requests': 0,
                'success_rate': 0.0,
                'average_tokens_per_request': 0
            }
    
    async def check_rate_limits(self, provider_name: str) -> bool:
        """Check if provider is within rate limits"""
        
        config = await self.get_provider_config(provider_name)
        if not config:
            return False
        
        # Check daily token limit
        daily_limit = config.get('daily_token_limit')
        if daily_limit:
            daily_usage = await self.get_daily_usage(provider_name)
            if daily_usage['total_tokens'] >= daily_limit:
                logger.warning(f"⚠️ Daily token limit exceeded for {provider_name}")
                return False
        
        # TODO: Implement requests per minute checking with Redis
        
        return True


# Global service instance
llm_config_service = LLMConfigService()