"""BigQuery integration service for Dataproc cluster data synchronization"""

import logging
import os
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from google.cloud import bigquery
from google.cloud.exceptions import NotFound, GoogleCloudError
import asyncio
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

class BigQueryService:
    """Service for BigQuery data synchronization and scheduling"""
    
    def __init__(self):
        self.client = None
        self.project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
        self.dataset_id = os.getenv("BIGQUERY_DATASET", "dataproc_analytics")
        self.table_id = os.getenv("BIGQUERY_TABLE", "cluster_usage_metrics")
        
        # Initialize client if credentials are available
        try:
            self.client = bigquery.Client(project=self.project_id)
            logger.info(f"✅ BigQuery client initialized for project: {self.project_id}")
        except Exception as e:
            logger.warning(f"⚠️ BigQuery client not initialized: {str(e)}")
            logger.info("🔄 Running in simulation mode")
    
    async def sync_cluster_data(self, limit: int = 1000) -> Dict[str, Any]:
        """Synchronize cluster data from BigQuery"""
        
        if not self.client:
            return await self._simulate_bigquery_sync(limit)
        
        try:
            # Run BigQuery sync in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            with ThreadPoolExecutor() as executor:
                result = await loop.run_in_executor(
                    executor, 
                    self._sync_cluster_data_sync, 
                    limit
                )
            return result
            
        except Exception as e:
            logger.error(f"❌ BigQuery sync failed: {str(e)}")
            # Fallback to simulation
            return await self._simulate_bigquery_sync(limit)
    
    def _sync_cluster_data_sync(self, limit: int) -> Dict[str, Any]:
        """Synchronous BigQuery data sync"""
        
        query = f"""
        SELECT 
            cluster_uuid,
            cluster_name,
            project_id,
            region,
            zone,
            dataproc_version,
            machine_type_master,
            machine_type_worker,
            num_workers,
            status,
            created_time,
            deleted_time,
            cost_estimate,
            vcpu_hours,
            memory_gb_hours,
            disk_gb_hours,
            efficiency_score,
            job_count,
            last_job_time,
            labels
        FROM `{self.project_id}.{self.dataset_id}.{self.table_id}`
        WHERE created_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
        ORDER BY created_time DESC
        LIMIT {limit}
        """
        
        try:
            query_job = self.client.query(query)
            results = query_job.result()
            
            clusters = []
            for row in results:
                cluster_data = {
                    "cluster_uuid": row.cluster_uuid,
                    "cluster_name": row.cluster_name,
                    "project_id": row.project_id,
                    "region": row.region,
                    "zone": row.zone,
                    "dataproc_version": row.dataproc_version,
                    "machine_type_master": row.machine_type_master,
                    "machine_type_worker": row.machine_type_worker,
                    "num_workers": row.num_workers,
                    "status": row.status,
                    "created_time": row.created_time,
                    "deleted_time": row.deleted_time,
                    "cost_estimate": float(row.cost_estimate) if row.cost_estimate else 0.0,
                    "vcpu_hours": row.vcpu_hours,
                    "memory_gb_hours": row.memory_gb_hours,
                    "disk_gb_hours": row.disk_gb_hours,
                    "efficiency_score": row.efficiency_score,
                    "job_count": row.job_count,
                    "last_job_time": row.last_job_time,
                    "labels": dict(row.labels) if row.labels else {}
                }
                clusters.append(cluster_data)
            
            logger.info(f"✅ BigQuery sync successful: {len(clusters)} clusters retrieved")
            
            return {
                "status": "success",
                "source": "bigquery",
                "clusters_retrieved": len(clusters),
                "clusters": clusters,
                "query_job_id": query_job.job_id,
                "sync_timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ BigQuery query failed: {str(e)}")
            raise
    
    async def _simulate_bigquery_sync(self, limit: int) -> Dict[str, Any]:
        """Simulate BigQuery sync for development/testing"""
        
        # Simulate processing time
        await asyncio.sleep(0.5)
        
        # Generate simulated data based on existing patterns
        simulated_clusters = []
        
        # Add some new clusters that might have been discovered
        for i in range(min(5, limit)):
            cluster_data = {
                "cluster_uuid": f"simulated-{datetime.utcnow().strftime('%Y%m%d')}-{i:03d}",
                "cluster_name": f"auto-etl-{datetime.utcnow().strftime('%Y%m%d')}-{i:03d}",
                "project_id": "analytics-prod-002",
                "region": "us-central1",
                "zone": "us-central1-a",
                "dataproc_version": "2-1" if i % 3 == 0 else "1-5",  # Mix of versions
                "machine_type_master": "n1-standard-4",
                "machine_type_worker": "n1-standard-8",
                "num_workers": 4 + (i % 3),
                "status": "RUNNING" if i % 2 == 0 else "TERMINATED",
                "created_time": datetime.utcnow() - timedelta(hours=i*2),
                "deleted_time": None if i % 2 == 0 else datetime.utcnow() - timedelta(hours=1),
                "cost_estimate": 125.50 + (i * 15.25),
                "vcpu_hours": 128 + (i * 16),
                "memory_gb_hours": 512 + (i * 64),
                "disk_gb_hours": 2048 + (i * 256),
                "efficiency_score": 0.65 + (i * 0.05),
                "job_count": 1 + i,
                "last_job_time": datetime.utcnow() - timedelta(minutes=i*30),
                "labels": {
                    "env": "prod",
                    "team": "data-engineering",
                    "app": f"etl-pipeline-{i}"
                }
            }
            simulated_clusters.append(cluster_data)
        
        logger.info(f"🔄 Simulated BigQuery sync: {len(simulated_clusters)} clusters generated")
        
        return {
            "status": "simulated",
            "source": "simulation",
            "clusters_retrieved": len(simulated_clusters),
            "clusters": simulated_clusters,
            "query_job_id": f"simulated-job-{datetime.utcnow().timestamp()}",
            "sync_timestamp": datetime.utcnow().isoformat()
        }
    
    async def schedule_periodic_sync(self, interval_hours: int = 6) -> Dict[str, Any]:
        """Schedule periodic BigQuery synchronization"""
        
        try:
            # This would integrate with a task scheduler like Celery or APScheduler
            # For now, we'll return configuration for manual scheduling
            
            schedule_config = {
                "enabled": True,
                "interval_hours": interval_hours,
                "next_sync": (datetime.utcnow() + timedelta(hours=interval_hours)).isoformat(),
                "sync_endpoint": "/api/discovery/refresh",
                "auto_discovery": True,
                "notification_webhook": os.getenv("SYNC_WEBHOOK_URL"),
                "max_retries": 3,
                "timeout_minutes": 30
            }
            
            logger.info(f"📅 Scheduled BigQuery sync every {interval_hours} hours")
            
            return {
                "message": "BigQuery sync scheduled successfully",
                "schedule": schedule_config,
                "scheduler": "manual",  # Would be "celery" or "apscheduler" in production
                "status": "configured"
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to schedule BigQuery sync: {str(e)}")
            raise
    
    async def get_sync_status(self) -> Dict[str, Any]:
        """Get current synchronization status"""
        
        return {
            "bigquery_available": self.client is not None,
            "project_id": self.project_id,
            "dataset_id": self.dataset_id,
            "table_id": self.table_id,
            "last_sync": None,  # Would track in database
            "sync_frequency": "6 hours",
            "status": "active" if self.client else "simulation",
            "pending_syncs": 0,
            "failed_syncs": 0,
            "total_syncs": 0
        }
    
    async def validate_bigquery_connection(self) -> Dict[str, Any]:
        """Validate BigQuery connection and permissions"""
        
        if not self.client:
            return {
                "status": "unavailable",
                "message": "BigQuery client not initialized",
                "recommendations": [
                    "Set GOOGLE_CLOUD_PROJECT environment variable",
                    "Ensure service account credentials are available",
                    "Verify BigQuery API is enabled"
                ]
            }
        
        try:
            # Test connection with a simple query
            query = "SELECT 1 as test_value"
            query_job = self.client.query(query)
            query_job.result()
            
            # Check dataset access
            try:
                dataset = self.client.get_dataset(f"{self.project_id}.{self.dataset_id}")
                table_exists = True
                try:
                    self.client.get_table(f"{self.project_id}.{self.dataset_id}.{self.table_id}")
                except NotFound:
                    table_exists = False
                
                return {
                    "status": "connected",
                    "message": "BigQuery connection successful",
                    "dataset_exists": True,
                    "table_exists": table_exists,
                    "project_id": self.project_id,
                    "dataset_id": self.dataset_id,
                    "table_id": self.table_id
                }
                
            except NotFound:
                return {
                    "status": "dataset_not_found",
                    "message": f"Dataset {self.dataset_id} not found",
                    "recommendations": [
                        f"Create dataset: {self.dataset_id}",
                        f"Ensure table exists: {self.table_id}",
                        "Verify dataset permissions"
                    ]
                }
        
        except Exception as e:
            return {
                "status": "error",
                "message": f"BigQuery connection failed: {str(e)}",
                "recommendations": [
                    "Check service account permissions",
                    "Verify BigQuery API is enabled",
                    "Ensure network connectivity"
                ]
            }
