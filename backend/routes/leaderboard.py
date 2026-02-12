"""
Leaderboard API routes

Provides competitive leaderboards for:
- Top services by performance
- Top services by agent usage
- Category rankings
- Trending combinations
- Service recommendations
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from datetime import datetime, timezone
import logging

from database import db
from agents.scheduler import agent_scheduler

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/leaderboard", tags=["Leaderboard"])


# ============================================================
# Global Performance Leaderboard
# ============================================================

@router.get("/performance")
async def get_performance_leaderboard(limit: int = Query(20, le=100)):
    """
    Get global performance leaderboard.
    Rankings based on composite score (reliability + latency + cost efficiency).
    """
    doc = await db.global_leaderboard.find_one(
        {"type": "performance"},
        {"_id": 0}
    )
    
    if doc:
        return {
            "leaderboard": doc.get("leaderboard", [])[:limit],
            "total_services": doc.get("total_services", 0),
            "updated_at": doc.get("updated_at"),
            "ranking_factors": {
                "reliability": "40%",
                "latency": "30%",
                "cost_efficiency": "30%"
            }
        }
    
    return {"leaderboard": [], "total_services": 0}


@router.get("/usage")
async def get_usage_leaderboard(limit: int = Query(20, le=100)):
    """
    Get leaderboard by agent usage (most popular services).
    """
    # Aggregate usage data
    services = await db.services.find(
        {"status": "active"},
        {"_id": 0}
    ).sort([
        ("total_requests", -1),
        ("a2a_called_by_count", -1),
        ("workflow_call_count", -1)
    ]).limit(limit).to_list(limit)
    
    leaderboard = []
    for i, service in enumerate(services):
        leaderboard.append({
            "rank": i + 1,
            "service_id": service["service_id"],
            "service_name": service.get("name"),
            "category": service.get("category"),
            "metrics": {
                "total_requests": service.get("total_requests", 0),
                "a2a_calls": service.get("a2a_called_by_count", 0),
                "workflow_uses": service.get("workflow_call_count", 0),
                "sandbox_conversions": service.get("sandbox_conversion_count", 0)
            }
        })
    
    return {
        "leaderboard": leaderboard,
        "total_services": len(leaderboard),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/reliability")
async def get_reliability_leaderboard(limit: int = Query(20, le=100)):
    """
    Get leaderboard by service reliability (health check success rate).
    """
    services = await db.services.find(
        {
            "status": "active",
            "acp_ping_count": {"$gt": 0}
        },
        {"_id": 0}
    ).to_list(500)
    
    # Calculate reliability scores
    scored_services = []
    for service in services:
        ping_count = service.get("acp_ping_count", 0)
        success_count = service.get("acp_success_count", 0)
        
        if ping_count > 0:
            reliability = (success_count / ping_count) * 100
            scored_services.append({
                "service_id": service["service_id"],
                "service_name": service.get("name"),
                "category": service.get("category"),
                "reliability_score": round(reliability, 1),
                "total_checks": ping_count,
                "successful_checks": success_count,
                "last_check": service.get("last_health_check")
            })
    
    # Sort by reliability
    scored_services.sort(key=lambda x: x["reliability_score"], reverse=True)
    
    # Add ranks
    for i, service in enumerate(scored_services[:limit]):
        service["rank"] = i + 1
    
    return {
        "leaderboard": scored_services[:limit],
        "total_services": len(scored_services),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/growth")
async def get_growth_leaderboard(limit: int = Query(20, le=100)):
    """
    Get leaderboard by growth rate (fastest growing services).
    """
    services = await db.services.find(
        {"status": "active"},
        {"_id": 0}
    ).sort("growth_rate", -1).limit(limit).to_list(limit)
    
    leaderboard = []
    for i, service in enumerate(services):
        leaderboard.append({
            "rank": i + 1,
            "service_id": service["service_id"],
            "service_name": service.get("name"),
            "category": service.get("category"),
            "growth_rate": service.get("growth_rate", 0),
            "recent_requests": service.get("recent_requests", 0),
            "trending_score": service.get("trending_score", 0)
        })
    
    return {
        "leaderboard": leaderboard,
        "total_services": len(leaderboard),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }


# ============================================================
# Category Rankings
# ============================================================

@router.get("/category/{category}")
async def get_category_ranking(category: str):
    """
    Get performance ranking for a specific category.
    """
    ranking = await db.category_rankings.find_one(
        {"category": category},
        {"_id": 0}
    )
    
    if not ranking:
        raise HTTPException(status_code=404, detail=f"No ranking found for category: {category}")
    
    return ranking


@router.get("/categories")
async def list_category_rankings():
    """
    List all categories with their top performers.
    """
    rankings = await db.category_rankings.find(
        {},
        {"_id": 0, "category": 1, "rankings": {"$slice": 3}, "total_services": 1, "updated_at": 1}
    ).to_list(100)
    
    return {
        "categories": rankings,
        "total_categories": len(rankings)
    }


# ============================================================
# Recommendations
# ============================================================

@router.get("/recommendations/{service_id}")
async def get_service_recommendations(service_id: str):
    """
    Get recommended services for a specific service.
    """
    recommendations = await db.service_recommendations.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not recommendations:
        # Try to generate on-demand
        return {
            "service_id": service_id,
            "recommendations": [],
            "message": "No recommendations yet. Check back after the Recommendation Agent runs."
        }
    
    return recommendations


@router.get("/combinations/trending")
async def get_trending_combinations(limit: int = Query(10, le=50)):
    """
    Get trending service combinations (frequently used together).
    """
    doc = await db.trending_combinations.find_one(
        {"type": "service_pairs"},
        {"_id": 0}
    )
    
    if doc:
        combinations = doc.get("combinations", [])[:limit]
        
        # Enrich with service names
        enriched = []
        for combo in combinations:
            service_ids = combo.get("services", [])
            services = await db.services.find(
                {"service_id": {"$in": service_ids}},
                {"_id": 0, "service_id": 1, "name": 1, "category": 1}
            ).to_list(2)
            
            service_map = {s["service_id"]: s for s in services}
            
            enriched.append({
                "services": [
                    {
                        "service_id": sid,
                        "name": service_map.get(sid, {}).get("name", "Unknown"),
                        "category": service_map.get(sid, {}).get("category")
                    }
                    for sid in service_ids
                ],
                "co_usage_count": combo.get("co_usage_count", 0)
            })
        
        return {
            "combinations": enriched,
            "updated_at": doc.get("updated_at")
        }
    
    return {"combinations": [], "updated_at": None}


# ============================================================
# Benchmarks
# ============================================================

@router.get("/benchmark/{service_id}")
async def get_service_benchmark(service_id: str):
    """
    Get benchmark data for a specific service.
    """
    benchmark = await db.service_benchmarks.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not benchmark:
        raise HTTPException(status_code=404, detail="No benchmark data found for this service")
    
    return benchmark


@router.get("/compare")
async def compare_services(service_ids: str = Query(..., description="Comma-separated service IDs")):
    """
    Compare multiple services side by side.
    """
    ids = [s.strip() for s in service_ids.split(",")]
    
    if len(ids) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 service IDs to compare")
    
    if len(ids) > 5:
        raise HTTPException(status_code=400, detail="Maximum 5 services can be compared at once")
    
    benchmarks = await db.service_benchmarks.find(
        {"service_id": {"$in": ids}},
        {"_id": 0}
    ).to_list(5)
    
    # Sort by composite score
    benchmarks.sort(key=lambda x: x.get("metrics", {}).get("cost_efficiency_score", 0), reverse=True)
    
    return {
        "services_compared": len(benchmarks),
        "comparisons": benchmarks,
        "winner": benchmarks[0]["service_id"] if benchmarks else None,
        "winner_name": benchmarks[0].get("service_name") if benchmarks else None
    }


# ============================================================
# Documentation & Onboarding
# ============================================================

@router.get("/documentation/{service_id}")
async def get_service_documentation(service_id: str):
    """
    Get auto-generated documentation for a service.
    """
    doc = await db.service_documentation.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not doc:
        raise HTTPException(status_code=404, detail="No documentation found for this service")
    
    return doc


@router.get("/onboarding/{service_id}")
async def get_service_onboarding(service_id: str):
    """
    Get onboarding data (samples, tutorials) for a service.
    """
    onboarding = await db.service_onboarding.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not onboarding:
        raise HTTPException(status_code=404, detail="No onboarding data found for this service")
    
    return onboarding


# ============================================================
# Trigger Agents (Admin)
# ============================================================

@router.post("/trigger/benchmark")
async def trigger_benchmark_generation():
    """
    Trigger the benchmark agent to regenerate rankings.
    """
    result = await agent_scheduler.trigger_benchmark()
    return {"triggered": True, "result": result}


@router.post("/trigger/recommendations")
async def trigger_recommendation_generation():
    """
    Trigger the recommendation agent to regenerate recommendations.
    """
    result = await agent_scheduler.trigger_recommendation()
    return {"triggered": True, "result": result}


@router.post("/trigger/onboarding")
async def trigger_onboarding_generation():
    """
    Trigger the onboarding agent to process new services.
    """
    result = await agent_scheduler.trigger_onboarding()
    return {"triggered": True, "result": result}


@router.post("/trigger/documentation")
async def trigger_documentation_generation():
    """
    Trigger the documentation agent to generate docs.
    """
    result = await agent_scheduler.trigger_documentation()
    return {"triggered": True, "result": result}
