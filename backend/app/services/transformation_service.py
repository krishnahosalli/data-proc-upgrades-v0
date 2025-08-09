"""Enhanced transformation service with multi-model support"""

import asyncio
import logging
from typing import Dict, Any, List
from datetime import datetime

from app.services.llm_service import llm_service  # Use real LLM service

logger = logging.getLogger(__name__)

class TransformationService:
    """Service for code transformation with multi-model support"""
    
    async def transform_code(
        self,
        code_content: str,
        current_version: str,
        target_version: str,
        language: str,
        dependencies: List[Dict[str, Any]],
        analysis_result: Dict[str, Any] = None,
        job_criticality: str = "medium",
        use_hybrid: bool = True,
        framework: str = "spark"
    ) -> Dict[str, Any]:
        """Transform code using hybrid LLM+AST service with maximum precision"""
        
        logger.info(f"🔄 Starting {'HYBRID' if use_hybrid else 'AI-only'} code transformation: {current_version} → {target_version}")
        
        try:
            if use_hybrid:
                # Use hybrid AI + AST transformation for maximum precision
                transformation_result = await llm_service.transform_code_hybrid(
                    code_content=code_content,
                    current_version=current_version,
                    target_version=target_version,
                    language=language,
                    dependencies=dependencies,
                    analysis_result=analysis_result or {},
                    job_criticality=job_criticality,
                    framework=framework
                )
            else:
                # Use AI-only transformation
                transformation_result = await llm_service.transform_code(
                    code_content=code_content,
                    current_version=current_version,
                    target_version=target_version,
                    language=language,
                    dependencies=dependencies,
                    analysis_result=analysis_result or {},
                    job_criticality=job_criticality
                )
            
            # Enhance result with additional metadata
            transformation_result.update({
                "transformation_service_version": "3.0-hybrid",
                "language": language,
                "framework": framework,
                "dependency_count": len(dependencies),
                "job_criticality": job_criticality,
                "hybrid_mode": use_hybrid,
                "transformation_timestamp": datetime.now().isoformat()
            })
            
            logger.info(f"✅ Code transformation completed with confidence: {transformation_result.get('transformation_confidence', 0):.2f}")
            
            return transformation_result
            
        except Exception as e:
            logger.error(f"❌ Code transformation failed: {str(e)}")
            return {
                "error": str(e),
                "transformation_confidence": 0.0,
                "transformation_timestamp": datetime.now().isoformat(),
                "fallback_used": True
            }

# Global instance
transformation_service = TransformationService()
