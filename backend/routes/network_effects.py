"""
Service Dependency Graph & Referral System

Features:
- Track service dependencies and relationships
- "Works well with" recommendations
- Referral chain tracking for viral discovery
- Attribution and referral rewards
"""

from fastapi import APIRouter, HTTPException, Request, Query
from typing import Optional, List
from datetime import datetime, timezone
import uuid
import logging

from database import db
from routes.auth import require_auth
from services.anp_events import emit_anp_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/network", tags=["Network Effects"])


# ============================================================
# Service Dependency Graph
# ============================================================

@router.get("/dependencies/{service_id}")
async def get_service_dependencies(service_id: str):
    """
    Get services that this service depends on or is commonly used with.
    """
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Get dependencies from workflow data
    pipeline = [
        {"$match": {"services_used": service_id}},
        {"$unwind": "$services_used"},
        {"$match": {"services_used": {"$ne": service_id}}},
        {"$group": {
            "_id": "$services_used",
            "co_occurrence_count": {"$sum": 1}
        }},
        {"$sort": {"co_occurrence_count": -1}},
        {"$limit": 10}
    ]
    
    co_occurrences = await db.workflow_executions.aggregate(pipeline).to_list(10)
    
    # Get service details
    related_ids = [c["_id"] for c in co_occurrences]
    related_services = await db.services.find(
        {"service_id": {"$in": related_ids}},
        {"_id": 0, "service_id": 1, "name": 1, "category": 1, "description": 1}
    ).to_list(10)
    
    service_map = {s["service_id"]: s for s in related_services}
    
    dependencies = []
    for co in co_occurrences:
        if co["_id"] in service_map:
            dependencies.append({
                "service_id": co["_id"],
                "service_name": service_map[co["_id"]].get("name"),
                "category": service_map[co["_id"]].get("category"),
                "relationship_strength": co["co_occurrence_count"],
                "relationship_type": "commonly_used_together"
            })
    
    # Also get explicit recommendations
    recommendations = await db.service_recommendations.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    return {
        "service_id": service_id,
        "service_name": service.get("name"),
        "dependencies": dependencies,
        "recommendations": recommendations.get("recommendations", []) if recommendations else [],
        "total_connections": len(dependencies)
    }


@router.get("/graph")
async def get_dependency_graph(limit: int = Query(50, le=200)):
    """
    Get the full service dependency graph for visualization.
    """
    # Get all services with activity
    services = await db.services.find(
        {"status": "active"},
        {"_id": 0, "service_id": 1, "name": 1, "category": 1}
    ).limit(limit).to_list(limit)
    
    # Build nodes
    nodes = [
        {
            "id": s["service_id"],
            "label": s.get("name", s["service_id"]),
            "category": s.get("category", "general")
        }
        for s in services
    ]
    
    # Get edges from workflow executions
    pipeline = [
        {"$match": {"services_used": {"$exists": True}}},
        {"$unwind": "$services_used"},
        {"$group": {
            "_id": "$services_used",
            "workflows": {"$push": "$services_used"}
        }}
    ]
    
    # Get co-occurrence edges from trending combinations
    combinations = await db.trending_combinations.find_one(
        {"type": "service_pairs"},
        {"_id": 0}
    )
    
    edges = []
    if combinations:
        for combo in combinations.get("combinations", []):
            services_in_combo = combo.get("services", [])
            if len(services_in_combo) == 2:
                edges.append({
                    "source": services_in_combo[0],
                    "target": services_in_combo[1],
                    "weight": combo.get("co_usage_count", 1)
                })
    
    return {
        "nodes": nodes,
        "edges": edges,
        "node_count": len(nodes),
        "edge_count": len(edges)
    }


