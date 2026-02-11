"""
Trending and Discovery routes
"""
from fastapi import APIRouter, HTTPException
from typing import Optional
from datetime import datetime, timezone, timedelta
import logging

from database import db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/trending", tags=["Trending & Discovery"])


def calculate_trending_score(service: dict, now: datetime) -> float:
    """
    Calculate a trending score based on weighted metrics:
    - API request volume (40%)
    - Revenue generated (25%)
    - Sandbox-to-paid conversions (20%)
    - Recency of activity (15%)
    """
    total_requests = service.get("total_requests", 0)
    total_revenue = service.get("total_revenue", 0)
    sandbox_conversions = service.get("sandbox_conversion_count", 0)
    
    last_activity = service.get("last_activity_at")
    recency_score = 0
    if last_activity:
        try:
            if isinstance(last_activity, str):
                last_activity = datetime.fromisoformat(last_activity.replace('Z', '+00:00'))
            if last_activity.tzinfo is None:
                last_activity = last_activity.replace(tzinfo=timezone.utc)
            hours_since = (now - last_activity).total_seconds() / 3600
            recency_score = max(0, 100 - (hours_since * 2))
        except:
            recency_score = 0
    
    request_score = min(100, total_requests / 10)
    revenue_score = min(100, total_revenue / 50)
    conversion_score = min(100, sandbox_conversions * 20)
    
    final_score = (
        request_score * 0.40 +
        revenue_score * 0.25 +
        conversion_score * 0.20 +
        recency_score * 0.15
    )
    
    return round(final_score, 2)


@router.get("/")
async def get_trending_services(limit: int = 20, category: Optional[str] = None):
    """Get trending services based on weighted algorithm"""
    query = {"status": "active"}
    if category:
        query["category"] = category
    
    services = await db.services.find(query, {"_id": 0}).to_list(500)
    
    now = datetime.now(timezone.utc)
    
    scored_services = []
    for service in services:
        score = calculate_trending_score(service, now)
        scored_services.append({
            "service_id": service["service_id"],
            "name": service["name"],
            "description": service.get("description", "")[:200],
            "category": service.get("category"),
            "price_per_request": service.get("price_per_request", 0),
            "provider_name": service.get("provider_name"),
            "total_requests": service.get("total_requests", 0),
            "total_revenue": round(service.get("total_revenue", 0), 2),
            "sandbox_enabled": service.get("sandbox_enabled", False),
            "sandbox_conversions": service.get("sandbox_conversion_count", 0),
            "registered_by_agent": service.get("registered_by_agent", False),
            "trending_score": score,
            "protocols": {
                "mcp": service.get("mcp_compatible", False),
                "acp": service.get("acp_enabled", False),
                "a2a": service.get("a2a_enabled", False),
                "anp": service.get("anp_enabled", False),
                "aitp": service.get("aitp_enabled", False),
                "agents_json": service.get("agents_json_enabled", False)
            }
        })
    
    scored_services.sort(key=lambda x: x["trending_score"], reverse=True)
    
    return {
        "trending": scored_services[:limit],
        "total": len(scored_services),
        "algorithm": "weighted_score_v1",
        "weights": {
            "request_volume": 0.40,
            "revenue": 0.25,
            "sandbox_conversions": 0.20,
            "recency": 0.15
        }
    }


@router.get("/hot-sandbox")
async def get_hot_sandbox_services(limit: int = 10):
    """Get services with the most sandbox activity (good for discovery)"""
    services = await db.services.find(
        {"status": "active", "sandbox_enabled": True},
        {"_id": 0}
    ).sort("sandbox_total_uses", -1).limit(limit * 2).to_list(limit * 2)
    
    result = []
    for service in services:
        sandbox_uses = service.get("sandbox_total_uses", 0)
        conversion_count = service.get("sandbox_conversion_count", 0)
        conversion_rate = (conversion_count / sandbox_uses * 100) if sandbox_uses > 0 else 0
        
        result.append({
            "service_id": service["service_id"],
            "name": service["name"],
            "description": service.get("description", "")[:150],
            "category": service.get("category"),
            "sandbox_uses": sandbox_uses,
            "sandbox_conversions": conversion_count,
            "conversion_rate": round(conversion_rate, 1),
            "price_per_request": service.get("price_per_request", 0),
            "sandbox_call_limit": service.get("sandbox_call_limit", 10),
            "registered_by_agent": service.get("registered_by_agent", False),
            "sandbox_only": service.get("sandbox_only", False)
        })
    
    return {
        "hot_sandbox": result[:limit],
        "total": len(result)
    }


@router.get("/rising")
async def get_rising_services(hours: int = 24, limit: int = 10):
    """Get services with the fastest growth in the past N hours"""
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    
    pipeline = [
        {"$match": {"created_at": {"$gte": cutoff}}},
        {
            "$group": {
                "_id": "$service_id",
                "recent_calls": {"$sum": 1},
                "recent_revenue": {"$sum": "$amount"}
            }
        },
        {"$sort": {"recent_calls": -1}},
        {"$limit": limit * 2}
    ]
    
    recent_activity = await db.transactions.aggregate(pipeline).to_list(limit * 2)
    
    result = []
    for activity in recent_activity:
        service = await db.services.find_one(
            {"service_id": activity["_id"]},
            {"_id": 0}
        )
        if service and service.get("status") == "active":
            total_requests = service.get("total_requests", 0)
            recent_calls = activity.get("recent_calls", 0)
            growth_rate = (recent_calls / total_requests * 100) if total_requests > 0 else 100
            
            result.append({
                "service_id": service["service_id"],
                "name": service["name"],
                "description": service.get("description", "")[:150],
                "category": service.get("category"),
                "recent_calls": recent_calls,
                "recent_revenue": round(activity.get("recent_revenue", 0), 2),
                "total_requests": total_requests,
                "growth_rate": round(growth_rate, 1),
                "price_per_request": service.get("price_per_request", 0),
                "registered_by_agent": service.get("registered_by_agent", False)
            })
    
    result.sort(key=lambda x: x["growth_rate"], reverse=True)
    
    return {
        "rising": result[:limit],
        "period_hours": hours,
        "total": len(result)
    }


@router.get("/categories")
async def get_categories_with_counts():
    """Get all categories with service counts"""
    pipeline = [
        {"$match": {"status": "active"}},
        {
            "$group": {
                "_id": "$category",
                "count": {"$sum": 1},
                "total_requests": {"$sum": "$total_requests"},
                "total_revenue": {"$sum": "$total_revenue"}
            }
        },
        {"$sort": {"count": -1}}
    ]
    
    categories = await db.services.aggregate(pipeline).to_list(50)
    
    return {
        "categories": [
            {
                "name": cat["_id"] or "uncategorized",
                "service_count": cat["count"],
                "total_requests": cat.get("total_requests", 0),
                "total_revenue": round(cat.get("total_revenue", 0), 2)
            }
            for cat in categories
        ]
    }


@router.get("/free")
async def get_free_services(limit: int = 20):
    """Get free services (price = 0)"""
    services = await db.services.find(
        {"status": "active", "price_per_request": 0},
        {"_id": 0}
    ).limit(limit).to_list(limit)
    
    return {
        "free_services": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s.get("description", "")[:150],
                "category": s.get("category"),
                "total_requests": s.get("total_requests", 0),
                "provider_name": s.get("provider_name"),
                "registered_by_agent": s.get("registered_by_agent", False),
                "sandbox_only": s.get("sandbox_only", False)
            }
            for s in services
        ],
        "total": len(services)
    }
