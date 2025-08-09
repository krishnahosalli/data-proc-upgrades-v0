"""Test data management service for data validation"""

from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, insert
from sqlalchemy.orm import selectinload
import asyncio
import json
import uuid
from datetime import datetime, timedelta
import logging
import pandas as pd
import numpy as np
from pathlib import Path

from app.models.job import Job
from app.core.redis import redis_service

logger = logging.getLogger(__name__)

class TestDataService:
    """Service for managing test data for validation"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_test_dataset(
        self, 
        job_id: str, 
        dataset_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create a new test dataset for a job"""
        
        job = await self._get_job(job_id)
        if not job:
            raise ValueError("Job not found")
        
        dataset_id = str(uuid.uuid4())
        dataset_name = dataset_config.get("name", f"test_dataset_{dataset_id[:8]}")
        
        # Generate test data based on configuration
        test_data = await self._generate_test_data(job, dataset_config)
        
        # Store test data metadata
        dataset_metadata = {
            "id": dataset_id,
            "job_id": job_id,
            "name": dataset_name,
            "description": dataset_config.get("description", ""),
            "type": dataset_config.get("type", "synthetic"),
            "size": test_data["row_count"],
            "columns": test_data["columns"],
            "input_path": test_data["input_path"],
            "expected_output_path": test_data.get("expected_output_path"),
            "created_at": datetime.now().isoformat(),
            "config": dataset_config
        }
        
        # Cache dataset metadata
        await redis_service.set(
            f"test_dataset:{dataset_id}",
            json.dumps(dataset_metadata),
            expire=86400 * 7  # 7 days
        )
        
        # Add to job's test datasets list
        job_datasets = await self.get_job_test_datasets(job_id)
        job_datasets.append(dataset_metadata)
        
        await redis_service.set(
            f"job_test_datasets:{job_id}",
            json.dumps(job_datasets),
            expire=86400 * 7
        )
        
        logger.info(f"Created test dataset {dataset_name} for job {job.name}")
        
        return dataset_metadata
    
    async def get_job_test_datasets(self, job_id: str) -> List[Dict[str, Any]]:
        """Get all test datasets for a job"""
        
        # Try to get from cache first
        cached_datasets = await redis_service.get(f"job_test_datasets:{job_id}")
        if cached_datasets:
            return json.loads(cached_datasets)
        
        # If not in cache, return default datasets
        job = await self._get_job(job_id)
        if not job:
            return []
        
        default_datasets = await self._get_default_test_datasets(job)
        
        # Cache the default datasets
        await redis_service.set(
            f"job_test_datasets:{job_id}",
            json.dumps(default_datasets),
            expire=86400 * 7
        )
        
        return default_datasets
    
    async def get_test_dataset(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific test dataset"""
        
        cached_dataset = await redis_service.get(f"test_dataset:{dataset_id}")
        if cached_dataset:
            return json.loads(cached_dataset)
        
        return None
    
    async def delete_test_dataset(self, dataset_id: str, job_id: str) -> bool:
        """Delete a test dataset"""
        
        # Remove from cache
        await redis_service.delete(f"test_dataset:{dataset_id}")
        
        # Remove from job's datasets list
        job_datasets = await self.get_job_test_datasets(job_id)
        job_datasets = [ds for ds in job_datasets if ds["id"] != dataset_id]
        
        await redis_service.set(
            f"job_test_datasets:{job_id}",
            json.dumps(job_datasets),
            expire=86400 * 7
        )
        
        logger.info(f"Deleted test dataset {dataset_id}")
        return True
    
    async def generate_synthetic_data(
        self, 
        job: Job, 
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate synthetic test data for a job"""
        
        row_count = config.get("row_count", 1000)
        columns = config.get("columns", self._get_default_columns(job))
        
        # Generate synthetic data
        synthetic_data = {}
        
        for column in columns:
            col_name = column["name"]
            col_type = column["type"]
            
            if col_type == "string":
                if col_name == "id":
                    synthetic_data[col_name] = [f"id_{i:06d}" for i in range(row_count)]
                elif col_name == "category":
                    categories = ["A", "B", "C", "D", "E"]
                    synthetic_data[col_name] = np.random.choice(categories, row_count).tolist()
                else:
                    synthetic_data[col_name] = [f"{col_name}_{i}" for i in range(row_count)]
            
            elif col_type == "int":
                synthetic_data[col_name] = np.random.randint(1, 1000, row_count).tolist()
            
            elif col_type == "double":
                synthetic_data[col_name] = np.random.uniform(0, 100, row_count).tolist()
            
            elif col_type == "boolean":
                synthetic_data[col_name] = np.random.choice([True, False], row_count).tolist()
            
            elif col_type == "timestamp":
                base_time = datetime.now()
                synthetic_data[col_name] = [
                    (base_time - timedelta(days=np.random.randint(0, 365))).isoformat()
                    for _ in range(row_count)
                ]
            
            # Add nulls if column is nullable
            if column.get("nullable", True):
                null_percentage = config.get("null_percentage", 0.05)
                null_indices = np.random.choice(
                    row_count, 
                    int(row_count * null_percentage), 
                    replace=False
                )
                for idx in null_indices:
                    synthetic_data[col_name][idx] = None
        
        # Save synthetic data to storage
        dataset_id = str(uuid.uuid4())
        input_path = f"gs://test-data/{job.name}/synthetic_{dataset_id}.parquet"
        
        # In real implementation, would save to actual storage
        logger.info(f"Generated synthetic data with {row_count} rows for job {job.name}")
        
        return {
            "row_count": row_count,
            "columns": [col["name"] for col in columns],
            "input_path": input_path,
            "data": synthetic_data,
            "generation_method": "synthetic"
        }
    
    async def create_edge_case_dataset(
        self, 
        job: Job, 
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create dataset with edge cases for testing"""
        
        row_count = config.get("row_count", 500)
        columns = config.get("columns", self._get_default_columns(job))
        
        edge_case_data = {}
        
        for column in columns:
            col_name = column["name"]
            col_type = column["type"]
            
            # Create edge case values
            if col_type == "string":
                edge_values = [
                    "",  # Empty string
                    " ",  # Whitespace
                    "very_long_string_" + "x" * 1000,  # Very long string
                    "special_chars_!@#$%^&*()",  # Special characters
                    "unicode_测试_🚀",  # Unicode characters
                ]
                
                # Fill with edge cases and normal values
                values = []
                for i in range(row_count):
                    if i < len(edge_values):
                        values.append(edge_values[i])
                    else:
                        values.append(f"{col_name}_{i}")
                
                edge_case_data[col_name] = values
            
            elif col_type == "int":
                edge_values = [0, -1, 2147483647, -2147483648]  # Min/max int values
                values = edge_values + np.random.randint(1, 1000, row_count - len(edge_values)).tolist()
                edge_case_data[col_name] = values[:row_count]
            
            elif col_type == "double":
                edge_values = [0.0, -0.0, float('inf'), -float('inf'), float('nan')]
                values = edge_values + np.random.uniform(0, 100, row_count - len(edge_values)).tolist()
                edge_case_data[col_name] = values[:row_count]
            
            elif col_type == "boolean":
                edge_case_data[col_name] = [True, False] * (row_count // 2) + [True] * (row_count % 2)
            
            elif col_type == "timestamp":
                edge_values = [
                    "1970-01-01T00:00:00Z",  # Unix epoch
                    "2038-01-19T03:14:07Z",  # Year 2038 problem
                    "9999-12-31T23:59:59Z",  # Far future
                ]
                
                base_time = datetime.now()
                normal_values = [
                    (base_time - timedelta(days=np.random.randint(0, 365))).isoformat()
                    for _ in range(row_count - len(edge_values))
                ]
                
                edge_case_data[col_name] = edge_values + normal_values
            
            # Add high percentage of nulls for edge case testing
            if column.get("nullable", True):
                null_percentage = config.get("null_percentage", 0.2)  # Higher null rate
                null_indices = np.random.choice(
                    row_count, 
                    int(row_count * null_percentage), 
                    replace=False
                )
                for idx in null_indices:
                    edge_case_data[col_name][idx] = None
        
        # Save edge case data
        dataset_id = str(uuid.uuid4())
        input_path = f"gs://test-data/{job.name}/edge_cases_{dataset_id}.parquet"
        
        logger.info(f"Generated edge case dataset with {row_count} rows for job {job.name}")
        
        return {
            "row_count": row_count,
            "columns": [col["name"] for col in columns],
            "input_path": input_path,
            "data": edge_case_data,
            "generation_method": "edge_cases"
        }
    
    async def _generate_test_data(
        self, 
        job: Job, 
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate test data based on configuration"""
        
        data_type = config.get("type", "synthetic")
        
        if data_type == "synthetic":
            return await self.generate_synthetic_data(job, config)
        elif data_type == "edge_cases":
            return await self.create_edge_case_dataset(job, config)
        else:
            raise ValueError(f"Unknown test data type: {data_type}")
    
    async def _get_default_test_datasets(self, job: Job) -> List[Dict[str, Any]]:
        """Get default test datasets for a job"""
        
        default_datasets = [
            {
                "id": f"default_small_{job.id}",
                "job_id": str(job.id),
                "name": "small_dataset",
                "description": "Small test dataset with 1000 rows",
                "type": "synthetic",
                "size": 1000,
                "columns": [col["name"] for col in self._get_default_columns(job)],
                "input_path": f"gs://test-data/{job.name}/small_dataset.parquet",
                "created_at": datetime.now().isoformat(),
                "config": {"row_count": 1000, "type": "synthetic"}
            },
            {
                "id": f"default_medium_{job.id}",
                "job_id": str(job.id),
                "name": "medium_dataset",
                "description": "Medium test dataset with 10000 rows",
                "type": "synthetic",
                "size": 10000,
                "columns": [col["name"] for col in self._get_default_columns(job)],
                "input_path": f"gs://test-data/{job.name}/medium_dataset.parquet",
                "created_at": datetime.now().isoformat(),
                "config": {"row_count": 10000, "type": "synthetic"}
            },
            {
                "id": f"default_edge_{job.id}",
                "job_id": str(job.id),
                "name": "edge_cases",
                "description": "Dataset with edge cases and null values",
                "type": "edge_cases",
                "size": 500,
                "columns": [col["name"] for col in self._get_default_columns(job)],
                "input_path": f"gs://test-data/{job.name}/edge_cases.parquet",
                "created_at": datetime.now().isoformat(),
                "config": {"row_count": 500, "type": "edge_cases", "null_percentage": 0.2}
            }
        ]
        
        return default_datasets
    
    def _get_default_columns(self, job: Job) -> List[Dict[str, Any]]:
        """Get default column schema for a job"""
        
        # Default schema - would be inferred from job metadata or code analysis
        return [
            {"name": "id", "type": "string", "nullable": False},
            {"name": "category", "type": "string", "nullable": True},
            {"name": "value", "type": "double", "nullable": True},
            {"name": "count", "type": "int", "nullable": True},
            {"name": "active", "type": "boolean", "nullable": True},
            {"name": "processed_at", "type": "timestamp", "nullable": False}
        ]
    
    async def _get_job(self, job_id: str) -> Optional[Job]:
        """Get job by ID"""
        result = await self.db.execute(
            select(Job).where(Job.id == job_id)
        )
        return result.scalar_one_or_none()
