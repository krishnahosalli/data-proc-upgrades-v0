"""
Data Lineage Validation Service
Validates data flow correctness and analyzes downstream impact
"""

import asyncio
import json
import logging
import re
from datetime import datetime
from typing import Dict, Any, List, Optional, Set, Tuple
from dataclasses import dataclass
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.job import Job, UpgradeRun

logger = logging.getLogger(__name__)

@dataclass
class DataSource:
    source_id: str
    source_type: str  # "table", "file", "api", "stream"
    location: str
    schema: Dict[str, Any]
    access_pattern: str

@dataclass
class DataTransformation:
    transformation_id: str
    transformation_type: str  # "filter", "join", "aggregate", "map", "custom"
    input_sources: List[str]
    output_target: str
    logic: str
    dependencies: List[str]

@dataclass
class DataFlow:
    flow_id: str
    sources: List[DataSource]
    transformations: List[DataTransformation]
    sinks: List[DataSource]
    flow_graph: Dict[str, Any]

class DataLineageService:
    """Enterprise-grade data lineage validation and impact analysis"""
    
    def __init__(self):
        self.lineage_cache = {}
        self.flow_patterns = self._initialize_flow_patterns()
        
    async def validate_data_lineage(
        self,
        job_id: str,
        original_code: str,
        transformed_code: str,
        expected_outputs: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Validate data lineage consistency between original and transformed code"""
        
        logger.info(f"🔍 Validating data lineage for job {job_id}")
        
        try:
            # Extract data flows from both versions
            original_flow = await self._extract_data_flow(original_code, "original")
            transformed_flow = await self._extract_data_flow(transformed_code, "transformed")
            
            # Validate flow consistency
            validation_results = await self._validate_flow_consistency(
                original_flow, transformed_flow, expected_outputs
            )
            
            # Analyze downstream impact
            impact_analysis = await self._analyze_downstream_impact(
                job_id, original_flow, transformed_flow
            )
            
            # Generate data quality checks
            quality_checks = await self._generate_data_quality_checks(
                transformed_flow
            )
            
            # Assess lineage risks
            risk_assessment = await self._assess_lineage_risks(
                original_flow, transformed_flow, validation_results
            )
            
            # Generate lineage documentation
            lineage_docs = await self._generate_lineage_documentation(
                original_flow, transformed_flow
            )
            
            # Compile final results
            lineage_validation = {
                "job_id": job_id,
                "timestamp": datetime.utcnow().isoformat(),
                "original_flow": self._serialize_flow(original_flow),
                "transformed_flow": self._serialize_flow(transformed_flow),
                "validation_results": validation_results,
                "impact_analysis": impact_analysis,
                "quality_checks": quality_checks,
                "risk_assessment": risk_assessment,
                "lineage_documentation": lineage_docs,
                "overall_score": self._calculate_lineage_score(validation_results, risk_assessment),
                "passed": validation_results.get("consistency_check", False) and 
                         risk_assessment.get("risk_level", "HIGH") in ["LOW", "MEDIUM"],
                "recommendations": self._generate_lineage_recommendations(
                    validation_results, risk_assessment, impact_analysis
                )
            }
            
            # Store results
            await self._store_lineage_results(job_id, lineage_validation)
            
            logger.info(f"✅ Data lineage validation completed: {lineage_validation['overall_score']:.2f} score")
            return lineage_validation
            
        except Exception as e:
            logger.error(f"❌ Data lineage validation failed: {str(e)}")
            raise
    
    async def _extract_data_flow(self, code: str, version: str) -> DataFlow:
        """Extract data flow from code using pattern analysis"""
        
        sources = []
        transformations = []
        sinks = []
        
        # Extract data sources using regex patterns
        source_patterns = [
            (r'spark\.read\.(?:parquet|csv|json|table)\s*\(\s*["\']([^"\']+)["\']', "file"),
            (r'spark\.sql\s*\(\s*["\'][^"\']*FROM\s+([^\s\'"]+)', "table"),
            (r'spark\.table\s*\(\s*["\']([^"\']+)["\']', "table"),
            (r'\.load\s*\(\s*["\']([^"\']+)["\']', "file"),
            (r'spark\.readStream\s*\.', "stream"),
            (r'spark\.read\.jdbc\s*\(', "database")
        ]
        
        source_id = 0
        for pattern, source_type in source_patterns:
            matches = re.findall(pattern, code, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if isinstance(match, tuple):
                    location = match[0]
                else:
                    location = match
                    
                sources.append(DataSource(
                    source_id=f"{version}_source_{source_id}",
                    source_type=source_type,
                    location=location,
                    schema=self._infer_schema(location, source_type),
                    access_pattern="read"
                ))
                source_id += 1
        
        # Extract transformations
        transformation_patterns = [
            (r'\.filter\s*\(\s*([^)]+)\)', "filter"),
            (r'\.select\s*\(\s*([^)]+)\)', "select"),
            (r'\.groupBy\s*\(\s*([^)]+)\)', "aggregate"),
            (r'\.join\s*\(\s*([^,]+),\s*([^)]+)\)', "join"),
            (r'\.withColumn\s*\(\s*([^,]+),\s*([^)]+)\)', "transform"),
            (r'\.agg\s*\(\s*([^)]+)\)', "aggregate"),
            (r'\.orderBy\s*\(\s*([^)]+)\)', "sort"),
            (r'\.distinct\s*\(\s*\)', "distinct"),
            (r'\.dropDuplicates\s*\(\s*([^)]*)\)', "dedup")
        ]
        
        trans_id = 0
        for pattern, trans_type in transformation_patterns:
            matches = re.findall(pattern, code, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                transformations.append(DataTransformation(
                    transformation_id=f"{version}_trans_{trans_id}",
                    transformation_type=trans_type,
                    input_sources=[],  # Would trace dependencies in real implementation
                    output_target="",
                    logic=str(match) if not isinstance(match, tuple) else str(match[0]),
                    dependencies=[]
                ))
                trans_id += 1
        
        # Extract data sinks
        sink_patterns = [
            (r'\.write\.(?:parquet|csv|json)\s*\(\s*["\']([^"\']+)["\']', "file"),
            (r'\.saveAsTable\s*\(\s*["\']([^"\']+)["\']', "table"),
            (r'\.save\s*\(\s*["\']([^"\']+)["\']', "file"),
            (r'\.writeStream\s*\.', "stream"),
            (r'\.write\.jdbc\s*\(', "database")
        ]
        
        sink_id = 0
        for pattern, sink_type in sink_patterns:
            matches = re.findall(pattern, code, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                sinks.append(DataSource(
                    source_id=f"{version}_sink_{sink_id}",
                    source_type=sink_type,
                    location=match if isinstance(match, str) else str(match),
                    schema={},
                    access_pattern="write"
                ))
                sink_id += 1
        
        return DataFlow(
            flow_id=f"flow_{version}",
            sources=sources,
            transformations=transformations,
            sinks=sinks,
            flow_graph=self._build_flow_graph(sources, transformations, sinks)
        )
    
    async def _validate_flow_consistency(
        self,
        original_flow: DataFlow,
        transformed_flow: DataFlow,
        expected_outputs: Optional[List[str]]
    ) -> Dict[str, Any]:
        """Validate that data flows are consistent between versions"""
        
        validation = {
            "consistency_check": True,
            "issues": [],
            "warnings": [],
            "source_comparison": {},
            "sink_comparison": {},
            "transformation_comparison": {},
            "data_integrity_checks": []
        }
        
        # Compare data sources
        original_sources = {src.location for src in original_flow.sources}
        transformed_sources = {src.location for src in transformed_flow.sources}
        
        missing_sources = original_sources - transformed_sources
        new_sources = transformed_sources - original_sources
        
        if missing_sources:
            validation["issues"].append(f"Missing data sources in transformed code: {list(missing_sources)}")
            validation["consistency_check"] = False
        
        if new_sources:
            validation["warnings"].append(f"New data sources in transformed code: {list(new_sources)}")
        
        validation["source_comparison"] = {
            "original_count": len(original_sources),
            "transformed_count": len(transformed_sources),
            "common_sources": len(original_sources & transformed_sources),
            "missing_sources": list(missing_sources),
            "new_sources": list(new_sources),
            "source_types_original": self._get_source_type_distribution(original_flow.sources),
            "source_types_transformed": self._get_source_type_distribution(transformed_flow.sources)
        }
        
        # Compare data sinks
        original_sinks = {sink.location for sink in original_flow.sinks}
        transformed_sinks = {sink.location for sink in transformed_flow.sinks}
        
        missing_sinks = original_sinks - transformed_sinks
        new_sinks = transformed_sinks - original_sinks
        
        if missing_sinks:
            validation["issues"].append(f"Missing output destinations: {list(missing_sinks)}")
            validation["consistency_check"] = False
        
        if expected_outputs:
            expected_set = set(expected_outputs)
            missing_expected = expected_set - transformed_sinks
            if missing_expected:
                validation["issues"].append(f"Missing expected outputs: {list(missing_expected)}")
                validation["consistency_check"] = False
        
        validation["sink_comparison"] = {
            "original_count": len(original_sinks),
            "transformed_count": len(transformed_sinks),
            "common_sinks": len(original_sinks & transformed_sinks),
            "missing_sinks": list(missing_sinks),
            "new_sinks": list(new_sinks)
        }
        
        # Compare transformations
        original_trans_types = [t.transformation_type for t in original_flow.transformations]
        transformed_trans_types = [t.transformation_type for t in transformed_flow.transformations]
        
        validation["transformation_comparison"] = {
            "original_count": len(original_trans_types),
            "transformed_count": len(transformed_trans_types),
            "complexity_change": len(transformed_trans_types) - len(original_trans_types),
            "transformation_types_original": self._count_transformation_types(original_trans_types),
            "transformation_types_transformed": self._count_transformation_types(transformed_trans_types)
        }
        
        # Check for significant complexity changes
        complexity_change = abs(validation["transformation_comparison"]["complexity_change"])
        if complexity_change > 10:
            validation["warnings"].append(f"Significant transformation complexity change: {complexity_change} operations")
        
        # Generate data integrity checks
        validation["data_integrity_checks"] = self._generate_integrity_checks(
            original_flow, transformed_flow
        )
        
        return validation
    
    async def _analyze_downstream_impact(
        self,
        job_id: str,
        original_flow: DataFlow,
        transformed_flow: DataFlow
    ) -> Dict[str, Any]:
        """Analyze impact on downstream data consumers"""
        
        impact_analysis = {
            "affected_outputs": [],
            "schema_changes": [],
            "performance_impact_estimate": "unknown",
            "downstream_dependencies": [],
            "risk_level": "LOW",
            "mitigation_strategies": []
        }
        
        # Identify changed outputs
        original_outputs = {sink.location for sink in original_flow.sinks}
        transformed_outputs = {sink.location for sink in transformed_flow.sinks}
        
        affected_outputs = original_outputs.symmetric_difference(transformed_outputs)
        impact_analysis["affected_outputs"] = list(affected_outputs)
        
        if affected_outputs:
            # Find downstream dependencies
            impact_analysis["downstream_dependencies"] = await self._find_downstream_dependencies(
                affected_outputs
            )
            
            # Assess risk level based on dependencies
            critical_deps = [dep for dep in impact_analysis["downstream_dependencies"] 
                           if dep.get("criticality", "").upper() == "HIGH"]
            
            if critical_deps:
                impact_analysis["risk_level"] = "HIGH"
                impact_analysis["mitigation_strategies"].extend([
                    "Create backup of original data outputs",
                    "Implement gradual rollout strategy",
                    "Set up data quality monitoring",
                    "Coordinate with downstream teams"
                ])
            elif impact_analysis["downstream_dependencies"]:
                impact_analysis["risk_level"] = "MEDIUM"
                impact_analysis["mitigation_strategies"].extend([
                    "Notify downstream consumers",
                    "Provide migration timeline",
                    "Test with downstream systems"
                ])
        
        # Estimate performance impact
        original_complexity = len(original_flow.transformations)
        transformed_complexity = len(transformed_flow.transformations)
        
        if transformed_complexity > original_complexity * 1.5:
            impact_analysis["performance_impact_estimate"] = "potential_degradation"
            impact_analysis["mitigation_strategies"].append("Performance testing recommended")
        elif transformed_complexity < original_complexity * 0.7:
            impact_analysis["performance_impact_estimate"] = "potential_improvement"
        else:
            impact_analysis["performance_impact_estimate"] = "minimal_change"
        
        # Analyze schema changes
        impact_analysis["schema_changes"] = await self._analyze_schema_changes(
            original_flow, transformed_flow
        )
        
        return impact_analysis
    
    async def _generate_data_quality_checks(self, flow: DataFlow) -> List[Dict[str, Any]]:
        """Generate comprehensive data quality validation checks"""
        
        quality_checks = []
        
        # Generate checks for each data sink
        for sink in flow.sinks:
            sink_checks = [
                {
                    "check_id": f"row_count_{sink.source_id}",
                    "check_type": "row_count_validation",
                    "target": sink.location,
                    "description": f"Validate row count consistency for {sink.location}",
                    "validation_sql": f"SELECT COUNT(*) as row_count FROM {sink.location}",
                    "threshold_type": "baseline_comparison",
                    "expected_variance": 0.05,  # 5% variance allowed
                    "criticality": "HIGH"
                },
                {
                    "check_id": f"null_check_{sink.source_id}",
                    "check_type": "null_validation",
                    "target": sink.location,
                    "description": f"Check for unexpected null values in {sink.location}",
                    "validation_sql": f"SELECT column_name, COUNT(*) as null_count FROM {sink.location} WHERE column_name IS NULL GROUP BY column_name",
                    "threshold_type": "absolute",
                    "threshold_value": 0,
                    "criticality": "MEDIUM"
                },
                {
                    "check_id": f"schema_validation_{sink.source_id}",
                    "check_type": "schema_consistency",
                    "target": sink.location,
                    "description": f"Validate schema structure for {sink.location}",
                    "validation_type": "column_count_and_types",
                    "criticality": "HIGH"
                }
            ]
            quality_checks.extend(sink_checks)
        
        # Add transformation-specific quality checks
        for transformation in flow.transformations:
            if transformation.transformation_type == "join":
                quality_checks.append({
                    "check_id": f"join_integrity_{transformation.transformation_id}",
                    "check_type": "join_validation",
                    "target": transformation.transformation_id,
                    "description": "Validate join operation does not create unexpected duplicates",
                    "validation_type": "duplicate_detection",
                    "threshold_type": "percentage",
                    "threshold_value": 0.01,  # 1% duplicate threshold
                    "criticality": "HIGH"
                })
            
            elif transformation.transformation_type == "aggregate":
                quality_checks.append({
                    "check_id": f"aggregation_validity_{transformation.transformation_id}",
                    "check_type": "aggregation_validation",
                    "target": transformation.transformation_id,
                    "description": "Validate aggregation results are mathematically correct",
                    "validation_type": "statistical_comparison",
                    "threshold_type": "statistical",
                    "criticality": "HIGH"
                })
            
            elif transformation.transformation_type == "filter":
                quality_checks.append({
                    "check_id": f"filter_effectiveness_{transformation.transformation_id}",
                    "check_type": "filter_validation",
                    "target": transformation.transformation_id,
                    "description": "Validate filter operation effectiveness",
                    "validation_type": "row_reduction_analysis",
                    "threshold_type": "logical",
                    "criticality": "MEDIUM"
                })
        
        return quality_checks
    
    async def _assess_lineage_risks(
        self,
        original_flow: DataFlow,
        transformed_flow: DataFlow,
        validation_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Assess risks associated with data lineage changes"""
        
        risk_assessment = {
            "overall_risk_level": "LOW",
            "risk_factors": [],
            "risk_score": 0.0,
            "critical_risks": [],
            "medium_risks": [],
            "low_risks": [],
            "risk_mitigation_plan": []
        }
        
        risk_score = 0.0
        
        # Assess consistency issues
        if not validation_results.get("consistency_check", True):
            risk_score += 30
            risk_assessment["critical_risks"].append({
                "risk_type": "data_consistency",
                "description": "Data flow consistency issues detected",
                "impact": "Data integrity may be compromised",
                "mitigation": "Review and fix consistency issues before deployment"
            })
        
        # Assess missing outputs
        missing_sinks = validation_results.get("sink_comparison", {}).get("missing_sinks", [])
        if missing_sinks:
            risk_score += 25
            risk_assessment["critical_risks"].append({
                "risk_type": "missing_outputs",
                "description": f"Missing output destinations: {missing_sinks}",
                "impact": "Downstream consumers may fail",
                "mitigation": "Ensure all required outputs are generated"
            })
        
        # Assess transformation complexity changes
        complexity_change = abs(validation_results.get("transformation_comparison", {}).get("complexity_change", 0))
        if complexity_change > 10:
            risk_score += 15
            risk_assessment["medium_risks"].append({
                "risk_type": "complexity_change",
                "description": f"Significant transformation complexity change: {complexity_change}",
                "impact": "Performance and maintenance implications",
                "mitigation": "Conduct thorough performance testing"
            })
        
        # Assess new data sources
        new_sources = validation_results.get("source_comparison", {}).get("new_sources", [])
        if new_sources:
            risk_score += 10
            risk_assessment["medium_risks"].append({
                "risk_type": "new_dependencies",
                "description": f"New data sources introduced: {new_sources}",
                "impact": "Additional dependencies and potential failure points",
                "mitigation": "Validate new data source reliability and accessibility"
            })
        
        # Assess schema changes
        if len(transformed_flow.sinks) != len(original_flow.sinks):
            risk_score += 20
            risk_assessment["medium_risks"].append({
                "risk_type": "output_schema_change",
                "description": "Number of output destinations changed",
                "impact": "Downstream systems may need updates",
                "mitigation": "Coordinate with downstream teams for schema updates"
            })
        
        # Determine overall risk level
        if risk_score >= 50:
            risk_assessment["overall_risk_level"] = "HIGH"
        elif risk_score >= 25:
            risk_assessment["overall_risk_level"] = "MEDIUM"
        else:
            risk_assessment["overall_risk_level"] = "LOW"
        
        risk_assessment["risk_score"] = min(100.0, risk_score)
        
        # Generate risk mitigation plan
        risk_assessment["risk_mitigation_plan"] = self._generate_risk_mitigation_plan(
            risk_assessment["critical_risks"] + risk_assessment["medium_risks"]
        )
        
        return risk_assessment
    
    def _calculate_lineage_score(
        self,
        validation_results: Dict[str, Any],
        risk_assessment: Dict[str, Any]
    ) -> float:
        """Calculate overall lineage validation score (0-1)"""
        
        score = 1.0
        
        # Deduct for consistency issues
        if not validation_results.get("consistency_check", True):
            score -= 0.4
        
        # Deduct for issues count
        issue_count = len(validation_results.get("issues", []))
        score -= min(0.3, issue_count * 0.1)
        
        # Deduct for risk level
        risk_level = risk_assessment.get("overall_risk_level", "LOW")
        if risk_level == "HIGH":
            score -= 0.2
        elif risk_level == "MEDIUM":
            score -= 0.1
        
        # Deduct for warnings
        warning_count = len(validation_results.get("warnings", []))
        score -= min(0.1, warning_count * 0.02)
        
        return max(0.0, score)
    
    def _initialize_flow_patterns(self) -> Dict[str, Any]:
        """Initialize data flow pattern recognition"""
        return {
            "source_patterns": [
                r'spark\.read\.',
                r'spark\.table\(',
                r'spark\.sql\(',
                r'\.load\(',
                r'readStream\.'
            ],
            "transformation_patterns": [
                r'\.filter\(',
                r'\.select\(',
                r'\.join\(',
                r'\.groupBy\(',
                r'\.agg\(',
                r'\.withColumn\('
            ],
            "sink_patterns": [
                r'\.write\.',
                r'\.save\(',
                r'\.saveAsTable\(',
                r'writeStream\.'
            ]
        }
    
    def _infer_schema(self, location: str, source_type: str) -> Dict[str, Any]:
        """Infer schema information from location and type"""
        # Simplified schema inference
        return {
            "inferred": True,
            "source_type": source_type,
            "location": location,
            "columns": [],  # Would be populated with actual schema discovery
            "estimated_size": "unknown"
        }
    
    def _build_flow_graph(
        self,
        sources: List[DataSource],
        transformations: List[DataTransformation],
        sinks: List[DataSource]
    ) -> Dict[str, Any]:
        """Build data flow graph representation"""
        
        graph = {
            "nodes": [],
            "edges": [],
            "metadata": {
                "source_count": len(sources),
                "transformation_count": len(transformations),
                "sink_count": len(sinks)
            }
        }
        
        # Add source nodes
        for source in sources:
            graph["nodes"].append({
                "id": source.source_id,
                "type": "source",
                "label": source.location,
                "source_type": source.source_type
            })
        
        # Add transformation nodes
        for trans in transformations:
            graph["nodes"].append({
                "id": trans.transformation_id,
                "type": "transformation",
                "label": trans.transformation_type,
                "logic": trans.logic
            })
        
        # Add sink nodes
        for sink in sinks:
            graph["nodes"].append({
                "id": sink.source_id,
                "type": "sink",
                "label": sink.location,
                "source_type": sink.source_type
            })
        
        return graph
    
    def _serialize_flow(self, flow: DataFlow) -> Dict[str, Any]:
        """Serialize data flow for storage and analysis"""
        return {
            "flow_id": flow.flow_id,
            "sources": [
                {
                    "source_id": src.source_id,
                    "source_type": src.source_type,
                    "location": src.location,
                    "access_pattern": src.access_pattern,
                    "schema": src.schema
                } for src in flow.sources
            ],
            "transformations": [
                {
                    "transformation_id": trans.transformation_id,
                    "transformation_type": trans.transformation_type,
                    "logic": trans.logic,
                    "input_sources": trans.input_sources,
                    "output_target": trans.output_target
                } for trans in flow.transformations
            ],
            "sinks": [
                {
                    "source_id": sink.source_id,
                    "source_type": sink.source_type,
                    "location": sink.location,
                    "access_pattern": sink.access_pattern,
                    "schema": sink.schema
                } for sink in flow.sinks
            ],
            "flow_graph": flow.flow_graph
        }
    
    # ...additional helper methods...
    
    async def _store_lineage_results(self, job_id: str, lineage_validation: Dict[str, Any]):
        """Store lineage validation results"""
        self.lineage_cache[job_id] = lineage_validation
        logger.info(f"📊 Stored lineage validation results for job {job_id}")

# Global service instance
data_lineage_service = DataLineageService()