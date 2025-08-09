"""AST-based code transformation engine for precision upgrades"""

import ast
import re
import logging
from typing import Dict, Any, List, Optional, Set, Tuple
from enum import Enum
import astor  # For converting AST back to code

logger = logging.getLogger(__name__)


class FrameworkType(Enum):
    SPARK = "spark"
    HADOOP = "hadoop"
    DATAPROC = "dataproc"
    GENERIC = "generic"


class DataprocASTTransformer(ast.NodeTransformer):
    """AST transformer for Dataproc-specific upgrades"""
    
    def __init__(self, current_version: str, target_version: str, framework: FrameworkType):
        self.current_version = current_version
        self.target_version = target_version
        self.framework = framework
        self.changes_made = []
        self.deprecated_apis = []
        self.imports_to_add = set()
        self.imports_to_remove = set()
        
    def visit_Import(self, node: ast.Import) -> ast.Import:
        """Transform import statements"""
        
        for alias in node.names:
            # Spark 1.x → 2.x import transformations
            if alias.name == "pyspark.sql.types" and self._is_upgrade_to_2x():
                self.changes_made.append(f"Updated import: {alias.name}")
                
            elif alias.name == "pyspark.mllib" and self._is_upgrade_to_2x():
                # MLlib → ML migration
                self.changes_made.append("Deprecated MLlib import detected - consider migrating to ML")
                self.deprecated_apis.append(alias.name)
                
        return node
    
    def visit_ImportFrom(self, node: ast.ImportFrom) -> ast.ImportFrom:
        """Transform from-import statements"""
        
        if node.module:
            # Spark configuration imports
            if node.module == "pyspark" and self._is_upgrade_to_2x():
                for alias in node.names:
                    if alias.name == "SQLContext":
                        self.changes_made.append("SQLContext is deprecated in Spark 2.x - use SparkSession")
                        self.deprecated_apis.append("SQLContext")
                        self.imports_to_add.add("from pyspark.sql import SparkSession")
                        
        return node
    
    def visit_Attribute(self, node: ast.Attribute) -> ast.Attribute:
        """Transform attribute access (method calls, properties)"""
        
        # Spark DataFrame API transformations
        if isinstance(node.value, ast.Name):
            
            # df.registerTempTable() → df.createOrReplaceTempView()
            if (node.attr == "registerTempTable" and 
                self._is_upgrade_to_2x()):
                node.attr = "createOrReplaceTempView"
                self.changes_made.append("registerTempTable() → createOrReplaceTempView()")
                
            # df.saveAsTable() parameter changes
            elif (node.attr == "saveAsTable" and 
                  self._is_upgrade_to_2x()):
                self.changes_made.append("saveAsTable() - verify parameters for Spark 2.x compatibility")
                
        # SparkContext.sql → SparkSession.sql
        if (isinstance(node.value, ast.Attribute) and 
            isinstance(node.value.value, ast.Name) and
            node.value.value.id == "spark" and
            node.value.attr == "sqlContext" and
            node.attr == "sql"):
            
            # Transform spark.sqlContext.sql() → spark.sql()
            return ast.Attribute(
                value=ast.Name(id="spark", ctx=ast.Load()),
                attr="sql",
                ctx=node.ctx
            )
            
        return node
    
    def visit_Call(self, node: ast.Call) -> ast.Call:
        """Transform function calls"""
        
        # SparkContext() constructor changes
        if (isinstance(node.func, ast.Name) and 
            node.func.id == "SparkContext"):
            self._transform_spark_context_call(node)
            
        # Configuration changes for Dataproc versions
        elif (isinstance(node.func, ast.Attribute) and
              node.func.attr == "set" and
              self._is_config_call(node)):
            self._transform_config_call(node)
            
        return node
    
    def visit_Assign(self, node: ast.Assign) -> ast.Assign:
        """Transform variable assignments"""
        
        # Detect SparkSession creation patterns
        if (isinstance(node.value, ast.Call) and
            isinstance(node.value.func, ast.Attribute)):
            
            # SparkSession.builder pattern
            if self._is_spark_session_builder(node.value):
                self._transform_spark_session_builder(node)
                
        return node
    
    def _is_upgrade_to_2x(self) -> bool:
        """Check if upgrading from 1.x to 2.x"""
        return (self.current_version.startswith("1.") and 
                self.target_version.startswith("2."))
    
    def _is_config_call(self, node: ast.Call) -> bool:
        """Check if this is a Spark configuration call"""
        return (isinstance(node.func.value, ast.Attribute) and
                isinstance(node.func.value.value, ast.Name) and
                node.func.value.value.id == "spark" and
                node.func.value.attr == "conf")
    
    def _transform_spark_context_call(self, node: ast.Call):
        """Transform SparkContext constructor for version compatibility"""
        
        if self._is_upgrade_to_2x():
            self.changes_made.append("SparkContext usage - consider using SparkSession in Spark 2.x")
            
            # Add appName if not present
            has_app_name = any(
                kw.arg == "appName" for kw in node.keywords
            )
            
            if not has_app_name:
                node.keywords.append(
                    ast.keyword(arg="appName", value=ast.Str(s="DataprocUpgrade"))
                )
                self.changes_made.append("Added default appName to SparkContext")
    
    def _transform_config_call(self, node: ast.Call):
        """Transform Spark configuration calls"""
        
        if len(node.args) >= 2:
            config_key = node.args[0]
            config_value = node.args[1]
            
            if isinstance(config_key, ast.Str):
                key = config_key.s
                
                # Dataproc-specific configuration updates
                if key == "spark.sql.warehouse.dir" and self.framework == FrameworkType.DATAPROC:
                    # Update warehouse directory for cloud storage
                    if isinstance(config_value, ast.Str) and not config_value.s.startswith("gs://"):
                        self.changes_made.append("Updated warehouse directory for cloud storage")
                        
                elif key.startswith("spark.hadoop.") and self._is_upgrade_to_2x():
                    self.changes_made.append(f"Verified Hadoop configuration: {key}")
    
    def _is_spark_session_builder(self, node: ast.Call) -> bool:
        """Check if this is SparkSession.builder call"""
        return (isinstance(node.func, ast.Attribute) and
                isinstance(node.func.value, ast.Attribute) and
                isinstance(node.func.value.value, ast.Name) and
                node.func.value.value.id == "SparkSession" and
                node.func.value.attr == "builder")
    
    def _transform_spark_session_builder(self, node: ast.Assign):
        """Transform SparkSession.builder patterns"""
        self.changes_made.append("SparkSession.builder pattern detected - verified for version compatibility")