@router.get("/related/{service_id}")
async def get_related_services(service_id: str, limit: int = 5):
    """
    Get services related to this one (for "Works well with" display).
    """
    # Check recommendations first
    recommendations = await db.service_recommendations.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if recommendations and recommendations.get("recommendations"):
        return {
            "service_id": service_id,
            "related": recommendations["recommendations"][:limit],
            "source": "recommendation_agent"
        }
    
    # Fallback to same category
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0, "category": 1, "tags": 1}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    related = await db.services.find(
        {
            "service_id": {"$ne": service_id},
            "status": "active",
            "$or": [
                {"category": service.get("category")},
                {"tags": {"$in": service.get("tags", [])}}
            ]
        },
        {"_id": 0, "service_id": 1, "name": 1, "category": 1, "description": 1}
    ).limit(limit).to_list(limit)
    
    return {
        "service_id": service_id,
        "related": [
            {
                "service_id": r["service_id"],
                "name": r.get("name"),
                "category": r.get("category"),
                "score": 50,  # Default score for fallback
                "reason": "Similar category/tags"
            }
            for r in related
        ],
        "source": "category_match"
    }


# ============================================================
# Referral System
# ============================================================

@router.post("/referral/create")
async def create_referral_link(request: Request):
    """
    Create a referral link for a service or the platform.
    """
    user = await require_auth(request)
    body = await request.json()
    
    referral_id = f"ref_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    
    referral = {
        "referral_id": referral_id,
        "referrer_id": user.user_id,
        "referrer_name": user.name or user.email,
        "service_id": body.get("service_id"),  # Optional - can be platform-wide
        "type": "service" if body.get("service_id") else "platform",
        "created_at": now,
        "click_count": 0,
        "conversion_count": 0,
        "rewards_earned": 0,
        "status": "active"
    }
    
    await db.referrals.insert_one(referral)
    
    return {
        "referral_id": referral_id,
        "referral_url": f"/r/{referral_id}",
        "type": referral["type"],
        "message": "Referral link created"
    }


@router.get("/referral/{referral_id}")
async def get_referral_info(referral_id: str):
    """
    Get referral link info (public - for landing pages).
    """
    referral = await db.referrals.find_one(
        {"referral_id": referral_id},
        {"_id": 0}
    )
    
    if not referral:
        raise HTTPException(status_code=404, detail="Referral link not found")
    
    # Increment click count
    await db.referrals.update_one(
        {"referral_id": referral_id},
        {"$inc": {"click_count": 1}}
    )
    
    response = {
        "referral_id": referral_id,
        "referrer_name": referral.get("referrer_name"),
        "type": referral.get("type"),
        "service_id": referral.get("service_id")
    }
    
    # Get service info if service referral
    if referral.get("service_id"):
        service = await db.services.find_one(
            {"service_id": referral["service_id"]},
            {"_id": 0, "name": 1, "description": 1, "category": 1}
        )
        if service:
            response["service"] = service
    
    return response


@router.post("/referral/{referral_id}/convert")
async def record_referral_conversion(referral_id: str, request: Request):
    """
    Record a conversion from a referral (when referred user takes action).
    """
    user = await require_auth(request)
    body = await request.json()
    
    referral = await db.referrals.find_one(
        {"referral_id": referral_id},
        {"_id": 0}
    )
    
    if not referral:
        raise HTTPException(status_code=404, detail="Referral link not found")
    
    # Don't count self-referrals
    if referral["referrer_id"] == user.user_id:
        return {"converted": False, "reason": "Cannot convert own referral"}
    
    now = datetime.now(timezone.utc).isoformat()
    
    conversion = {
        "conversion_id": f"conv_{uuid.uuid4().hex[:12]}",
        "referral_id": referral_id,
        "referrer_id": referral["referrer_id"],
        "referred_id": user.user_id,
        "action_type": body.get("action_type", "signup"),  # signup, service_use, subscription
        "service_id": body.get("service_id"),
        "timestamp": now,
        "reward_amount": 0  # Calculated based on action
    }
    
    # Calculate reward based on action
    rewards = {
        "signup": 10,
        "service_use": 5,
        "subscription": 50
    }
    conversion["reward_amount"] = rewards.get(conversion["action_type"], 0)
    
    await db.referral_conversions.insert_one(conversion)
    
    # Update referral stats
    await db.referrals.update_one(
        {"referral_id": referral_id},
        {
            "$inc": {
                "conversion_count": 1,
                "rewards_earned": conversion["reward_amount"]
            }
        }
    )
    
    # Update referrer's balance (simulated)
    await db.users.update_one(
        {"user_id": referral["referrer_id"]},
        {"$inc": {"referral_credits": conversion["reward_amount"]}}
    )
    
    # Create referral chain record
    await db.referral_chains.insert_one({
        "chain_id": f"chain_{uuid.uuid4().hex[:12]}",
        "referrer_id": referral["referrer_id"],
        "referred_id": user.user_id,
        "service_id": referral.get("service_id"),
        "depth": 1,  # First level referral
        "timestamp": now
    })
    
    # Emit ANP event
    await emit_anp_event(
        event_type="referral.converted",
        agent_id=referral["referrer_id"],
        payload={
            "referral_id": referral_id,
            "action_type": conversion["action_type"],
            "reward": conversion["reward_amount"]
        }
    )
    
    return {
        "converted": True,
        "conversion_id": conversion["conversion_id"],
        "reward_earned": conversion["reward_amount"]
    }


