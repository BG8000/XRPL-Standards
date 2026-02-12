"""
AI-Powered Service Recommendation Engine

Provides intelligent service recommendations using:
- Semantic similarity matching
- Usage pattern analysis
- Collaborative filtering
- Multi-provider AI for intent classification

Features:
- Real-time recommendations based on agent context
- Personalized suggestions based on usage history
- Similar service discovery
- Trending and popular service suggestions
"""

import os
import json
import logging
import asyncio
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict
import hashlib

from database import db
from services.ai_service import get_ai_service, AIProvider

logger = logging.getLogger(__name__)


class RecommendationEngine:
    """
    AI-Powered Service Recommendation Engine
    
    Provides multiple recommendation strategies:
    1. Intent-based: AI classifies query and matches to services
    2. Similarity-based: Find services similar to a given service
    3. Collaborative: Recommend based on what similar agents use
    4. Trending: Popular and rising services
    5. Personalized: Based on agent's usage history
    """
    
    def __init__(self):
        self.ai_service = get_ai_service()
        self._cache: Dict[str, Tuple[Any, float]] = {}
        self._cache_ttl = 300  # 5 minutes
    
    def _get_cached(self, key: str) -> Optional[Any]:
        """Get cached result if not expired"""
        if key in self._cache:
            value, expiry = self._cache[key]
            if datetime.now(timezone.utc).timestamp() < expiry:
                return value
        return None
    
    def _set_cached(self, key: str, value: Any):
        """Cache result with TTL"""
        expiry = datetime.now(timezone.utc).timestamp() + self._cache_ttl
        self._cache[key] = (value, expiry)
    
    # ==================== Intent-Based Recommendations ====================
    
    async def recommend_by_intent(
        self,
        query: str,
        agent_id: Optional[str] = None,
        limit: int = 10,
        provider: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get recommendations based on natural language intent.
        
        Uses AI to understand the query and match to relevant services.
        
        Args:
            query: Natural language description of what the agent needs
            agent_id: Agent making the request (for personalization)
            limit: Maximum recommendations
            provider: AI provider preference (openai, anthropic, gemini)
        
        Returns:
            Recommendations with confidence scores and explanations
        """
        cache_key = f"intent:{hashlib.md5(query.encode()).hexdigest()[:8]}"
        cached = self._get_cached(cache_key)
        if cached:
            return {**cached, "cached": True}
        
        # Get available services
        services = await db.services.find(
            {"status": {"$in": ["production", "active"]}},
            {
                "_id": 0, "service_id": 1, "name": 1, "description": 1,
                "category": 1, "price_per_request": 1, "health_status": 1,
                "sandbox": 1, "metrics": 1
            }
        ).limit(100).to_list(100)
        
        if not services:
            return {"recommendations": [], "message": "No services available"}
        
        # Use AI to classify intent and match
        if self.ai_service.is_available:
            ai_provider = AIProvider(provider) if provider else None
            
            result = await self.ai_service.classify_agent_intent(
                query=query,
                available_services=services,
                provider=ai_provider
            )
            
            if result.get("success") and result.get("classification"):
                classification = result["classification"]
                
                # Enrich recommendations with full service data
                recommendations = []
                for rec in classification.get("recommended_services", [])[:limit]:
                    service_id = rec.get("service_id")
                    service = next((s for s in services if s["service_id"] == service_id), None)
                    
                    if service:
                        recommendations.append({
                            "service_id": service_id,
                            "name": service["name"],
                            "description": service.get("description", "")[:200],
                            "category": service.get("category"),
                            "price": service.get("price_per_request", 0),
                            "health_status": service.get("health_status"),
                            "sandbox_enabled": service.get("sandbox", {}).get("enabled", False),
                            "relevance_score": rec.get("relevance_score", 0),
                            "reason": rec.get("reason", "")
                        })
                
                response = {
                    "query": query,
                    "intent": classification.get("intent"),
                    "confidence": classification.get("confidence", 0),
                    "recommendations": recommendations,
                    "alternative": classification.get("alternative_approach"),
                    "ai_provider": result.get("provider"),
                    "ai_model": result.get("model")
                }
                
                self._set_cached(cache_key, response)
                return response
        
        # Fallback to keyword matching
        return await self._keyword_match(query, services, limit)
    
    async def _keyword_match(
        self,
        query: str,
        services: List[Dict],
        limit: int
    ) -> Dict[str, Any]:
        """Fallback keyword-based matching"""
        query_words = set(query.lower().split())
        scored_services = []
        
        for service in services:
            name_words = set(service.get("name", "").lower().split())
            desc_words = set(service.get("description", "").lower().split())
            all_words = name_words | desc_words
            
            # Calculate simple relevance score
            matches = len(query_words & all_words)
            if matches > 0:
                score = matches / len(query_words)
                scored_services.append((service, score))
        
        # Sort by score
        scored_services.sort(key=lambda x: x[1], reverse=True)
        
        recommendations = []
        for service, score in scored_services[:limit]:
            recommendations.append({
                "service_id": service["service_id"],
                "name": service["name"],
                "description": service.get("description", "")[:200],
                "category": service.get("category"),
                "price": service.get("price_per_request", 0),
                "relevance_score": round(score, 2),
                "reason": "Keyword match"
            })
        
        return {
            "query": query,
            "intent": f"Find service for: {query}",
            "confidence": 0.5 if recommendations else 0,
            "recommendations": recommendations,
            "method": "keyword_fallback"
        }
    
    # ==================== Similarity-Based Recommendations ====================
    
    async def recommend_similar(
        self,
        service_id: str,
        limit: int = 5
    ) -> Dict[str, Any]:
        """
        Find services similar to a given service.
        
        Uses category, tags, and description similarity.
        """
        cache_key = f"similar:{service_id}:{limit}"
        cached = self._get_cached(cache_key)
        if cached:
            return {**cached, "cached": True}
        
        # Get the source service
        source = await db.services.find_one(
            {"service_id": service_id},
            {"_id": 0}
        )
        
        if not source:
            return {"error": "Service not found", "service_id": service_id}
        
        # Find similar services
        query = {
            "service_id": {"$ne": service_id},
            "status": {"$in": ["production", "active"]}
        }
        
        # Prefer same category
        if source.get("category"):
            query["category"] = source["category"]
        
        similar = await db.services.find(
            query,
            {"_id": 0, "service_id": 1, "name": 1, "description": 1,
             "category": 1, "price_per_request": 1, "health_status": 1}
        ).limit(limit * 2).to_list(limit * 2)
        
        # Score by description similarity (simple word overlap)
        source_words = set(source.get("description", "").lower().split())
        scored = []
        
        for svc in similar:
            svc_words = set(svc.get("description", "").lower().split())
            if source_words and svc_words:
                similarity = len(source_words & svc_words) / len(source_words | svc_words)
            else:
                similarity = 0.5 if svc.get("category") == source.get("category") else 0.1
            
            scored.append({
                "service_id": svc["service_id"],
                "name": svc["name"],
                "description": svc.get("description", "")[:200],
                "category": svc.get("category"),
                "price": svc.get("price_per_request", 0),
                "similarity_score": round(similarity, 2),
                "reason": f"Same category: {svc.get('category')}" if similarity >= 0.5 else "Related service"
            })
        
        # Sort by similarity
        scored.sort(key=lambda x: x["similarity_score"], reverse=True)
        
        response = {
            "source_service": {
                "service_id": service_id,
                "name": source["name"],
                "category": source.get("category")
            },
            "similar_services": scored[:limit]
        }
        
        self._set_cached(cache_key, response)
        return response
    
    # ==================== Collaborative Filtering ====================
    
    async def recommend_collaborative(
        self,
        agent_id: str,
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        Recommend services based on what similar agents use.
        
        Finds agents with similar usage patterns and recommends
        services they use that this agent hasn't tried.
        """
        cache_key = f"collab:{agent_id}"
        cached = self._get_cached(cache_key)
        if cached:
            return {**cached, "cached": True}
        
        # Get this agent's usage history
        agent_usage = await db.transactions.find(
            {"agent_id": agent_id, "status": "completed"},
            {"service_id": 1}
        ).limit(100).to_list(100)
        
        used_services = set(t["service_id"] for t in agent_usage)
        
        if not used_services:
            # No history, return trending instead
            return await self.recommend_trending(limit=limit)
        
        # Find agents who used the same services
        similar_agents = await db.transactions.aggregate([
            {"$match": {"service_id": {"$in": list(used_services)}, "agent_id": {"$ne": agent_id}}},
            {"$group": {"_id": "$agent_id", "common_services": {"$addToSet": "$service_id"}}},
            {"$project": {"overlap": {"$size": "$common_services"}}},
            {"$sort": {"overlap": -1}},
            {"$limit": 20}
        ]).to_list(20)
        
        if not similar_agents:
            return await self.recommend_trending(limit=limit)
        
        similar_agent_ids = [a["_id"] for a in similar_agents]
        
        # Get services used by similar agents but not by this agent
        recommendations_pipeline = [
            {"$match": {"agent_id": {"$in": similar_agent_ids}, "service_id": {"$nin": list(used_services)}}},
            {"$group": {"_id": "$service_id", "usage_count": {"$sum": 1}}},
            {"$sort": {"usage_count": -1}},
            {"$limit": limit}
        ]
        
        recommended_ids = await db.transactions.aggregate(recommendations_pipeline).to_list(limit)
        
        if not recommended_ids:
            return await self.recommend_trending(limit=limit)
        
        # Get service details
        service_ids = [r["_id"] for r in recommended_ids]
        services = await db.services.find(
            {"service_id": {"$in": service_ids}},
            {"_id": 0}
        ).to_list(len(service_ids))
        
        service_map = {s["service_id"]: s for s in services}
        
        recommendations = []
        for rec in recommended_ids:
            service = service_map.get(rec["_id"])
            if service:
                recommendations.append({
                    "service_id": rec["_id"],
                    "name": service["name"],
                    "description": service.get("description", "")[:200],
                    "category": service.get("category"),
                    "price": service.get("price_per_request", 0),
                    "used_by_similar_agents": rec["usage_count"],
                    "reason": f"Used by {rec['usage_count']} agents with similar preferences"
                })
        
        response = {
            "agent_id": agent_id,
            "method": "collaborative_filtering",
            "similar_agents_found": len(similar_agents),
            "recommendations": recommendations
        }
        
        self._set_cached(cache_key, response)
        return response
    
    # ==================== Trending Recommendations ====================
    
    async def recommend_trending(
        self,
        period: str = "24h",
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        Get trending services based on recent activity.
        """
        cache_key = f"trending:{period}:{limit}"
        cached = self._get_cached(cache_key)
        if cached:
            return {**cached, "cached": True}
        
        # Calculate time window
        now = datetime.now(timezone.utc)
        if period == "24h":
            since = now - timedelta(hours=24)
        elif period == "7d":
            since = now - timedelta(days=7)
        else:
            since = now - timedelta(hours=24)
        
        # Get trending by transaction count
        pipeline = [
            {"$match": {"created_at": {"$gte": since.isoformat()}, "status": "completed"}},
            {"$group": {"_id": "$service_id", "calls": {"$sum": 1}}},
            {"$sort": {"calls": -1}},
            {"$limit": limit}
        ]
        
        trending = await db.transactions.aggregate(pipeline).to_list(limit)
        
        if not trending:
            # Fallback to most popular overall
            trending = await db.services.find(
                {"status": {"$in": ["production", "active"]}},
                {"_id": 0, "service_id": 1}
            ).sort("metrics.total_calls", -1).limit(limit).to_list(limit)
            trending = [{"_id": s["service_id"], "calls": 0} for s in trending]
        
        # Get service details
        service_ids = [t["_id"] for t in trending]
        services = await db.services.find(
            {"service_id": {"$in": service_ids}},
            {"_id": 0}
        ).to_list(len(service_ids))
        
        service_map = {s["service_id"]: s for s in services}
        
        recommendations = []
        for i, t in enumerate(trending):
            service = service_map.get(t["_id"])
            if service:
                recommendations.append({
                    "rank": i + 1,
                    "service_id": t["_id"],
                    "name": service["name"],
                    "description": service.get("description", "")[:200],
                    "category": service.get("category"),
                    "price": service.get("price_per_request", 0),
                    "calls_in_period": t["calls"],
                    "health_status": service.get("health_status"),
                    "reason": f"#{i+1} trending with {t['calls']} calls"
                })
        
        response = {
            "period": period,
            "recommendations": recommendations,
            "generated_at": now.isoformat()
        }
        
        self._set_cached(cache_key, response)
        return response
    
    # ==================== Personalized Recommendations ====================
    
    async def recommend_personalized(
        self,
        agent_id: str,
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        Get personalized recommendations based on agent's history.
        
        Combines:
        - Agent's preferred categories
        - Price range preferences
        - Similar service suggestions
        - Collaborative filtering
        """
        cache_key = f"personalized:{agent_id}"
        cached = self._get_cached(cache_key)
        if cached:
            return {**cached, "cached": True}
        
        # Get agent's usage profile
        profile = await self._build_agent_profile(agent_id)
        
        if not profile["has_history"]:
            # New agent, return trending
            trending = await self.recommend_trending(limit=limit)
            return {
                "agent_id": agent_id,
                "method": "trending_fallback",
                "message": "No usage history found, showing trending services",
                "recommendations": trending.get("recommendations", [])
            }
        
        # Build personalized query
        query = {
            "status": {"$in": ["production", "active"]},
            "service_id": {"$nin": list(profile["used_services"])}  # Exclude already used
        }
        
        # Prefer agent's favorite categories
        if profile["top_categories"]:
            query["category"] = {"$in": profile["top_categories"]}
        
        # Consider price preferences
        if profile["avg_price"] > 0:
            query["price_per_request"] = {"$lte": profile["avg_price"] * 1.5}
        
        services = await db.services.find(
            query,
            {"_id": 0}
        ).sort("metrics.total_calls", -1).limit(limit).to_list(limit)
        
        recommendations = []
        for service in services:
            score = self._calculate_personalization_score(service, profile)
            recommendations.append({
                "service_id": service["service_id"],
                "name": service["name"],
                "description": service.get("description", "")[:200],
                "category": service.get("category"),
                "price": service.get("price_per_request", 0),
                "personalization_score": round(score, 2),
                "reason": self._get_personalization_reason(service, profile)
            })
        
        # Sort by personalization score
        recommendations.sort(key=lambda x: x["personalization_score"], reverse=True)
        
        response = {
            "agent_id": agent_id,
            "method": "personalized",
            "profile_summary": {
                "total_calls": profile["total_calls"],
                "top_categories": profile["top_categories"],
                "avg_price": round(profile["avg_price"], 2)
            },
            "recommendations": recommendations[:limit]
        }
        
        self._set_cached(cache_key, response)
        return response
    
    async def _build_agent_profile(self, agent_id: str) -> Dict[str, Any]:
        """Build agent usage profile for personalization"""
        # Get usage history
        transactions = await db.transactions.find(
            {"agent_id": agent_id, "status": "completed"},
            {"service_id": 1, "amount": 1}
        ).limit(500).to_list(500)
        
        if not transactions:
            return {"has_history": False}
        
        used_services = set(t["service_id"] for t in transactions)
        
        # Get service details for used services
        services = await db.services.find(
            {"service_id": {"$in": list(used_services)}},
            {"_id": 0, "service_id": 1, "category": 1, "price_per_request": 1}
        ).to_list(len(used_services))
        
        # Calculate category preferences
        category_counts = defaultdict(int)
        prices = []
        
        for service in services:
            category_counts[service.get("category", "general")] += 1
            if service.get("price_per_request"):
                prices.append(service["price_per_request"])
        
        top_categories = sorted(category_counts.keys(), key=lambda c: category_counts[c], reverse=True)[:3]
        avg_price = sum(prices) / len(prices) if prices else 0
        
        return {
            "has_history": True,
            "total_calls": len(transactions),
            "used_services": used_services,
            "category_counts": dict(category_counts),
            "top_categories": top_categories,
            "avg_price": avg_price
        }
    
    def _calculate_personalization_score(self, service: Dict, profile: Dict) -> float:
        """Calculate how well a service matches the agent's profile"""
        score = 0.5  # Base score
        
        # Category match
        if service.get("category") in profile.get("top_categories", []):
            score += 0.3
        
        # Price similarity
        avg_price = profile.get("avg_price", 0)
        if avg_price > 0:
            service_price = service.get("price_per_request", 0)
            if service_price <= avg_price:
                score += 0.2
            elif service_price <= avg_price * 1.5:
                score += 0.1
        
        # Health bonus
        if service.get("health_status") == "healthy":
            score += 0.1
        
        return min(score, 1.0)
    
    def _get_personalization_reason(self, service: Dict, profile: Dict) -> str:
        """Generate explanation for why this service is recommended"""
        reasons = []
        
        if service.get("category") in profile.get("top_categories", []):
            reasons.append(f"Matches your preferred category: {service['category']}")
        
        avg_price = profile.get("avg_price", 0)
        if avg_price > 0 and service.get("price_per_request", 0) <= avg_price:
            reasons.append("Within your typical price range")
        
        if service.get("health_status") == "healthy":
            reasons.append("Highly reliable service")
        
        return "; ".join(reasons) if reasons else "Based on your usage patterns"
    
    # ==================== Batch Recommendations ====================
    
    async def get_all_recommendations(
        self,
        agent_id: Optional[str] = None,
        query: Optional[str] = None,
        limit: int = 5
    ) -> Dict[str, Any]:
        """
        Get recommendations from all strategies.
        
        Returns a combined view of:
        - Intent-based (if query provided)
        - Personalized (if agent_id provided)
        - Collaborative (if agent_id provided)
        - Trending
        """
        results = {}
        
        # Always include trending
        results["trending"] = await self.recommend_trending(limit=limit)
        
        # Intent-based if query provided
        if query:
            results["intent_based"] = await self.recommend_by_intent(
                query=query,
                agent_id=agent_id,
                limit=limit
            )
        
        # Personalized and collaborative if agent_id provided
        if agent_id:
            results["personalized"] = await self.recommend_personalized(
                agent_id=agent_id,
                limit=limit
            )
            results["collaborative"] = await self.recommend_collaborative(
                agent_id=agent_id,
                limit=limit
            )
        
        return {
            "agent_id": agent_id,
            "query": query,
            "strategies": list(results.keys()),
            "recommendations": results
        }


# Global instance
recommendation_engine = RecommendationEngine()


def get_recommendation_engine() -> RecommendationEngine:
    """Get the recommendation engine instance"""
    return recommendation_engine
