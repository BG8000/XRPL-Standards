"""
Recommendation Agent - Analyzes agent usage patterns and suggests complementary services

Purpose:
- Track which services are commonly used together
- Generate "frequently used with" recommendations
- Identify complementary service pairs
- Surface cross-sell opportunities

Protocols Used:
- ANP (emit recommendation events)
- Internal analytics
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from collections import defaultdict
import uuid

from database import db
from services.anp_events import emit_anp_event, ANPEventType
from .base import BaseAgent

logger = logging.getLogger(__name__)


class RecommendationAgent(BaseAgent):
    """
    Agent that analyzes usage patterns and generates service recommendations.
    """
    
    AGENT_TYPE = "recommendation"
    AGENT_NAME = "Recommendation Agent"
    
    # Rate limits
    MAX_ACTIONS_PER_MINUTE = 10
    MAX_ACTIONS_PER_HOUR = 60
    MAX_ACTIONS_PER_DAY = 300
    
    # Analysis configuration
    MIN_CO_USAGE_COUNT = 2  # Minimum times services must be used together
    RECOMMENDATION_LIMIT = 5  # Max recommendations per service
    ANALYSIS_WINDOW_DAYS = 30  # Look back period for usage patterns
    
    def get_capabilities(self) -> List[str]:
        return [
            "usage_pattern_analysis",
            "co_usage_detection",
            "complementary_service_discovery",
            "cross_sell_recommendations",
            "anp_broadcast"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute recommendation generation cycle"""
        if not await self.can_execute():
            return {"status": "rate_limited", "recommendations_generated": 0}
        
        results = {
            "status": "completed",
            "services_analyzed": 0,
            "recommendations_generated": 0,
            "co_usage_pairs_found": 0,
            "errors": []
        }
        
        try:
            # Step 1: Analyze co-usage patterns from transactions and A2A calls
            co_usage_data = await self._analyze_co_usage_patterns()
            results["co_usage_pairs_found"] = len(co_usage_data)
            
            # Step 2: Analyze workflow chains for service relationships
            workflow_relationships = await self._analyze_workflow_relationships()
            
            # Step 3: Generate recommendations for each service
            services = await db.services.find(
                {"status": "active"},
                {"_id": 0, "service_id": 1, "name": 1, "category": 1, "tags": 1}
            ).to_list(500)
            
            for service in services:
                try:
                    recommendations = await self._generate_recommendations(
                        service,
                        co_usage_data,
                        workflow_relationships
                    )
                    
                    if recommendations:
                        await self._store_recommendations(service["service_id"], recommendations)
                        results["recommendations_generated"] += len(recommendations)
                    
                    results["services_analyzed"] += 1
                    
                except Exception as e:
                    results["errors"].append(f"Error for {service['service_id']}: {str(e)}")
            
            # Step 4: Generate trending combinations
            await self._generate_trending_combinations(co_usage_data)
            
            await self.record_action("recommendation_cycle", results)
            
            logger.info(f"Recommendation cycle completed: {results['recommendations_generated']} recommendations for {results['services_analyzed']} services")
            
        except Exception as e:
            logger.error(f"Recommendation cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _analyze_co_usage_patterns(self) -> Dict[str, Dict[str, int]]:
        """Analyze which services are commonly used together by the same agents"""
        co_usage = defaultdict(lambda: defaultdict(int))
        
        cutoff_date = (datetime.now(timezone.utc) - timedelta(days=self.ANALYSIS_WINDOW_DAYS)).isoformat()
        
        # Get transactions grouped by agent
        pipeline = [
            {"$match": {"created_at": {"$gte": cutoff_date}}},
            {"$group": {
                "_id": "$agent_id",
                "services": {"$addToSet": "$service_id"}
            }},
            {"$match": {"services.1": {"$exists": True}}}  # Only agents using 2+ services
        ]
        
        agent_services = await db.transactions.aggregate(pipeline).to_list(1000)
        
        # Count co-usage pairs
        for agent_data in agent_services:
            services = agent_data["services"]
            for i, svc1 in enumerate(services):
                for svc2 in services[i+1:]:
                    co_usage[svc1][svc2] += 1
                    co_usage[svc2][svc1] += 1
        
        # Also analyze A2A call patterns
        a2a_pipeline = [
            {"$match": {"timestamp": {"$gte": cutoff_date}}},
            {"$group": {
                "_id": {
                    "caller": "$caller_service_id",
                    "target": "$target_service_id"
                },
                "count": {"$sum": 1}
            }},
            {"$match": {"count": {"$gte": self.MIN_CO_USAGE_COUNT}}}
        ]
        
        a2a_pairs = await db.a2a_calls.aggregate(a2a_pipeline).to_list(500)
        
        for pair in a2a_pairs:
            if pair["_id"]["caller"] and pair["_id"]["target"]:
                caller = pair["_id"]["caller"]
                target = pair["_id"]["target"]
                co_usage[caller][target] += pair["count"]
                co_usage[target][caller] += pair["count"]
        
        return dict(co_usage)
    
    async def _analyze_workflow_relationships(self) -> Dict[str, List[str]]:
        """Analyze workflow executions to find service chains"""
        relationships = defaultdict(list)
        
        # Get successful workflow executions
        workflows = await db.workflow_executions.find(
            {"success": True},
            {"_id": 0, "services_used": 1}
        ).to_list(500)
        
        for workflow in workflows:
            services = workflow.get("services_used", [])
            # Services in the same workflow are related
            for i, svc in enumerate(services):
                # Next service in chain is strongly related
                if i + 1 < len(services):
                    relationships[svc].append(services[i + 1])
                # Previous service is also related
                if i > 0:
                    relationships[svc].append(services[i - 1])
        
        return dict(relationships)
    
    async def _generate_recommendations(
        self,
        service: Dict[str, Any],
        co_usage_data: Dict[str, Dict[str, int]],
        workflow_relationships: Dict[str, List[str]]
    ) -> List[Dict[str, Any]]:
        """Generate recommendations for a single service"""
        service_id = service["service_id"]
        recommendations = []
        scores = defaultdict(float)
        
        # Factor 1: Co-usage patterns (weight: 3)
        if service_id in co_usage_data:
            for related_id, count in co_usage_data[service_id].items():
                if count >= self.MIN_CO_USAGE_COUNT:
                    scores[related_id] += count * 3
        
        # Factor 2: Workflow relationships (weight: 5)
        if service_id in workflow_relationships:
            for related_id in workflow_relationships[service_id]:
                scores[related_id] += 5
        
        # Factor 3: Same category bonus (weight: 1)
        same_category_services = await db.services.find(
            {
                "status": "active",
                "category": service.get("category"),
                "service_id": {"$ne": service_id}
            },
            {"_id": 0, "service_id": 1}
        ).limit(10).to_list(10)
        
        for svc in same_category_services:
            scores[svc["service_id"]] += 1
        
        # Factor 4: Shared tags (weight: 2 per shared tag)
        service_tags = set(service.get("tags", []))
        if service_tags:
            tagged_services = await db.services.find(
                {
                    "status": "active",
                    "tags": {"$in": list(service_tags)},
                    "service_id": {"$ne": service_id}
                },
                {"_id": 0, "service_id": 1, "tags": 1}
            ).limit(20).to_list(20)
            
            for svc in tagged_services:
                shared_tags = len(service_tags.intersection(set(svc.get("tags", []))))
                scores[svc["service_id"]] += shared_tags * 2
        
        # Sort by score and take top recommendations
        sorted_recommendations = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        
        for related_id, score in sorted_recommendations[:self.RECOMMENDATION_LIMIT]:
            if score >= self.MIN_CO_USAGE_COUNT:
                # Get service details
                related_service = await db.services.find_one(
                    {"service_id": related_id},
                    {"_id": 0, "service_id": 1, "name": 1, "category": 1, "description": 1}
                )
                
                if related_service:
                    recommendations.append({
                        "service_id": related_id,
                        "name": related_service.get("name"),
                        "category": related_service.get("category"),
                        "score": round(score, 2),
                        "reason": self._get_recommendation_reason(
                            service_id, related_id, co_usage_data, workflow_relationships
                        )
                    })
        
        return recommendations
    
    def _get_recommendation_reason(
        self,
        source_id: str,
        target_id: str,
        co_usage_data: Dict,
        workflow_relationships: Dict
    ) -> str:
        """Generate a human-readable reason for the recommendation"""
        reasons = []
        
        if source_id in co_usage_data and target_id in co_usage_data.get(source_id, {}):
            count = co_usage_data[source_id][target_id]
            reasons.append(f"Used together by {count} agents")
        
        if source_id in workflow_relationships and target_id in workflow_relationships.get(source_id, []):
            reasons.append("Commonly chained in workflows")
        
        if not reasons:
            reasons.append("Similar category/tags")
        
        return "; ".join(reasons)
    
    async def _store_recommendations(self, service_id: str, recommendations: List[Dict]):
        """Store recommendations in the database"""
        now = datetime.now(timezone.utc).isoformat()
        
        await db.service_recommendations.update_one(
            {"service_id": service_id},
            {
                "$set": {
                    "service_id": service_id,
                    "recommendations": recommendations,
                    "updated_at": now,
                    "generated_by": self.agent_id
                }
            },
            upsert=True
        )
        
        # Also update the service document
        await db.services.update_one(
            {"service_id": service_id},
            {
                "$set": {
                    "recommendations": recommendations[:3],  # Top 3 on service doc
                    "recommendations_updated_at": now
                }
            }
        )
    
    async def _generate_trending_combinations(self, co_usage_data: Dict):
        """Generate trending service combinations"""
        combinations = []
        seen_pairs = set()
        
        for svc1, related in co_usage_data.items():
            for svc2, count in related.items():
                if count >= self.MIN_CO_USAGE_COUNT:
                    pair_key = tuple(sorted([svc1, svc2]))
                    if pair_key not in seen_pairs:
                        seen_pairs.add(pair_key)
                        combinations.append({
                            "services": list(pair_key),
                            "co_usage_count": count
                        })
        
        # Sort by co-usage count
        combinations.sort(key=lambda x: x["co_usage_count"], reverse=True)
        
        # Store top trending combinations
        now = datetime.now(timezone.utc).isoformat()
        await db.trending_combinations.update_one(
            {"type": "service_pairs"},
            {
                "$set": {
                    "type": "service_pairs",
                    "combinations": combinations[:20],
                    "updated_at": now,
                    "generated_by": self.agent_id
                }
            },
            upsert=True
        )
    
    async def get_recommendations_for_service(self, service_id: str) -> List[Dict]:
        """Get recommendations for a specific service"""
        rec_doc = await db.service_recommendations.find_one(
            {"service_id": service_id},
            {"_id": 0}
        )
        
        if rec_doc:
            return rec_doc.get("recommendations", [])
        
        return []
    
    async def get_trending_combinations(self, limit: int = 10) -> List[Dict]:
        """Get trending service combinations"""
        doc = await db.trending_combinations.find_one(
            {"type": "service_pairs"},
            {"_id": 0}
        )
        
        if doc:
            return doc.get("combinations", [])[:limit]
        
        return []
