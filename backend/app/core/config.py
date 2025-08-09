"""Application configuration settings"""

from pydantic_settings import BaseSettings
from typing import Optional
import os
from functools import lru_cache

class Settings(BaseSettings):
    """Application settings"""
    
    # App settings
    app_name: str = "Dataproc Upgrade Platform"
    environment: str = "development"
    ENVIRONMENT: str = "development"  # Capital ENVIRONMENT for main.py
    debug: bool = True
    LOG_LEVEL: str = "INFO"  # Capital LOG_LEVEL to match what logging.py expects
    
    # Database settings
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/dataproc_upgrades"
    database_url: str = "postgresql://postgres:password@localhost:5432/dataproc_upgrades"
    database_pool_size: int = 10
    database_max_overflow: int = 20
    
    # Redis settings
    REDIS_URL: str = "redis://localhost:6379/0"
    redis_url: str = "redis://localhost:6379/0"
    
    # Security settings
    secret_key: str = "your-secret-key-change-this-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    ALLOWED_HOSTS: list = ["*"]  # For TrustedHostMiddleware
    ALLOWED_ORIGINS: list = ["*"]  # For CORS
    
    # LLM API Keys
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    
    # Repository API Tokens (preserving existing functionality)
    github_token: Optional[str] = None
    gitlab_token: Optional[str] = None
    bitbucket_token: Optional[str] = None
    
    # Repository API Tokens
    github_token: Optional[str] = None
    gitlab_token: Optional[str] = None
    bitbucket_token: Optional[str] = None
    
    # Google Cloud settings
    google_cloud_project: Optional[str] = None
    google_cloud_region: str = "us-central1"
    google_application_credentials: Optional[str] = None
    google_cloud_credentials: Optional[str] = None  # Additional GCP credentials field
    
    # LLM Model Configuration
    primary_llm_provider: str = "openai"
    secondary_llm_provider: str = "anthropic"
    openai_model: str = "gpt-4-turbo-preview"
    anthropic_model: str = "claude-3-5-sonnet-20241022"
    google_model: str = "gemini-1.5-pro"
    groq_model: str = "llama-3.1-70b-versatile"
    llm_max_tokens: int = 4000
    llm_temperature: float = 0.1
    llm_timeout: int = 60
    llm_max_retries: int = 3
    
    # Email settings
    smtp_server: Optional[str] = None
    smtp_port: int = 587
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    
    # Slack settings
    slack_webhook_url: Optional[str] = None
    slack_token: Optional[str] = None
    
    # SSL/TLS Certificate settings
    ssl_cert_path: str = "/app/certs/pypl12.crt"
    ssl_verify: bool = True
    ca_bundle_path: Optional[str] = None
    
    # Logging settings
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False

@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()

# Create settings instance for import
settings = get_settings()