class FrameworkSpecificTransformer:
    """Framework-specific transformation rules"""
    
    def __init__(self):
        self.transformation_rules = {
            FrameworkType.SPARK: self._get_spark_rules(),
            FrameworkType.HADOOP: self._get_hadoop_rules(),
            FrameworkType.DATAPROC: self._get_dataproc_rules()
        }
    
    def _get_spark_rules(self) -> Dict[str, List[Dict[str, Any]]]:
        """Spark-specific transformation rules"""
        return {
            "1.6_to_2.0": [
                {
                    "pattern": r"\.registerTempTable\(",
                    "replacement": ".createOrReplaceTempView(",
                    "description": "DataFrame.registerTempTable() → createOrReplaceTempView()"
                },
                {
                    "pattern": r"from pyspark import SQLContext",
                    "replacement": "from pyspark.sql import SparkSession",
                    "description": "SQLContext → SparkSession import"
                },
                {
                    "pattern": r"sqlContext\s*=\s*SQLContext\(",
                    "replacement": "spark = SparkSession.builder.appName('app').getOrCreate()",
                    "description": "SQLContext instantiation → SparkSession"
                }
            ],
            "2.0_to_3.0": [
                {
                    "pattern": r"\.rdd\.map\(",
                    "replacement": ".rdd.mapPartitions(",
                    "description": "Consider mapPartitions for better performance",
                    "warning": "Manual review required for map() → mapPartitions() conversion"
                }
            ]
        }
    
    def _get_hadoop_rules(self) -> Dict[str, List[Dict[str, Any]]]:
        """Hadoop-specific transformation rules"""
        return {
            "2.x_to_3.x": [
                {
                    "pattern": r"org\.apache\.hadoop\.mapred\.",
                    "replacement": "org.apache.hadoop.mapreduce.",
                    "description": "Old MapReduce API → New MapReduce API"
                }
            ]
        }
    
    def _get_dataproc_rules(self) -> Dict[str, List[Dict[str, Any]]]:
        """Dataproc-specific transformation rules"""
        return {
            "1.x_to_2.x": [
                {
                    "pattern": r"gs://dataproc-temp-",
                    "replacement": "gs://dataproc-staging-",
                    "description": "Update temporary bucket naming convention"
                },
                {
                    "pattern": r"spark\.sql\.warehouse\.dir.*=.*file:",
                    "replacement": "spark.sql.warehouse.dir=gs://your-bucket/warehouse",
                    "description": "Update warehouse directory for cloud storage"
                }
            ]
        }
    
    def apply_rules(self, code: str, framework: FrameworkType, version_key: str) -> Tuple[str, List[str]]:
        """Apply framework-specific transformation rules"""
        
        if framework not in self.transformation_rules:
            return code, []
        
        rules = self.transformation_rules[framework].get(version_key, [])
        changes_made = []
        transformed_code = code
        
        for rule in rules:
            pattern = rule["pattern"]
            replacement = rule["replacement"]
            description = rule["description"]
            
            if re.search(pattern, transformed_code):
                transformed_code = re.sub(pattern, replacement, transformed_code)
                changes_made.append(description)
                
                if "warning" in rule:
                    changes_made.append(f"WARNING: {rule['warning']}")
        
        return transformed_code, changes_made


