#!/usr/bin/env python3
"""
Setup script to initialize LLM provider configuration in the database
Run this after setting up API keys to enable the AI-powered features
"""

import asyncio
import sys
import os
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings
from app.models.llm_config import LLMProviderConfig
from app.core.database import Base

async def setup_llm_providers():
    """Initialize LLM provider configurations"""
    
    # Create async engine
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=True,
        future=True
    )
    
    # Create tables if they don't exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create session
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        
        # Check if providers already exist
        from sqlalchemy import select
        result = await session.execute(select(LLMProviderConfig))
        existing_providers = result.scalars().all()
        
        if existing_providers:
            print("✅ LLM providers already configured:")
            for provider in existing_providers:
                print(f"   - {provider.provider_name}: {'Enabled' if provider.is_enabled else 'Disabled'}")
            return
        
        print("🔧 Setting up LLM provider configurations...")
        
        # OpenAI (Primary)
        openai_config = LLMProviderConfig(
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
            api_config={}
        )
        
        # Anthropic (Secondary)
        anthropic_config = LLMProviderConfig(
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
            api_config={}
        )
        
        # Google Gemini (Disabled by default)
        google_config = LLMProviderConfig(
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
            criticality_levels=["critical"],
            cost_per_1k_tokens=0.0075,
            daily_token_limit=None,
            requests_per_minute=60,
            api_config={}
        )
        
        # Groq (Disabled by default)
        groq_config = LLMProviderConfig(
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
            criticality_levels=["critical"],
            cost_per_1k_tokens=0.0008,
            daily_token_limit=None,
            requests_per_minute=30,
            api_config={}
        )
        
        # Add all providers
        session.add_all([openai_config, anthropic_config, google_config, groq_config])
        await session.commit()
        
        print("✅ LLM provider configurations created successfully!")
        print("\n📋 Configuration Summary:")
        print("   • OpenAI (GPT-4 Turbo): Primary provider")
        print("   • Anthropic (Claude 3.5): Secondary provider") 
        print("   • Google (Gemini 1.5): Available but disabled")
        print("   • Groq (Llama 3.1): Available but disabled")
        print("\n🔐 Next Steps:")
        print("   1. Add your API keys to backend/.env:")
        print("      OPENAI_API_KEY=your_openai_key")
        print("      ANTHROPIC_API_KEY=your_anthropic_key")
        print("   2. Restart the backend service")
        print("   3. Test the AI features in the web interface")
        
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(setup_llm_providers())
