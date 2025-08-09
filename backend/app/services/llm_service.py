"""Real LLM service with dynamic configuration from database"""

import asyncio
import json
import logging
from typing import Dict, Any, List, Optional
from enum import Enum
import time
from datetime import datetime

# Real LLM API imports
import openai
import anthropic
import google.generativeai as genai
from groq import Groq

from app.core.config import settings
from app.core.redis import redis_service
from app.services.llm_config_service import llm_config_service
from app.services.ast_transformation_engine import precision_transformer

logger = logging.getLogger(__name__)


class LLMProvider(Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    GROQ = "groq"


class DynamicLLMService:
    """LLM service with dynamic database-driven configuration"""
    
    def __init__(self):
        self.redis = redis_service
        self.config_service = llm_config_service
        
        # Initialize API clients
        self._init_clients()
    
    def _init_clients(self):
        """Initialize real LLM API clients"""
        try:
            # Initialize clients to None first
            self.openai_client = None
            self.anthropic_client = None
            self.groq_client = None
            
            # OpenAI client
            openai_key = getattr(settings, 'OPENAI_API_KEY', None)
            if openai_key and not openai_key.startswith('sk-test-placeholder'):
                self.openai_client = openai.AsyncOpenAI(api_key=openai_key)
            
            # Anthropic client  
            anthropic_key = getattr(settings, 'ANTHROPIC_API_KEY', None)
            if anthropic_key and not anthropic_key.startswith('sk-ant-placeholder'):
                self.anthropic_client = anthropic.AsyncAnthropic(api_key=anthropic_key)
            
            # Google AI client
            google_key = getattr(settings, 'GOOGLE_API_KEY', None)
            if google_key and not google_key.startswith('AIza-placeholder'):
                genai.configure(api_key=google_key)
            
            # Groq client
            groq_key = getattr(settings, 'GROQ_API_KEY', None)
            if groq_key and not groq_key.startswith('gsk_placeholder'):
                self.groq_client = Groq(api_key=groq_key)
            
            logger.info("✅ Dynamic LLM clients initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize LLM clients: {str(e)}")
            # Don't raise - allow service to start without valid API keys
            self.openai_client = None
            self.anthropic_client = None
            self.groq_client = None

    async def analyze_code(
        self,
        code_content: str,
        current_version: str,
        dependencies: List[str],
        target_version: Optional[str] = None,
        job_criticality: str = "medium",
        job_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Dynamic AI-powered code analysis with database configuration"""
        
        logger.info(f"🔍 Starting DYNAMIC AI code analysis for version {current_version} → {target_version}")
        
        try:
            # Get dynamic provider configuration
            primary_provider = await self.config_service.get_primary_provider()
            if not primary_provider:
                logger.warning("⚠️ No primary provider configured, using fallback")
                return await self._fallback_analysis(code_content, current_version, target_version)
            
            # Check rate limits
            if not await self.config_service.check_rate_limits(primary_provider):
                logger.warning(f"⚠️ Rate limit exceeded for {primary_provider}, trying alternatives")
                enabled_providers = await self.config_service.get_enabled_providers()
                for provider in enabled_providers:
                    if provider != primary_provider and await self.config_service.check_rate_limits(provider):
                        primary_provider = provider
                        break
                else:
                    return await self._fallback_analysis(code_content, current_version, target_version)
            
            # Create analysis prompt
            prompt = self._create_analysis_prompt(code_content, current_version, target_version, dependencies)
            
            # Primary analysis with usage tracking
            start_time = time.time()
            primary_result = await self._analyze_with_provider(primary_provider, prompt)
            response_time = int((time.time() - start_time) * 1000)
            
            # Log usage
            await self.config_service.log_usage(
                provider_name=primary_provider,
                model_name=primary_result.get('model', 'unknown'),
                operation_type='analyze',
                tokens_used=primary_result.get('tokens_used', 0),
                response_time_ms=response_time,
                success=True,
                confidence_score=primary_result.get('confidence', 0),
                job_id=job_id,
                user_id=user_id,
                request_metadata={'operation': 'code_analysis', 'current_version': current_version, 'target_version': target_version}
            )
            
            # Determine if secondary analysis needed based on dynamic config
            should_use_secondary = await self.config_service.should_use_secondary(
                primary_confidence=primary_result.get("confidence", 0),
                complexity=primary_result.get("complexity", 0),
                criticality=job_criticality,
                primary_provider=primary_provider
            )
            
            if should_use_secondary:
                secondary_provider = await self.config_service.get_secondary_provider()
                if secondary_provider and await self.config_service.check_rate_limits(secondary_provider):
                    logger.info(f"🔄 Running secondary analysis with {secondary_provider}")
                    
                    start_time = time.time()
                    secondary_result = await self._analyze_with_provider(secondary_provider, prompt)
                    response_time = int((time.time() - start_time) * 1000)
                    
                    # Log secondary usage
                    await self.config_service.log_usage(
                        provider_name=secondary_provider,
                        model_name=secondary_result.get('model', 'unknown'),
                        operation_type='analyze_secondary',
                        tokens_used=secondary_result.get('tokens_used', 0),
                        response_time_ms=response_time,
                        success=True,
                        confidence_score=secondary_result.get('confidence', 0),
                        job_id=job_id,
                        user_id=user_id,
                        request_metadata={'operation': 'secondary_analysis', 'primary_provider': primary_provider}
                    )
                    
                    # Combine results
                    return self._combine_analysis_results(primary_result, secondary_result)
            
            return primary_result
            
        except Exception as e:
            logger.error(f"❌ Dynamic AI analysis failed: {str(e)}")
            
            # Log failed usage
            if 'primary_provider' in locals():
                await self.config_service.log_usage(
                    provider_name=primary_provider,
                    model_name='unknown',
                    operation_type='analyze',
                    tokens_used=0,
                    response_time_ms=0,
                    success=False,
                    job_id=job_id,
                    user_id=user_id,
                    error_details=str(e)
                )
            
            return await self._fallback_analysis(code_content, current_version, target_version)

    async def _analyze_with_provider(self, provider_name: str, prompt: str) -> Dict[str, Any]:
        """Execute analysis with specific provider using dynamic config"""
        
        # Get provider configuration
        config = await self.config_service.get_provider_config(provider_name)
        if not config:
            raise ValueError(f"No configuration found for provider: {provider_name}")
        
        try:
            if provider_name == "openai":
                return await self._openai_analyze(prompt, config)
            elif provider_name == "anthropic":
                return await self._anthropic_analyze(prompt, config)
            elif provider_name == "google":
                return await self._google_analyze(prompt, config)
            elif provider_name == "groq":
                return await self._groq_analyze(prompt, config)
            else:
                raise ValueError(f"Unsupported provider: {provider_name}")
                
        except Exception as e:
            logger.error(f"❌ Analysis failed with {provider_name}: {str(e)}")
            raise

    async def _openai_analyze(self, prompt: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Real OpenAI GPT analysis with dynamic configuration"""
        
        response = await self.openai_client.chat.completions.create(
            model=config["model_name"],
            messages=[
                {"role": "system", "content": "You are an expert software engineer specializing in Dataproc and Spark upgrades."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"],
            response_format={"type": "json_object"}
        )
        
        result = json.loads(response.choices[0].message.content)
        result["provider"] = "openai"
        result["model"] = config["model_name"]
        result["tokens_used"] = response.usage.total_tokens if response.usage else 0
        
        return result

    async def _anthropic_analyze(self, prompt: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Real Anthropic Claude analysis with dynamic configuration"""
        
        response = await self.anthropic_client.messages.create(
            model=config["model_name"],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"],
            messages=[{
                "role": "user",
                "content": f"You are an expert software engineer. Analyze this code and respond in JSON format:\n\n{prompt}"
            }]
        )
        
        result = json.loads(response.content[0].text)
        result["provider"] = "anthropic"
        result["model"] = config["model_name"]
        result["tokens_used"] = response.usage.input_tokens + response.usage.output_tokens if response.usage else 0
        
        return result

    async def _google_analyze(self, prompt: str) -> Dict[str, Any]:
        """Real Google Gemini analysis"""
        
        config = self.model_configs[LLMProvider.GOOGLE]
        model = genai.GenerativeModel(config["model"])
        
        response = await model.generate_content_async(
            f"You are an expert software engineer. Analyze this code and respond in JSON format:\n\n{prompt}",
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=config["max_tokens"],
                temperature=config["temperature"]
            )
        )
        
        result = json.loads(response.text)
        result["provider"] = "google"
        result["model"] = config["model"]
        
        return result

    async def _groq_analyze(self, prompt: str) -> Dict[str, Any]:
        """Real Groq analysis"""
        
        config = self.model_configs[LLMProvider.GROQ]
        
        response = self.groq_client.chat.completions.create(
            model=config["model"],
            messages=[
                {"role": "system", "content": "You are an expert software engineer specializing in Dataproc upgrades."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"]
        )
        
        result = json.loads(response.choices[0].message.content)
        result["provider"] = "groq"
        result["model"] = config["model"]
        
        return result

    async def _transform_with_provider(self, provider: LLMProvider, prompt: str) -> Dict[str, Any]:
        """Execute real transformation with specific LLM provider"""
        
        try:
            if provider == LLMProvider.OPENAI:
                return await self._openai_transform(prompt)
            elif provider == LLMProvider.ANTHROPIC:
                return await self._anthropic_transform(prompt)
            elif provider == LLMProvider.GOOGLE:
                return await self._google_transform(prompt)
            elif provider == LLMProvider.GROQ:
                return await self._groq_transform(prompt)
            else:
                raise ValueError(f"Unsupported provider: {provider}")
                
        except Exception as e:
            logger.error(f"❌ Transformation failed with {provider.value}: {str(e)}")
            raise

    async def _openai_transform(self, prompt: str) -> Dict[str, Any]:
        """Real OpenAI code transformation"""
        
        config = self.model_configs[LLMProvider.OPENAI]
        
        response = await self.openai_client.chat.completions.create(
            model=config["model"],
            messages=[
                {"role": "system", "content": "You are an expert code transformation specialist."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"],
            response_format={"type": "json_object"}
        )
        
        result = json.loads(response.choices[0].message.content)
        result["provider"] = "openai"
        
        return result

    async def _openai_transform_with_config(self, prompt: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Real OpenAI code transformation with dynamic configuration"""
        
        response = await self.openai_client.chat.completions.create(
            model=config["model_name"],
            messages=[
                {"role": "system", "content": "You are an expert code transformation specialist."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"],
            response_format={"type": "json_object"}
        )
        
        result = json.loads(response.choices[0].message.content)
        result["provider"] = "openai"
        result["model"] = config["model_name"]
        result["tokens_used"] = response.usage.total_tokens if response.usage else 0
        
        return result

    async def _anthropic_transform(self, prompt: str) -> Dict[str, Any]:
        """Real Anthropic code transformation"""
        
        config = self.model_configs[LLMProvider.ANTHROPIC]
        
        response = await self.anthropic_client.messages.create(
            model=config["model"],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"],
            messages=[{
                "role": "user",
                "content": f"You are an expert code transformation specialist. Transform this code and respond in JSON format:\n\n{prompt}"
            }]
        )
        
        result = json.loads(response.content[0].text)
        result["provider"] = "anthropic"
        
        return result

    async def _anthropic_transform_with_config(self, prompt: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Real Anthropic code transformation with dynamic configuration"""
        
        response = await self.anthropic_client.messages.create(
            model=config["model_name"],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"],
            messages=[{
                "role": "user",
                "content": f"You are an expert code transformation specialist. Transform this code and respond in JSON format:\n\n{prompt}"
            }]
        )
        
        result = json.loads(response.content[0].text)
        result["provider"] = "anthropic"
        result["model"] = config["model_name"]
        result["tokens_used"] = response.usage.input_tokens + response.usage.output_tokens if response.usage else 0
        
        return result

    async def _google_transform(self, prompt: str) -> Dict[str, Any]:
        """Real Google Gemini transformation"""
        
        config = self.model_configs[LLMProvider.GOOGLE]
        model = genai.GenerativeModel(config["model"])
        
        response = await model.generate_content_async(
            f"You are an expert code transformation specialist. Transform this code and respond in JSON format:\n\n{prompt}",
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=config["max_tokens"],
                temperature=config["temperature"]
            )
        )
        
        result = json.loads(response.text)
        result["provider"] = "google"
        
        return result

    async def _google_transform_with_config(self, prompt: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Real Google Gemini transformation with dynamic configuration"""
        
        model = genai.GenerativeModel(config["model_name"])
        
        response = await model.generate_content_async(
            f"You are an expert code transformation specialist. Transform this code and respond in JSON format:\n\n{prompt}",
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=config["max_tokens"],
                temperature=config["temperature"]
            )
        )
        
        result = json.loads(response.text)
        result["provider"] = "google"
        result["model"] = config["model_name"]
        
        return result

    async def _groq_transform(self, prompt: str) -> Dict[str, Any]:
        """Real Groq transformation"""
        
        config = self.model_configs[LLMProvider.GROQ]
        
        response = self.groq_client.chat.completions.create(
            model=config["model"],
            messages=[
                {"role": "system", "content": "You are an expert code transformation specialist."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"]
        )
        
        result = json.loads(response.choices[0].message.content)
        result["provider"] = "groq"
        
        return result

    async def _groq_transform_with_config(self, prompt: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Real Groq transformation with dynamic configuration"""
        
        response = self.groq_client.chat.completions.create(
            model=config["model_name"],
            messages=[
                {"role": "system", "content": "You are an expert code transformation specialist."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"]
        )
        
        result = json.loads(response.choices[0].message.content)
        result["provider"] = "groq"
        result["model"] = config["model_name"]
        
        return result

    async def _validate_with_provider(self, provider: LLMProvider, prompt: str) -> Dict[str, Any]:
        """Execute real validation with specific LLM provider"""
        
        try:
            if provider == LLMProvider.OPENAI:
                return await self._openai_validate(prompt)
            elif provider == LLMProvider.ANTHROPIC:
                return await self._anthropic_validate(prompt)
            elif provider == LLMProvider.GOOGLE:
                return await self._google_validate(prompt)
            elif provider == LLMProvider.GROQ:
                return await self._groq_validate(prompt)
            else:
                raise ValueError(f"Unsupported provider: {provider}")
                
        except Exception as e:
            logger.error(f"❌ Validation failed with {provider.value}: {str(e)}")
            raise

    async def _openai_validate(self, prompt: str) -> Dict[str, Any]:
        """Real OpenAI validation"""
        
        config = self.model_configs[LLMProvider.OPENAI]
        
        response = await self.openai_client.chat.completions.create(
            model=config["model"],
            messages=[
                {"role": "system", "content": "You are an expert code validation specialist."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"],
            response_format={"type": "json_object"}
        )
        
        result = json.loads(response.choices[0].message.content)
        result["provider"] = "openai"
        
        return result

    async def _openai_validate_with_config(self, prompt: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Real OpenAI validation with dynamic configuration"""
        
        response = await self.openai_client.chat.completions.create(
            model=config["model_name"],
            messages=[
                {"role": "system", "content": "You are an expert code validation specialist."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"],
            response_format={"type": "json_object"}
        )
        
        result = json.loads(response.choices[0].message.content)
        result["provider"] = "openai"
        result["model"] = config["model_name"]
        result["tokens_used"] = response.usage.total_tokens if response.usage else 0
        
        return result

    async def _anthropic_validate(self, prompt: str) -> Dict[str, Any]:
        """Real Anthropic validation"""
        
        config = self.model_configs[LLMProvider.ANTHROPIC]
        
        response = await self.anthropic_client.messages.create(
            model=config["model"],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"],
            messages=[{
                "role": "user",
                "content": f"You are an expert code validation specialist. Validate this transformation and respond in JSON format:\n\n{prompt}"
            }]
        )
        
        result = json.loads(response.content[0].text)
        result["provider"] = "anthropic"
        
        return result

    async def _anthropic_validate_with_config(self, prompt: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Real Anthropic validation with dynamic configuration"""
        
        response = await self.anthropic_client.messages.create(
            model=config["model_name"],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"],
            messages=[{
                "role": "user",
                "content": f"You are an expert code validation specialist. Validate this transformation and respond in JSON format:\n\n{prompt}"
            }]
        )
        
        result = json.loads(response.content[0].text)
        result["provider"] = "anthropic"
        result["model"] = config["model_name"]
        result["tokens_used"] = response.usage.input_tokens + response.usage.output_tokens if response.usage else 0
        
        return result

    async def _google_validate(self, prompt: str) -> Dict[str, Any]:
        """Real Google Gemini validation"""
        
        config = self.model_configs[LLMProvider.GOOGLE]
        model = genai.GenerativeModel(config["model"])
        
        response = await model.generate_content_async(
            f"You are an expert code validation specialist. Validate this transformation and respond in JSON format:\n\n{prompt}",
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=config["max_tokens"],
                temperature=config["temperature"]
            )
        )
        
        result = json.loads(response.text)
        result["provider"] = "google"
        
        return result

    async def _google_validate_with_config(self, prompt: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Real Google Gemini validation with dynamic configuration"""
        
        model = genai.GenerativeModel(config["model_name"])
        
        response = await model.generate_content_async(
            f"You are an expert code validation specialist. Validate this transformation and respond in JSON format:\n\n{prompt}",
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=config["max_tokens"],
                temperature=config["temperature"]
            )
        )
        
        result = json.loads(response.text)
        result["provider"] = "google"
        result["model"] = config["model_name"]
        
        return result

    async def _groq_validate(self, prompt: str) -> Dict[str, Any]:
        """Real Groq validation"""
        
        config = self.model_configs[LLMProvider.GROQ]
        
        response = self.groq_client.chat.completions.create(
            model=config["model"],
            messages=[
                {"role": "system", "content": "You are an expert code validation specialist."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"]
        )
        
        result = json.loads(response.choices[0].message.content)
        result["provider"] = "groq"
        
        return result

    async def _groq_validate_with_config(self, prompt: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Real Groq validation with dynamic configuration"""
        
        response = self.groq_client.chat.completions.create(
            model=config["model_name"],
            messages=[
                {"role": "system", "content": "You are an expert code validation specialist."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=config["max_tokens"],
            temperature=config["temperature"]
        )
        
        result = json.loads(response.choices[0].message.content)
        result["provider"] = "groq"
        result["model"] = config["model_name"]
        
        return result

    def _create_analysis_prompt(self, code: str, current_version: str, target_version: str, dependencies: List[str]) -> str:
        """Create detailed analysis prompt"""
        
        return f"""
Analyze this Dataproc/Spark code for upgrade compatibility from version {current_version} to {target_version}.

CODE TO ANALYZE:
```
{code[:2000]}  # Limit code size
```

DEPENDENCIES:
{', '.join(dependencies) if dependencies else 'None specified'}

Please provide a JSON response with the following structure:
{{
    "compatibility_score": 0.0-1.0,
    "risk_level": "low|medium|high|critical",
    "complexity": 0.0-1.0,
    "upgrade_feasible": true/false,
    "potential_issues": ["list of issues"],
    "recommendations": ["list of recommendations"],
    "deprecated_apis": ["list of deprecated APIs found"],
    "required_changes": ["list of required changes"],
    "confidence": 0.0-1.0,
    "analysis_summary": "Brief summary"
}}

Focus on:
1. API compatibility between versions
2. Deprecated function usage
3. Configuration changes needed
4. Dependency conflicts
5. Breaking changes impact
"""

    def _create_transformation_prompt(self, code: str, current_version: str, target_version: str, language: str, dependencies: List[str]) -> str:
        """Create detailed transformation prompt"""
        
        return f"""
Transform this {language} code from Dataproc version {current_version} to {target_version}.

ORIGINAL CODE:
```{language}
{code[:3000]}  # Limit code size
```

DEPENDENCIES:
{', '.join(dependencies) if dependencies else 'None'}

Please provide a JSON response with:
{{
    "transformed_code": "complete transformed code",
    "diff": "git-style diff showing changes",
    "changes_made": ["list of specific changes"],
    "rationale": "explanation of changes",
    "confidence": 0.0-1.0,
    "warnings": ["any warnings about the transformation"],
    "testing_recommendations": ["suggested tests"]
}}

Requirements:
1. Update deprecated APIs
2. Fix configuration changes
3. Update import statements
4. Preserve original functionality
5. Add comments explaining major changes
6. Ensure code is syntactically correct
"""

    def _create_validation_prompt(self, original: str, transformed: str, changes: List[str]) -> str:
        """Create validation prompt"""
        
        return f"""
Validate this code transformation for correctness and completeness.

ORIGINAL CODE:
```
{original[:2000]}
```

TRANSFORMED CODE:
```
{transformed[:2000]}
```

CHANGES MADE:
{', '.join(changes)}

Provide JSON response:
{{
    "is_valid": true/false,
    "syntax_correct": true/false,
    "semantic_preserved": true/false,
    "completeness_score": 0.0-1.0,
    "issues_found": ["list of issues"],
    "suggestions": ["improvement suggestions"],
    "confidence": 0.0-1.0,
    "validation_summary": "brief summary"
}}

Check for:
1. Syntax correctness
2. Functionality preservation
3. Completeness of transformation
4. Missing edge cases
5. Potential runtime issues
"""

    def _combine_analysis_results(self, primary: Dict[str, Any], secondary: Dict[str, Any]) -> Dict[str, Any]:
        """Combine results from multiple LLM providers"""
        
        # Calculate weighted average based on confidence
        primary_confidence = primary.get("confidence", 0.5)
        secondary_confidence = secondary.get("confidence", 0.5)
        
        total_confidence = primary_confidence + secondary_confidence
        primary_weight = primary_confidence / total_confidence if total_confidence > 0 else 0.5
        secondary_weight = secondary_confidence / total_confidence if total_confidence > 0 else 0.5
        
        return {
            "compatibility_score": (
                primary.get("compatibility_score", 0) * primary_weight +
                secondary.get("compatibility_score", 0) * secondary_weight
            ),
            "complexity": (
                primary.get("complexity", 0) * primary_weight +
                secondary.get("complexity", 0) * secondary_weight
            ),
            "risk_level": primary.get("risk_level", "medium"),  # Use primary for categorical
            "upgrade_feasible": primary.get("upgrade_feasible", True) and secondary.get("upgrade_feasible", True),
            "potential_issues": list(set(primary.get("potential_issues", []) + secondary.get("potential_issues", []))),
            "recommendations": list(set(primary.get("recommendations", []) + secondary.get("recommendations", []))),
            "confidence": (primary_confidence + secondary_confidence) / 2,
            "provider_agreement": self._calculate_agreement(primary, secondary),
            "primary_provider": primary.get("provider", "unknown"),
            "secondary_provider": secondary.get("provider", "unknown"),
            "analysis_summary": f"Combined analysis from {primary.get('provider', 'primary')} and {secondary.get('provider', 'secondary')}"
        }

    def _calculate_agreement(self, result1: Dict[str, Any], result2: Dict[str, Any]) -> float:
        """Calculate agreement between two LLM results"""
        
        # Compare numerical scores
        score_diff = abs(result1.get("compatibility_score", 0) - result2.get("compatibility_score", 0))
        complexity_diff = abs(result1.get("complexity", 0) - result2.get("complexity", 0))
        
        # Compare boolean values
        feasible_match = result1.get("upgrade_feasible", True) == result2.get("upgrade_feasible", True)
        
        # Calculate overall agreement
        agreement = (
            (1.0 - score_diff) * 0.4 +
            (1.0 - complexity_diff) * 0.4 +
            (1.0 if feasible_match else 0.0) * 0.2
        )
        
        return max(0.0, min(1.0, agreement))

    def _fallback_analysis(self, code: str, current_version: str, target_version: str) -> Dict[str, Any]:
        """Fallback analysis when AI fails"""
        
        logger.warning("🔄 Using fallback analysis due to AI failure")
        
        return {
            "compatibility_score": 0.7,
            "risk_level": "medium",
            "complexity": 0.5,
            "upgrade_feasible": True,
            "potential_issues": ["Unable to perform AI analysis - manual review recommended"],
            "recommendations": ["Manual code review required", "Test thoroughly"],
            "confidence": 0.3,
            "provider": "fallback",
            "analysis_summary": "Fallback analysis - AI services unavailable"
        }

    def _fallback_transformation(self, code: str, current_version: str, target_version: str) -> Dict[str, Any]:
        """Fallback transformation when AI fails"""
        
        logger.warning("🔄 Using fallback transformation due to AI failure")
        
        return {
            "transformed_code": code,  # Return original code
            "diff": "# No transformation applied - AI services unavailable",
            "changes_made": [],
            "rationale": "AI transformation failed - manual transformation required",
            "confidence": 0.2,
            "warnings": ["AI transformation failed", "Manual intervention required"],
            "provider": "fallback"
        }

    def _fallback_validation(self, original: str, transformed: str) -> Dict[str, Any]:
        """Fallback validation when AI fails"""
        
        logger.warning("🔄 Using fallback validation due to AI failure")
        
        return {
            "is_valid": False,
            "syntax_correct": False,
            "semantic_preserved": False,
            "completeness_score": 0.0,
            "issues_found": ["AI validation failed"],
            "suggestions": ["Manual validation required"],
            "confidence": 0.1,
            "validation_summary": "Fallback validation - AI services unavailable"
        }

    async def transform_code(
        self,
        code_content: str,
        current_version: str,
        target_version: str,
        language: str,
        dependencies: List[Dict[str, Any]],
        analysis_result: Dict[str, Any] = None,
        job_criticality: str = "medium",
        job_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Dynamic AI-powered code transformation with database configuration"""
        
        logger.info(f"🔄 Starting DYNAMIC AI code transformation: {current_version} → {target_version}")
        
        try:
            # Get dynamic provider configuration
            primary_provider = await self.config_service.get_primary_provider()
            if not primary_provider:
                logger.warning("⚠️ No primary provider configured, using fallback")
                return self._fallback_transformation(code_content, current_version, target_version)
            
            # Check rate limits
            if not await self.config_service.check_rate_limits(primary_provider):
                logger.warning(f"⚠️ Rate limit exceeded for {primary_provider}, trying alternatives")
                enabled_providers = await self.config_service.get_enabled_providers()
                for provider in enabled_providers:
                    if provider != primary_provider and await self.config_service.check_rate_limits(provider):
                        primary_provider = provider
                        break
                else:
                    return self._fallback_transformation(code_content, current_version, target_version)
            
            # Create transformation prompt
            prompt = self._create_transformation_prompt(code_content, current_version, target_version, language, [dep.get('name', '') for dep in dependencies])
            
            # Primary transformation with usage tracking
            start_time = time.time()
            primary_result = await self._transform_with_provider_name(primary_provider, prompt)
            response_time = int((time.time() - start_time) * 1000)
            
            # Log usage
            await self.config_service.log_usage(
                provider_name=primary_provider,
                model_name=primary_result.get('model', 'unknown'),
                operation_type='transform',
                tokens_used=primary_result.get('tokens_used', 0),
                response_time_ms=response_time,
                success=True,
                confidence_score=primary_result.get('confidence', 0),
                job_id=job_id,
                user_id=user_id,
                request_metadata={'operation': 'code_transformation', 'current_version': current_version, 'target_version': target_version}
            )
            
            # Add metadata to result
            primary_result.update({
                "transformation_confidence": primary_result.get("confidence", 0),
                "provider_used": primary_provider,
                "language": language,
                "transformation_timestamp": datetime.now().isoformat()
            })
            
            return primary_result
            
        except Exception as e:
            logger.error(f"❌ Dynamic AI transformation failed: {str(e)}")
            
            # Log failed usage
            if 'primary_provider' in locals():
                await self.config_service.log_usage(
                    provider_name=primary_provider,
                    model_name='unknown',
                    operation_type='transform',
                    tokens_used=0,
                    response_time_ms=0,
                    success=False,
                    job_id=job_id,
                    user_id=user_id,
                    error_details=str(e)
                )
            
            return self._fallback_transformation(code_content, current_version, target_version)

    async def _transform_with_provider_name(self, provider_name: str, prompt: str) -> Dict[str, Any]:
        """Execute transformation with specific provider using dynamic config"""
        
        # Get provider configuration
        config = await self.config_service.get_provider_config(provider_name)
        if not config:
            raise ValueError(f"No configuration found for provider: {provider_name}")
        
        try:
            if provider_name == "openai":
                return await self._openai_transform_with_config(prompt, config)
            elif provider_name == "anthropic":
                return await self._anthropic_transform_with_config(prompt, config)
            elif provider_name == "google":
                return await self._google_transform_with_config(prompt, config)
            elif provider_name == "groq":
                return await self._groq_transform_with_config(prompt, config)
            else:
                raise ValueError(f"Unsupported provider: {provider_name}")
                
        except Exception as e:
            logger.error(f"❌ Transformation failed with {provider_name}: {str(e)}")
            raise

    async def validate_transformation(
        self,
        original_code: str,
        transformed_code: str,
        changes_made: List[str],
        job_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Dynamic AI-powered transformation validation with database configuration"""
        
        logger.info("🔍 Starting DYNAMIC AI transformation validation")
        
        try:
            # Get dynamic provider configuration
            primary_provider = await self.config_service.get_primary_provider()
            if not primary_provider:
                logger.warning("⚠️ No primary provider configured, using fallback")
                return self._fallback_validation(original_code, transformed_code)
            
            # Check rate limits
            if not await self.config_service.check_rate_limits(primary_provider):
                logger.warning(f"⚠️ Rate limit exceeded for {primary_provider}, trying alternatives")
                enabled_providers = await self.config_service.get_enabled_providers()
                for provider in enabled_providers:
                    if provider != primary_provider and await self.config_service.check_rate_limits(provider):
                        primary_provider = provider
                        break
                else:
                    return self._fallback_validation(original_code, transformed_code)
            
            # Create validation prompt
            prompt = self._create_validation_prompt(original_code, transformed_code, changes_made)
            
            # Primary validation with usage tracking
            start_time = time.time()
            validation_result = await self._validate_with_provider_name(primary_provider, prompt)
            response_time = int((time.time() - start_time) * 1000)
            
            # Log usage
            await self.config_service.log_usage(
                provider_name=primary_provider,
                model_name=validation_result.get('model', 'unknown'),
                operation_type='validate',
                tokens_used=validation_result.get('tokens_used', 0),
                response_time_ms=response_time,
                success=True,
                confidence_score=validation_result.get('confidence', 0),
                job_id=job_id,
                user_id=user_id,
                request_metadata={'operation': 'transformation_validation'}
            )
            
            # Add compatibility with expected format
            validation_result.update({
                "valid": validation_result.get("is_valid", True),
                "errors": validation_result.get("issues_found", []),
                "provider_used": primary_provider,
                "validation_timestamp": datetime.now().isoformat()
            })
            
            return validation_result
            
        except Exception as e:
            logger.error(f"❌ Dynamic AI validation failed: {str(e)}")
            
            # Log failed usage
            if 'primary_provider' in locals():
                await self.config_service.log_usage(
                    provider_name=primary_provider,
                    model_name='unknown',
                    operation_type='validate',
                    tokens_used=0,
                    response_time_ms=0,
                    success=False,
                    job_id=job_id,
                    user_id=user_id,
                    error_details=str(e)
                )
            
            return self._fallback_validation(original_code, transformed_code)

    async def _validate_with_provider_name(self, provider_name: str, prompt: str) -> Dict[str, Any]:
        """Execute validation with specific provider using dynamic config"""
        
        # Get provider configuration
        config = await self.config_service.get_provider_config(provider_name)
        if not config:
            raise ValueError(f"No configuration found for provider: {provider_name}")
        
        try:
            if provider_name == "openai":
                return await self._openai_validate_with_config(prompt, config)
            elif provider_name == "anthropic":
                return await self._anthropic_validate_with_config(prompt, config)
            elif provider_name == "google":
                return await self._google_validate_with_config(prompt, config)
            elif provider_name == "groq":
                return await self._groq_validate_with_config(prompt, config)
            else:
                raise ValueError(f"Unsupported provider: {provider_name}")
                
        except Exception as e:
            logger.error(f"❌ Validation failed with {provider_name}: {str(e)}")
            raise

    async def transform_code_hybrid(
        self,
        code_content: str,
        current_version: str,
        target_version: str,
        language: str,
        dependencies: List[Dict[str, Any]],
        analysis_result: Dict[str, Any] = None,
        job_criticality: str = "medium",
        job_id: Optional[str] = None,
        user_id: Optional[str] = None,
        framework: str = "spark"
    ) -> Dict[str, Any]:
        """Hybrid AI + AST transformation for 100% precision and intelligence"""
        
        logger.info(f"🎯 Starting HYBRID AI+AST transformation: {current_version} → {target_version}")
        
        try:
            # Step 1: Apply precision AST transformations first
            logger.info("🔧 Phase 1: AST-based precision transformations")
            ast_result = precision_transformer.transform_code(
                code=code_content,
                language=language,
                current_version=current_version,
                target_version=target_version,
                framework=framework
            )
            
            # Use AST-transformed code as input for AI
            ast_transformed_code = ast_result.get("transformed_code", code_content)
            ast_changes = ast_result.get("changes_made", [])
            
            # Step 2: Apply AI-powered transformations for complex logic
            logger.info("🧠 Phase 2: AI-powered intelligent transformations")
            ai_result = await self.transform_code(
                code_content=ast_transformed_code,
                current_version=current_version,
                target_version=target_version,
                language=language,
                dependencies=dependencies,
                analysis_result=analysis_result,
                job_criticality=job_criticality,
                job_id=job_id,
                user_id=user_id
            )
            
            # Step 3: Combine results for comprehensive transformation
            final_code = ai_result.get("transformed_code", ast_transformed_code)
            ai_changes = ai_result.get("changes_made", [])
            
            # Generate comprehensive diff
            comprehensive_diff = self._generate_comprehensive_diff(
                code_content, ast_transformed_code, final_code
            )
            
            # Combine all changes and metadata
            all_changes = ast_changes + ai_changes
            combined_confidence = (
                ast_result.get("confidence", 0.95) * 0.4 +  # AST is very reliable
                ai_result.get("confidence", 0.8) * 0.6     # AI handles complex cases
            )
            
            hybrid_result = {
                "transformed_code": final_code,
                "original_code": code_content,
                "ast_intermediate_code": ast_transformed_code,
                "diff": comprehensive_diff,
                "ast_diff": ast_result.get("diff", ""),
                "ai_diff": ai_result.get("diff", ""),
                "changes_made": all_changes,
                "ast_changes": ast_changes,
                "ai_changes": ai_changes,
                "transformation_method": "Hybrid AI + AST",
                "transformation_confidence": combined_confidence,
                "precision_level": "maximum",
                "provider_used": ai_result.get("provider_used", "hybrid"),
                "language": language,
                "framework": framework,
                "warnings": list(set(ast_result.get("warnings", []) + ai_result.get("warnings", []))),
                "testing_recommendations": list(set(
                    ast_result.get("testing_recommendations", []) + 
                    ai_result.get("testing_recommendations", [])
                )),
                "transformation_stages": {
                    "stage_1_ast": {
                        "method": "AST + Framework Rules",
                        "changes": len(ast_changes),
                        "confidence": ast_result.get("confidence", 0.95)
                    },
                    "stage_2_ai": {
                        "method": "AI-powered",
                        "provider": ai_result.get("provider_used", "unknown"),
                        "changes": len(ai_changes),
                        "confidence": ai_result.get("confidence", 0.8)
                    }
                },
                "transformation_timestamp": datetime.now().isoformat()
            }
            
            # Log successful hybrid transformation
            if 'primary_provider' in locals():
                await self.config_service.log_usage(
                    provider_name="hybrid",
                    model_name="AST+AI",
                    operation_type='transform_hybrid',
                    tokens_used=ai_result.get('tokens_used', 0),
                    response_time_ms=0,
                    success=True,
                    confidence_score=combined_confidence,
                    job_id=job_id,
                    user_id=user_id,
                    request_metadata={
                        'operation': 'hybrid_transformation',
                        'ast_changes': len(ast_changes),
                        'ai_changes': len(ai_changes),
                        'framework': framework
                    }
                )
            
            logger.info(f"✅ Hybrid transformation completed: {len(ast_changes)} AST + {len(ai_changes)} AI changes")
            return hybrid_result
            
        except Exception as e:
            logger.error(f"❌ Hybrid transformation failed: {str(e)}")
            
            # Fallback to AI-only transformation
            logger.info("🔄 Falling back to AI-only transformation")
            return await self.transform_code(
                code_content=code_content,
                current_version=current_version,
                target_version=target_version,
                language=language,
                dependencies=dependencies,
                analysis_result=analysis_result,
                job_criticality=job_criticality,
                job_id=job_id,
                user_id=user_id
            )

    def _generate_comprehensive_diff(self, original: str, ast_intermediate: str, final: str) -> str:
        """Generate comprehensive diff showing all transformation stages"""
        
        import difflib
        
        # Original → Final diff
        original_lines = original.splitlines(keepends=True)
        final_lines = final.splitlines(keepends=True)
        
        diff = difflib.unified_diff(
            original_lines,
            final_lines,
            fromfile="original.py",
            tofile="transformed.py",
            lineterm=""
        )
        
        comprehensive_diff = "# COMPREHENSIVE TRANSFORMATION DIFF\n"
        comprehensive_diff += "# Stage 1: AST + Framework Rules\n"
        comprehensive_diff += "# Stage 2: AI-powered transformations\n\n"
        comprehensive_diff += "".join(diff)
        
        return comprehensive_diff

# Create global instance with dynamic configuration
llm_service = DynamicLLMService()
