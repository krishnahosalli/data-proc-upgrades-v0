"""
Dataproc Upgrade Platform - Main FastAPI Application
Enhanced with scheduled discovery and background jobs
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import logging
import time
import strawberry
from strawberry.fastapi import GraphQLRouter
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, Base
from app.core.redis import redis_service
from app.core.logging import setup_logging
from app.api.auth import auth_router
from app.api.health import health_router
from app.api.jobs import router as jobs_router
# from app.api.transformations import transformations_router  # Not implemented yet
from app.api.execution import execution_router
from app.api.parity import parity_router
from app.api.scm import router as scm_router
from app.api.analytics import analytics_router
from app.api.bulk_operations import bulk_router
from app.api.audit import audit_router
from app.api.validation_results import validation_router
from app.api.staging import staging_router
from app.api.production_deployment import production_deployment_router
from app.api.discovery import discovery_router
from app.api.admin import admin_router
from app.api.pipelines import router as pipelines_router
from app.graphql.schema import schema as graphql_schema
from app.services.scheduler_service import scheduler_service

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("🚀 Starting Dataproc Upgrade Platform...")
    
    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ Database initialized")
    
    # Test Redis connection
    try:
        await redis_service.ping()
        logger.info("✅ Redis connection established")
    except Exception as e:
        logger.error(f"❌ Redis connection failed: {e}")
    
    # Start scheduler service
    try:
        await scheduler_service.start()
        logger.info("✅ Scheduler service started")
    except Exception as e:
        logger.error(f"❌ Scheduler service failed to start: {e}")
    
    logger.info("✅ Application startup complete")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down Dataproc Upgrade Platform...")
    
    # Stop scheduler
    try:
        await scheduler_service.stop()
        logger.info("✅ Scheduler service stopped")
    except Exception as e:
        logger.error(f"❌ Error stopping scheduler: {e}")
    
    # Close connections
    await redis_service.close()
    await engine.dispose()
    logger.info("✅ Application shutdown complete")

# Create FastAPI app
app = FastAPI(
    title="Dataproc Upgrade Platform API",
    description="Automated Dataproc upgrade platform with AI-powered code transformation and scheduled discovery",
    version="1.0.0",
    docs_url="/docs" if settings.ENVIRONMENT == "development" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT == "development" else None,
    lifespan=lifespan
)

# Security middleware
if hasattr(settings, 'ALLOWED_HOSTS'):
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS
    )

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

# Include routers
app.include_router(health_router, prefix="/health", tags=["health"])
app.include_router(auth_router, prefix="/auth", tags=["authentication"])
app.include_router(discovery_router, prefix="/discovery", tags=["discovery"])
app.include_router(admin_router, prefix="/admin", tags=["admin"])
app.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
# app.include_router(transformations_router, prefix="/transformations", tags=["transformations"])  # Not implemented yet
app.include_router(execution_router, prefix="/execution", tags=["execution"])
app.include_router(parity_router, prefix="/parity", tags=["parity"])
app.include_router(scm_router, prefix="/scm", tags=["scm"])
app.include_router(analytics_router, prefix="/analytics", tags=["analytics"])
app.include_router(bulk_router, prefix="/bulk", tags=["bulk-operations"])
app.include_router(audit_router, prefix="/audit", tags=["audit"])
app.include_router(validation_router, prefix="/validation", tags=["validation"])
app.include_router(staging_router, prefix="/staging", tags=["staging"])
app.include_router(production_deployment_router, prefix="/production-deployment", tags=["production-deployment"])
app.include_router(pipelines_router, prefix="/pipelines", tags=["pipelines"])

# GraphQL endpoint
graphql_app = GraphQLRouter(graphql_schema)
app.include_router(graphql_app, prefix="/graphql")

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with system status"""
    scheduler_status = await scheduler_service.get_scheduler_status()
    
    return {
        "message": "Dataproc Upgrade Platform API",
        "version": "1.0.0",
        "status": "running",
        "environment": settings.ENVIRONMENT,
        "features": {
            "scheduled_discovery": scheduler_status['status'] == 'running',
            "background_jobs": len(scheduler_status.get('jobs', [])),
            "last_discovery": scheduler_status.get('last_discovery')
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENVIRONMENT == "development",
        log_level="info"
    )
