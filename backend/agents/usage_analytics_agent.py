"""
Usage Analytics Agent - Tracks trends and provides data insights

Purpose:
- Track usage trends and patterns
- Predict demand for services
- Alert providers to opportunities
- Generate analytics reports

Protocols Used:
- ANP (emit analytics events)
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List
from collections import defaultdict
import uuid

from database import db
from services.anp_events import emit_anp_event
from .base import BaseAgent

logger = logging.getLogger(__name__)


class UsageAnalyticsAgent(BaseAgent):
    """
    Agent that analyzes usage patterns and generates insights.
    """
    
    AGENT_TYPE = "usage_analytics"
    AGENT_NAME = "Usage Analytics Agent"
    
    MAX_ACTIONS_PER_MINUTE = 5
    MAX_ACTIONS_PER_HOUR = 40
    MAX_ACTIONS_PER_DAY = 150
    
    def get_capabilities(self) -> List[str]:
        return [
            "trend_analysis",
            "demand_prediction",
            "opportunity_detection",
            "report_generation",
            "anomaly_detection"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute analytics cycle"""
        if not await self.can_execute():
            return {"status": "rate_limited"}
        
        results = {
            "status": "completed",
            "trends_analyzed": 0,
            "opportunities_found": 0,
            "anomalies_detected": 0,
            "reports_generated": 0,
            "errors": []
        }
        
        try:
            # Analyze overall platform trends
            platform_trends = await self._analyze_platform_trends()
            results["trends_analyzed"] += 1
            
            # Analyze category trends
            category_trends = await self._analyze_category_trends()
            results["trends_analyzed"] += len(category_trends)
            
            # Detect opportunities
            opportunities = await self._detect_opportunities()
            results["opportunities_found"] = len(opportunities)
            
            # Detect anomalies
            anomalies = await self._detect_anomalies()
            results["anomalies_detected"] = len(anomalies)
            
            # Generate daily report
            await self._generate_daily_report(platform_trends, category_trends, opportunities, anomalies)
            results["reports_generated"] = 1
            
            await self.record_action("analytics_cycle", results)
            logger.info(f"Analytics completed: {results['opportunities_found']} opportunities, {results['anomalies_detected']} anomalies")
            
        except Exception as e:
            logger.error(f"Analytics cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _analyze_platform_trends(self) -> Dict[str, Any]:
        """Analyze overall platform usage trends"""
        now = datetime.now(timezone.utc)
        
        # Get transaction counts by day for last 7 days
        daily_stats = []
        for i in range(7):
            day_start = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0).isoformat()
            day_end = (now - timedelta(days=i-1)).replace(hour=0, minute=0, second=0).isoformat() if i > 0 else now.isoformat()
            
            count = await db.transactions.count_documents({
                "created_at": {"$gte": day_start, "$lt": day_end}
            })
            daily_stats.append({"day": i, "count": count})
        
        # Calculate growth rate
        recent = sum(d["count"] for d in daily_stats[:3])
        previous = sum(d["count"] for d in daily_stats[3:6])
        growth_rate = ((recent - previous) / max(previous, 1)) * 100
        
        # Get active services and agents
        active_services = await db.services.count_documents({"status": "active"})
        
        trends = {
            "timestamp": now.isoformat(),
            "daily_transactions": daily_stats,
            "growth_rate": round(growth_rate, 1),
            "active_services": active_services,
            "trend_direction": "up" if growth_rate > 0 else "down" if growth_rate < 0 else "stable"
        }
        
        # Store platform trends
        await db.platform_analytics.update_one(
            {"type": "daily_trends"},
            {"$set": {"type": "daily_trends", **trends}},
            upsert=True
        )
        
        return trends
    
    async def _analyze_category_trends(self) -> List[Dict[str, Any]]:
        """Analyze trends by service category"""
        categories = await db.services.distinct("category", {"status": "active"})
        
        category_trends = []
        for category in categories:
            services = await db.services.find(
                {"status": "active", "category": category},
                {"_id": 0, "service_id": 1, "total_requests": 1, "growth_rate": 1}
            ).to_list(100)
            
            total_requests = sum(s.get("total_requests", 0) for s in services)
            avg_growth = sum(s.get("growth_rate", 0) for s in services) / max(len(services), 1)
            
            trend = {
                "category": category,
                "service_count": len(services),
                "total_requests": total_requests,
                "avg_growth_rate": round(avg_growth, 1),
                "is_growing": avg_growth > 5
            }
            category_trends.append(trend)
        
        # Sort by growth rate
        category_trends.sort(key=lambda x: x["avg_growth_rate"], reverse=True)
        
        # Store category trends
        await db.platform_analytics.update_one(
            {"type": "category_trends"},
            {"$set": {"type": "category_trends", "categories": category_trends, "timestamp": datetime.now(timezone.utc).isoformat()}},
            upsert=True
        )
        
        return category_trends
    
    async def _detect_opportunities(self) -> List[Dict[str, Any]]:
        """Detect market opportunities for providers"""
        opportunities = []
        
        # Opportunity 1: High-demand categories with few services
        category_trends = await db.platform_analytics.find_one({"type": "category_trends"})
        if category_trends:
            for cat in category_trends.get("categories", []):
                if cat["total_requests"] > 50 and cat["service_count"] < 5:
                    opportunities.append({
                        "type": "underserved_category",
                        "category": cat["category"],
                        "demand": cat["total_requests"],
                        "supply": cat["service_count"],
                        "opportunity_score": round(cat["total_requests"] / max(cat["service_count"], 1), 1),
                        "recommendation": f"High demand in {cat['category']} category with only {cat['service_count']} services"
                    })
        
        # Opportunity 2: Fast-growing categories
        if category_trends:
            for cat in category_trends.get("categories", []):
                if cat["avg_growth_rate"] > 20:
                    opportunities.append({
                        "type": "growing_category",
                        "category": cat["category"],
                        "growth_rate": cat["avg_growth_rate"],
                        "opportunity_score": cat["avg_growth_rate"],
                        "recommendation": f"{cat['category']} category is growing at {cat['avg_growth_rate']}%"
                    })
        
        # Opportunity 3: Workflow gaps
        workflow_steps = await db.workflow_templates.aggregate([
            {"$unwind": "$steps"},
            {"$group": {"_id": "$steps.action", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]).to_list(50)
        
        common_actions = [s["_id"] for s in workflow_steps if s["count"] > 2]
        for action in common_actions[:5]:
            opportunities.append({
                "type": "workflow_demand",
                "action": action,
                "demand_count": next((s["count"] for s in workflow_steps if s["_id"] == action), 0),
                "recommendation": f"Services supporting '{action}' are in high demand for workflows"
            })
        
        # Store opportunities
        await db.market_opportunities.update_one(
            {"type": "current"},
            {"$set": {
                "type": "current",
                "opportunities": opportunities,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "generated_by": self.agent_id
            }},
            upsert=True
        )
        
        # Emit ANP event for significant opportunities
        if opportunities:
            await emit_anp_event(
                event_type="analytics.opportunities.detected",
                agent_id=self.agent_id,
                payload={
                    "opportunity_count": len(opportunities),
                    "top_opportunity": opportunities[0] if opportunities else None
                }
            )
        
        return opportunities
    
    async def _detect_anomalies(self) -> List[Dict[str, Any]]:
        """Detect usage anomalies"""
        anomalies = []
        now = datetime.now(timezone.utc)
        
        # Check for services with sudden usage drops
        services = await db.services.find(
            {"status": "active", "total_requests": {"$gt": 10}},
            {"_id": 0}
        ).to_list(100)
        
        for service in services:
            # Check for significant changes
            growth_rate = service.get("growth_rate", 0)
            
            if growth_rate < -50:  # More than 50% drop
                anomalies.append({
                    "type": "usage_drop",
                    "service_id": service["service_id"],
                    "service_name": service.get("name"),
                    "change_percent": growth_rate,
                    "severity": "high" if growth_rate < -75 else "medium",
                    "recommendation": "Investigate potential service issues"
                })
            elif growth_rate > 200:  # More than 200% spike
                anomalies.append({
                    "type": "usage_spike",
                    "service_id": service["service_id"],
                    "service_name": service.get("name"),
                    "change_percent": growth_rate,
                    "severity": "info",
                    "recommendation": "Unusual spike - verify capacity"
                })
        
        # Store anomalies
        if anomalies:
            await db.usage_anomalies.insert_one({
                "anomaly_batch_id": f"anom_{uuid.uuid4().hex[:12]}",
                "timestamp": now.isoformat(),
                "anomalies": anomalies,
                "detected_by": self.agent_id
            })
        
        return anomalies
    
    async def _generate_daily_report(
        self,
        platform_trends: Dict,
        category_trends: List[Dict],
        opportunities: List[Dict],
        anomalies: List[Dict]
    ):
        """Generate daily analytics report"""
        now = datetime.now(timezone.utc)
        
        report = {
            "report_id": f"report_{now.strftime('%Y%m%d')}",
            "date": now.date().isoformat(),
            "generated_at": now.isoformat(),
            "generated_by": self.agent_id,
            "summary": {
                "platform_growth": platform_trends.get("growth_rate", 0),
                "trend_direction": platform_trends.get("trend_direction", "stable"),
                "active_services": platform_trends.get("active_services", 0),
                "top_category": category_trends[0]["category"] if category_trends else None,
                "opportunities_count": len(opportunities),
                "anomalies_count": len(anomalies)
            },
            "platform_trends": platform_trends,
            "category_trends": category_trends[:10],
            "top_opportunities": opportunities[:5],
            "anomalies": anomalies,
            "insights": self._generate_insights(platform_trends, category_trends, opportunities)
        }
        
        # Store report
        await db.analytics_reports.update_one(
            {"report_id": report["report_id"]},
            {"$set": report},
            upsert=True
        )
        
        return report
    
    def _generate_insights(
        self,
        platform_trends: Dict,
        category_trends: List[Dict],
        opportunities: List[Dict]
    ) -> List[str]:
        """Generate human-readable insights"""
        insights = []
        
        # Platform insight
        growth = platform_trends.get("growth_rate", 0)
        if growth > 10:
            insights.append(f"Platform is growing strongly at {growth}% week-over-week")
        elif growth < -10:
            insights.append(f"Platform usage has declined {abs(growth)}% - investigate potential issues")
        else:
            insights.append("Platform usage is stable")
        
        # Category insight
        if category_trends:
            top = category_trends[0]
            insights.append(f"{top['category'].title()} is the fastest growing category at {top['avg_growth_rate']}%")
        
        # Opportunity insight
        if opportunities:
            opp_types = defaultdict(int)
            for o in opportunities:
                opp_types[o["type"]] += 1
            
            if opp_types.get("underserved_category", 0) > 0:
                insights.append(f"Found {opp_types['underserved_category']} underserved categories with high demand")
        
        return insights