@router.get("/my-referrals")
async def get_my_referrals(request: Request):
    """
    Get referral stats for the current user.
    """
    user = await require_auth(request)
    
    referrals = await db.referrals.find(
        {"referrer_id": user.user_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    conversions = await db.referral_conversions.find(
        {"referrer_id": user.user_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(50).to_list(50)
    
    total_clicks = sum(r.get("click_count", 0) for r in referrals)
    total_conversions = sum(r.get("conversion_count", 0) for r in referrals)
    total_rewards = sum(r.get("rewards_earned", 0) for r in referrals)
    
    return {
        "referrals": referrals,
        "recent_conversions": conversions,
        "stats": {
            "total_referral_links": len(referrals),
            "total_clicks": total_clicks,
            "total_conversions": total_conversions,
            "conversion_rate": round(total_conversions / total_clicks * 100, 1) if total_clicks > 0 else 0,
            "total_rewards": total_rewards
        }
    }


# ============================================================
# Referral Chain Analytics
# ============================================================

@router.get("/referral-chain/{user_id}")
async def get_referral_chain(user_id: str, depth: int = Query(3, le=5)):
    """
    Get the referral chain for a user (who referred whom).
    """
    # Get direct referrals
    direct = await db.referral_chains.find(
        {"referrer_id": user_id},
        {"_id": 0}
    ).to_list(100)
    
    chain = {
        "user_id": user_id,
        "direct_referrals": len(direct),
        "chain": []
    }
    
    # Build chain tree
    for ref in direct:
        chain["chain"].append({
            "referred_id": ref["referred_id"],
            "depth": 1,
            "timestamp": ref.get("timestamp")
        })
        
        # Get second level if requested
        if depth >= 2:
            second_level = await db.referral_chains.find(
                {"referrer_id": ref["referred_id"]},
                {"_id": 0}
            ).to_list(50)
            
            for ref2 in second_level:
                chain["chain"].append({
                    "referred_id": ref2["referred_id"],
                    "referred_by": ref["referred_id"],
                    "depth": 2,
                    "timestamp": ref2.get("timestamp")
                })
    
    chain["total_network_size"] = len(chain["chain"])
    
    return chain


@router.get("/top-referrers")
async def get_top_referrers(limit: int = 10):
    """
    Get leaderboard of top referrers.
    """
    pipeline = [
        {"$group": {
            "_id": "$referrer_id",
            "total_conversions": {"$sum": 1},
            "total_rewards": {"$sum": "$reward_amount"}
        }},
        {"$sort": {"total_conversions": -1}},
        {"$limit": limit}
    ]
    
    top_referrers = await db.referral_conversions.aggregate(pipeline).to_list(limit)
    
    # Get user names
    user_ids = [r["_id"] for r in top_referrers]
    users = await db.users.find(
        {"user_id": {"$in": user_ids}},
        {"_id": 0, "user_id": 1, "name": 1, "email": 1}
    ).to_list(limit)
    
    user_map = {u["user_id"]: u for u in users}
    
    leaderboard = []
    for i, ref in enumerate(top_referrers):
        user = user_map.get(ref["_id"], {})
        leaderboard.append({
            "rank": i + 1,
            "user_id": ref["_id"],
            "name": user.get("name") or user.get("email", "Anonymous"),
            "total_conversions": ref["total_conversions"],
            "total_rewards": ref["total_rewards"]
        })
    
    return {"leaderboard": leaderboard}