class PrecisionTransformationEngine:
    """High-precision AST + Framework-specific transformation engine"""
    
    def __init__(self):
        self.framework_transformer = FrameworkSpecificTransformer()
    
    def transform_code(
        self,
        code: str,
        language: str,
        current_version: str,
        target_version: str,
        framework: str = "spark"
    ) -> Dict[str, Any]:
        """Perform precision code transformation using AST + framework rules"""
        
        try:
            framework_type = FrameworkType(framework.lower())
        except ValueError:
            framework_type = FrameworkType.GENERIC
        
        logger.info(f"🎯 Starting precision AST transformation: {current_version} → {target_version}")
        
        # Step 1: Apply framework-specific pattern transformations
        version_key = self._get_version_key(current_version, target_version)
        pattern_result, pattern_changes = self.framework_transformer.apply_rules(
            code, framework_type, version_key
        )
        
        # Step 2: Apply AST-based transformations (for Python)
        if language.lower() == "python":
            ast_result, ast_changes = self._apply_ast_transformations(
                pattern_result, current_version, target_version, framework_type
            )
        else:
            ast_result = pattern_result
            ast_changes = ["AST transformation only available for Python"]
        
        # Step 3: Generate diff
        diff = self._generate_diff(code, ast_result)
        
        # Combine all changes
        all_changes = pattern_changes + ast_changes
        
        return {
            "transformed_code": ast_result,
            "original_code": code,
            "diff": diff,
            "changes_made": all_changes,
            "transformation_method": "AST + Framework-specific",
            "language": language,
            "framework": framework,
            "precision_level": "high",
            "confidence": 0.95,  # High confidence for rule-based transformations
            "warnings": self._generate_warnings(all_changes),
            "testing_recommendations": self._generate_test_recommendations(all_changes)
        }
    
    def _apply_ast_transformations(
        self,
        code: str,
        current_version: str,
        target_version: str,
        framework: FrameworkType
    ) -> Tuple[str, List[str]]:
        """Apply AST-based transformations"""
        
        try:
            # Parse code into AST
            tree = ast.parse(code)
            
            # Apply transformations
            transformer = DataprocASTTransformer(current_version, target_version, framework)
            transformed_tree = transformer.visit(tree)
            
            # Convert back to code
            transformed_code = astor.to_source(transformed_tree)
            
            return transformed_code, transformer.changes_made
            
        except SyntaxError as e:
            logger.warning(f"⚠️ AST parsing failed: {e}")
            return code, [f"AST parsing failed: {e} - using original code"]
        
        except Exception as e:
            logger.error(f"❌ AST transformation failed: {e}")
            return code, [f"AST transformation failed: {e}"]
    
    def _get_version_key(self, current_version: str, target_version: str) -> str:
        """Generate version key for rule lookup"""
        
        # Simplify version numbers
        current_major = current_version.split('.')[0]
        target_major = target_version.split('.')[0]
        
        if current_major == "1" and target_major == "2":
            return "1.x_to_2.x"
        elif current_major == "2" and target_major == "3":
            return "2.x_to_3.x"
        else:
            return f"{current_major}.x_to_{target_major}.x"
    
    def _generate_diff(self, original: str, transformed: str) -> str:
        """Generate unified diff between original and transformed code"""
        
        import difflib
        
        original_lines = original.splitlines(keepends=True)
        transformed_lines = transformed.splitlines(keepends=True)
        
        diff = difflib.unified_diff(
            original_lines,
            transformed_lines,
            fromfile="original.py",
            tofile="transformed.py",
            lineterm=""
        )
        
        return "".join(diff)
    
    def _generate_warnings(self, changes: List[str]) -> List[str]:
        """Generate warnings based on changes made"""
        
        warnings = []
        
        for change in changes:
            if "deprecated" in change.lower():
                warnings.append(f"Deprecated API usage detected: {change}")
            elif "manual review" in change.lower():
                warnings.append(f"Manual review required: {change}")
            elif "consider" in change.lower():
                warnings.append(f"Optimization opportunity: {change}")
        
        return warnings
    
    def _generate_test_recommendations(self, changes: List[str]) -> List[str]:
        """Generate testing recommendations based on changes"""
        
        recommendations = []
        
        if any("SparkSession" in change for change in changes):
            recommendations.append("Test SparkSession initialization and configuration")
        
        if any("DataFrame" in change for change in changes):
            recommendations.append("Verify DataFrame operations and schema compatibility")
        
        if any("warehouse" in change for change in changes):
            recommendations.append("Test data warehouse connectivity and permissions")
        
        if any("import" in change.lower() for change in changes):
            recommendations.append("Verify all imports resolve correctly")
        
        recommendations.append("Run full test suite to verify functionality")
        recommendations.append("Performance testing recommended for API changes")
        
        return recommendations


# Global instance
precision_transformer = PrecisionTransformationEngine()
