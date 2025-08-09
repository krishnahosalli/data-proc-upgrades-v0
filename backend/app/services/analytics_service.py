"""Analytics service for tracking usage and performance metrics"""

from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, text
from datetime import datetime, timedelta
import json
import logging

from app.models.job import Job, UpgradeRun, PullRequest
from app.models.user import User
from app.core.redis import redis_service

logger = logging.getLogger(__name__)

class AnalyticsService:
    """Service for analytics and reporting"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.redis = redis_service
    
    async def get_platform_overview(self) -> Dict[str, Any]:
        """Get high-level platform metrics"""
        
        cache_key = "analytics:platform_overview"
        cached = await self.redis.get(cache_key)
        if cached:
            return json.loads(cached)
        
        # Total jobs
        total_jobs_result = await self.db.execute(select(func.count(Job.id)))
        total_jobs = total_jobs_result.scalar()
        
        # Total upgrade runs
        total_runs_result = await self.db.execute(select(func.count(UpgradeRun.id)))
        total_runs = total_runs_result.scalar()
        
        # Success rate
        success_runs_result = await self.db.execute(
            select(func.count(UpgradeRun.id))
            .where(UpgradeRun.status == "SUCCESS")
        )
        success_runs = success_runs_result.scalar()
        success_rate = (success_runs / total_runs * 100) if total_runs > 0 else 0
        
        # Active users (last 30 days)
        thirty_days_ago = datetime.now() - timedelta(days=30)
        active_users_result = await self.db.execute(
            select(func.count(func.distinct(UpgradeRun.initiated_by)))
            .where(UpgradeRun.created_at >= thirty_days_ago)
        )
        active_users = active_users_result.scalar()
        
        # Total PRs created
        total_prs_result = await self.db.execute(select(func.count(PullRequest.id)))
        total_prs = total_prs_result.scalar()
        
        # Merged PRs
        merged_prs_result = await self.db.execute(
            select(func.count(PullRequest.id))
            .where(PullRequest.status == "MERGED")
        )
        merged_prs = merged_prs_result.scalar()
        
        overview = {
            "total_jobs": total_jobs,
            "total_upgrade_runs": total_runs,
            "success_rate": round(success_rate, 1),
            "active_users_30d": active_users,
            "total_pull_requests": total_prs,
            "merged_pull_requests": merged_prs,
            "pr_merge_rate": round((merged_prs / total_prs * 100) if total_prs > 0 else 0, 1)
        }
        
        # Cache for 5 minutes
        await self.redis.setex(cache_key, 300, json.dumps(overview))
        return overview
    
    async def get_usage_trends(self, days: int = 30) -> Dict[str, Any]:
        """Get usage trends over time"""
        
        cache_key = f"analytics:usage_trends:{days}"
        cached = await self.redis.get(cache_key)
        if cached:
            return json.loads(cached)
        
        start_date = datetime.now() - timedelta(days=days)
        
        # Daily upgrade runs
        daily_runs_query = text("""
            SELECT DATE(created_at) as date, COUNT(*) as count
            FROM upgrade_runs
            WHERE created_at >= :start_date
            GROUP BY DATE(created_at)
            ORDER BY date
        """)
        
        daily_runs_result = await self.db.execute(daily_runs_query, {"start_date": start_date})
        daily_runs = [{"date": str(row.date), "count": row.count} for row in daily_runs_result]
        
        # Daily success rate
        daily_success_query = text("""
            SELECT 
                DATE(created_at) as date,
                COUNT(*) as total,
                SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) as success
            FROM upgrade_runs
            WHERE created_at >= :start_date
            GROUP BY DATE(created_at)
            ORDER BY date
        """)
        
        daily_success_result = await self.db.execute(daily_success_query, {"start_date": start_date})
        daily_success = []
        for row in daily_success_result:
            success_rate = (row.success / row.total * 100) if row.total > 0 else 0
            daily_success.append({
                "date": str(row.date),
                "success_rate": round(success_rate, 1),
                "total": row.total,
                "success": row.success
            })
        
        trends = {
            "daily_runs": daily_runs,
            "daily_success_rates": daily_success,
            "period_days": days
        }
        
        # Cache for 1 hour
        await self.redis.setex(cache_key, 3600, json.dumps(trends))
        return trends
    
    async def get_job_statistics(self) -> Dict[str, Any]:
        """Get detailed job statistics"""
        
        cache_key = "analytics:job_statistics"
        cached = await self.redis.get(cache_key)
        if cached:
            return json.loads(cached)
        
        # Jobs by status
        status_query = text("""
            SELECT status, COUNT(*) as count
            FROM jobs
            GROUP BY status
            ORDER BY count DESC
        """)
        
        status_result = await self.db.execute(status_query)
        jobs_by_status = [{"status": row.status, "count": row.count} for row in status_result]
        
        # Jobs by team
        team_query = text("""
            SELECT team, COUNT(*) as count
            FROM jobs
            WHERE team IS NOT NULL
            GROUP BY team
            ORDER BY count DESC
            LIMIT 10
        """)
        
        team_result = await self.db.execute(team_query)
        jobs_by_team = [{"team": row.team, "count": row.count} for row in team_result]
        
        # Jobs by current version
        version_query = text("""
            SELECT current_version, COUNT(*) as count
            FROM jobs
            WHERE current_version IS NOT NULL
            GROUP BY current_version
            ORDER BY count DESC
            LIMIT 10
        """)
        
        version_result = await self.db.execute(version_query)
        jobs_by_version = [{"version": row.current_version, "count": row.count} for row in version_result]
        
        # Average upgrade time
        avg_time_query = text("""
            SELECT AVG(EXTRACT(EPOCH FROM (updated_at - created_at))/60) as avg_minutes
            FROM upgrade_runs
            WHERE status = 'SUCCESS'
        """)
        
        avg_time_result = await self.db.execute(avg_time_query)
        avg_upgrade_time = avg_time_result.scalar() or 0
        
        statistics = {
            "jobs_by_status": jobs_by_status,
            "jobs_by_team": jobs_by_team,
            "jobs_by_version": jobs_by_version,
            "average_upgrade_time_minutes": round(avg_upgrade_time, 1)
        }
        
        # Cache for 10 minutes
        await self.redis.setex(cache_key, 600, json.dumps(statistics))
        return statistics
    
    async def get_user_activity(self, user_id: str = None, days: int = 30) -> Dict[str, Any]:
        """Get user activity metrics"""
        
        cache_key = f"analytics:user_activity:{user_id or 'all'}:{days}"
        cached = await self.redis.get(cache_key)
        if cached:
            return json.loads(cached)
        
        start_date = datetime.now() - timedelta(days=days)
        
        # Base query conditions
        conditions = [UpgradeRun.created_at >= start_date]
        if user_id:
            conditions.append(UpgradeRun.initiated_by == user_id)
        
        # Total runs by user
        user_runs_query = select(
            UpgradeRun.initiated_by,
            func.count(UpgradeRun.id).label('total_runs'),
            func.sum(func.case((UpgradeRun.status == 'SUCCESS', 1), else_=0)).label('success_runs')
        ).where(and_(*conditions)).group_by(UpgradeRun.initiated_by)
        
        user_runs_result = await self.db.execute(user_runs_query)
        user_activity = []
        for row in user_runs_result:
            success_rate = (row.success_runs / row.total_runs * 100) if row.total_runs > 0 else 0
            user_activity.append({
                "user_id": row.initiated_by,
                "total_runs": row.total_runs,
                "success_runs": row.success_runs,
                "success_rate": round(success_rate, 1)
            })
        
        activity = {
            "user_activity": user_activity,
            "period_days": days
        }
        
        # Cache for 30 minutes
        await self.redis.setex(cache_key, 1800, json.dumps(activity))
        return activity
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get system performance metrics"""
        
        cache_key = "analytics:performance_metrics"
        cached = await self.redis.get(cache_key)
        if cached:
            return json.loads(cached)
        
        # Average execution times by stage
        stage_times_query = text("""
            SELECT 
                stage,
                AVG(EXTRACT(EPOCH FROM (updated_at - created_at))/60) as avg_minutes,
                COUNT(*) as count
            FROM upgrade_runs
            WHERE status IN ('SUCCESS', 'FAILED')
            GROUP BY stage
            ORDER BY avg_minutes DESC
        """)
        
        stage_times_result = await self.db.execute(stage_times_query)
        stage_performance = []
        for row in stage_times_result:
            stage_performance.append({
                "stage": row.stage,
                "average_minutes": round(row.avg_minutes, 2),
                "count": row.count
            })
        
        # Failure analysis
        failure_query = text("""
            SELECT 
                stage,
                COUNT(*) as failure_count
            FROM upgrade_runs
            WHERE status = 'FAILED'
            GROUP BY stage
            ORDER BY failure_count DESC
        """)
        
        failure_result = await self.db.execute(failure_query)
        failure_analysis = [{"stage": row.stage, "failures": row.failure_count} for row in failure_result]
        
        # Queue performance (simulated - would integrate with actual queue metrics)
        queue_metrics = {
            "average_queue_time_seconds": 2.3,
            "current_queue_size": 0,
            "processed_jobs_today": 45
        }
        
        metrics = {
            "stage_performance": stage_performance,
            "failure_analysis": failure_analysis,
            "queue_metrics": queue_metrics
        }
        
        # Cache for 5 minutes
        await self.redis.setex(cache_key, 300, json.dumps(metrics))
        return metrics
    
    async def track_user_action(self, user_id: str, action: str, metadata: Dict[str, Any] = None):
        """Track user actions for analytics"""
        
        action_data = {
            "user_id": user_id,
            "action": action,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        # Store in Redis list (keep last 1000 actions)
        await self.redis.lpush("analytics:user_actions", json.dumps(action_data))
        await self.redis.ltrim("analytics:user_actions", 0, 999)
        
        logger.info(f"Tracked action: {action} for user {user_id}")
    
    async def get_recent_actions(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent user actions"""
        
        actions_data = await self.redis.lrange("analytics:user_actions", 0, limit - 1)
        actions = []
        for action_json in actions_data:
            try:
                action = json.loads(action_json)
                actions.append(action)
            except json.JSONDecodeError:
                continue
        
        return actions
    
    async def generate_report(self, report_type: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate comprehensive reports"""
        
        params = params or {}
        
        if report_type == "executive_summary":
            return await self._generate_executive_summary(params)
        elif report_type == "team_performance":
            return await self._generate_team_performance_report(params)
        elif report_type == "upgrade_analysis":
            return await self._generate_upgrade_analysis_report(params)
        else:
            raise ValueError(f"Unknown report type: {report_type}")
    
    async def _generate_executive_summary(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Generate executive summary report"""
        
        days = params.get("days", 30)
        
        overview = await self.get_platform_overview()
        trends = await self.get_usage_trends(days)
        performance = await self.get_performance_metrics()
        
        # Calculate key insights
        total_time_saved = overview["total_upgrade_runs"] * 120  # Assume 2 hours saved per upgrade
        
        return {
            "report_type": "executive_summary",
            "generated_at": datetime.now().isoformat(),
            "period_days": days,
            "key_metrics": {
                "total_jobs_managed": overview["total_jobs"],
                "upgrade_success_rate": overview["success_rate"],
                "estimated_time_saved_hours": total_time_saved,
                "active_users": overview["active_users_30d"],
                "automation_rate": overview["pr_merge_rate"]
            },
            "trends": trends,
            "performance": performance,
            "recommendations": [
                "Continue monitoring success rates and address common failure points",
                "Consider expanding to more teams based on current adoption",
                "Optimize stages with highest average execution times"
            ]
        }
    
    async def _generate_team_performance_report(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Generate team performance report"""
        
        team = params.get("team")
        days = params.get("days", 30)
        
        # Team-specific metrics would be implemented here
        return {
            "report_type": "team_performance",
            "team": team,
            "generated_at": datetime.now().isoformat(),
            "period_days": days,
            "metrics": {
                "jobs_managed": 0,
                "upgrades_completed": 0,
                "success_rate": 0,
                "average_upgrade_time": 0
            }
        }
    
    async def _generate_upgrade_analysis_report(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Generate upgrade analysis report"""
        
        version_from = params.get("version_from")
        version_to = params.get("version_to")
        
        # Version-specific analysis would be implemented here
        return {
            "report_type": "upgrade_analysis",
            "version_from": version_from,
            "version_to": version_to,
            "generated_at": datetime.now().isoformat(),
            "analysis": {
                "total_upgrades": 0,
                "success_rate": 0,
                "common_issues": [],
                "recommendations": []
            }
        }
