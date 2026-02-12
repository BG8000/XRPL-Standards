"""
Curation Agent - Curates and categorizes services into collections

Purpose:
- Auto-curate service collections based on themes
- Tag and categorize services intelligently
- Create "Best of" and featured collections
- Surface hidden gems and underrated services

Protocols Used:
- ANP (emit curation events)
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List
import uuid

from database import db
from services.anp_events import emit_anp_event
from .base import BaseAgent

logger = logging.getLogger(__name__)


class CurationAgent(BaseAgent):
    """
    Agent that curates services into themed collections.
    """
    
    AGENT_TYPE = "curation"
    AGENT_NAME = "Curation Agent"
    
    MAX_ACTIONS_PER_MINUTE = 8
    MAX_ACTIONS_PER_HOUR = 60
    MAX_ACTIONS_PER_DAY = 200
    
    # Collection templates
    COLLECTION_TEMPLATES = [
        {
            "slug": "best-ai-tools",
            "name": "Best AI Tools",
            "description": "Top-rated AI and machine learning services",
            "criteria": {"category": "ai", "min_score": 70}
        },
        {
            "slug": "hidden-gems",
            "name": "Hidden Gems",
            "description": "Underrated services with great quality",
            "criteria": {"max_requests": 50, "min_quality_score": 75}
        },
        {
            "slug": "new-arrivals",
            "name": "New Arrivals",
            "description": "Recently added services worth checking out",
            "criteria": {"days_since_creation": 7}
        },
        {
            "slug": "most-reliable",
            "name": "Most Reliable",
            "description": "Services with 99%+ uptime",
            "criteria": {"min_reliability": 99}
        },
        {
            "slug": "budget-friendly",
            "name": "Budget Friendly",
            "description": "Great services at low prices",
            "criteria": {"max_price": 0.5, "min_quality_score": 60}
        },
        {
            "slug": "power-tools",
            "name": "Power Tools",
            "description": "High-volume services for heavy workloads",
            "criteria": {"min_requests": 100, "min_reliability": 95}
        },
        {
            "slug": "sandbox-stars",
            "name": "Sandbox Stars",
            "description": "Best services to try for free",
            "criteria": {"sandbox_enabled": True, "min_sandbox_uses": 10}
        },
        {
            "slug": "workflow-essentials",
            "name": "Workflow Essentials",
            "description": "Most used in workflow templates",
            "criteria": {"min_workflow_uses": 3}
        }
    ]
    
    def get_capabilities(self) -> List[str]:
        return [
            "collection_creation",
            "service_tagging",
            "theme_detection",
            "quality_curation",
            "hidden_gem_discovery"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute curation cycle"""
        if not await self.can_execute():
            return {"status": "rate_limited"}
        
        results = {
            "status": "completed",
            "collections_updated": 0,
            "services_curated": 0,
            "tags_added": 0,
            "errors": []
        }
        
        try:
            # Update all collection templates
            for template in self.COLLECTION_TEMPLATES:
                try:
                    collection_result = await self._update_collection(template)
                    results["collections_updated"] += 1
                    results["services_curated"] += collection_result.get("service_count", 0)
                except Exception as e:
                    results["errors"].append(f"Error updating {template['slug']}: {str(e)}")
            
            # Auto-tag uncategorized services
            tags_result = await self._auto_tag_services()
            results["tags_added"] = tags_result.get("tags_added", 0)
            
            # Discover hidden gems
            await self._discover_hidden_gems()
            
            await self.record_action("curation_cycle", results)
            logger.info(f"Curation completed: {results['collections_updated']} collections, {results['services_curated']} services")
            
        except Exception as e:
            logger.error(f"Curation cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _update_collection(self, template: Dict[str, Any]) -> Dict[str, Any]:
        """Update a collection based on its criteria"""
        slug = template["slug"]
        criteria = template["criteria"]
        now = datetime.now(timezone.utc).isoformat()
        
        # Build query based on criteria
        query = {"status": "active"}
        
        if "category" in criteria:
            query["category"] = criteria["category"]
        
        if "min_score" in criteria:
            query["$or"] = [
                {"composite_score": {"$gte": criteria["min_score"]}},
                {"quality_score": {"$gte": criteria["min_score"]}}
            ]
        
        if "max_requests" in criteria:
            query["total_requests"] = {"$lte": criteria["max_requests"]}
        
        if "min_quality_score" in criteria:
            query["quality_score"] = {"$gte": criteria["min_quality_score"]}
        
        if "min_reliability" in criteria:
            # Calculate from ACP success rate
            pass  # Will filter in post-processing
        
        if "max_price" in criteria:
            query["price_per_request"] = {"$lte": criteria["max_price"]}
        
        if "min_requests" in criteria:
            query["total_requests"] = {"$gte": criteria["min_requests"]}
        
        if "sandbox_enabled" in criteria:
            query["sandbox_enabled"] = criteria["sandbox_enabled"]
        
        # Fetch matching services
        services = await db.services.find(
            query,
            {"_id": 0, "service_id": 1, "name": 1, "category": 1, 
             "quality_score": 1, "composite_score": 1, "total_requests": 1,
             "price_per_request": 1}
        ).limit(50).to_list(50)
        
        # Post-process filtering
        filtered_services = []
        for service in services:
            # Check reliability if needed
            if "min_reliability" in criteria:
                acp_success = service.get("acp_success_count", 0)
                acp_total = service.get("acp_ping_count", 1)
                reliability = (acp_success / max(acp_total, 1)) * 100
                if reliability < criteria["min_reliability"]:
                    continue
            
            filtered_services.append({
                "service_id": service["service_id"],
                "name": service.get("name"),
                "category": service.get("category"),
                "score": service.get("composite_score") or service.get("quality_score", 0)
            })
        
        # Sort by score
        filtered_services.sort(key=lambda x: x.get("score", 0), reverse=True)
        
        # Store collection
        collection = {
            "collection_id": f"col_{slug}",
            "slug": slug,
            "name": template["name"],
            "description": template["description"],
            "criteria": criteria,
            "services": filtered_services[:20],  # Top 20
            "service_count": len(filtered_services[:20]),
            "updated_at": now,
            "curated_by": self.agent_id
        }
        
        await db.curated_collections.update_one(
            {"slug": slug},
            {"$set": collection},
            upsert=True
        )
        
        # Emit ANP event if collection is notable
        if len(filtered_services) >= 5:
            await emit_anp_event(
                event_type="collection.updated",
                agent_id=self.agent_id,
                payload={
                    "collection": template["name"],
                    "service_count": len(filtered_services[:20])
                }
            )
        
        return {"service_count": len(filtered_services[:20])}
    
    async def _auto_tag_services(self) -> Dict[str, Any]:
        """Auto-tag services based on their characteristics"""
        tags_added = 0
        
        # Find services without tags
        services = await db.services.find(
            {"status": "active", "$or": [{"tags": {"$exists": False}}, {"tags": {"$size": 0}}]},
            {"_id": 0}
        ).limit(30).to_list(30)
        
        for service in services:
            auto_tags = []
            
            # Category-based tags
            category = service.get("category", "")
            if category == "ai":
                auto_tags.extend(["machine-learning", "artificial-intelligence"])
            elif category == "data":
                auto_tags.extend(["data-processing", "analytics"])
            elif category == "finance":
                auto_tags.extend(["fintech", "payments"])
            
            # Feature-based tags
            if service.get("sandbox_enabled"):
                auto_tags.append("free-trial")
            if service.get("a2a_enabled"):
                auto_tags.append("agent-to-agent")
            if service.get("acp_enabled"):
                auto_tags.append("health-monitoring")
            
            # Quality-based tags
            if service.get("quality_score", 0) >= 80:
                auto_tags.append("high-quality")
            if service.get("reliability_badge") == "gold":
                auto_tags.append("gold-reliability")
            
            # Price-based tags
            price = service.get("price_per_request", 0)
            if price <= 0.5:
                auto_tags.append("budget")
            elif price >= 5:
                auto_tags.append("premium")
            
            if auto_tags:
                await db.services.update_one(
                    {"service_id": service["service_id"]},
                    {"$addToSet": {"tags": {"$each": auto_tags}}}
                )
                tags_added += len(auto_tags)
        
        return {"tags_added": tags_added}
    
    async def _discover_hidden_gems(self):
        """Find and highlight underrated services"""
        now = datetime.now(timezone.utc).isoformat()
        
        # Hidden gems: Low usage but high quality
        pipeline = [
            {"$match": {
                "status": "active",
                "total_requests": {"$lt": 50},
                "$or": [
                    {"quality_score": {"$gte": 75}},
                    {"composite_score": {"$gte": 70}}
                ]
            }},
            {"$sort": {"quality_score": -1}},
            {"$limit": 10}
        ]
        
        gems = await db.services.aggregate(pipeline).to_list(10)
        
        for gem in gems:
            # Mark as hidden gem
            await db.services.update_one(
                {"service_id": gem["service_id"]},
                {
                    "$set": {
                        "is_hidden_gem": True,
                        "hidden_gem_discovered_at": now,
                        "hidden_gem_discovered_by": self.agent_id
                    }
                }
            )
        
        if gems:
            await emit_anp_event(
                event_type="hidden_gems.discovered",
                agent_id=self.agent_id,
                payload={
                    "count": len(gems),
                    "services": [g["service_id"] for g in gems]
                }
            )
