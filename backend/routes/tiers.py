"""
Subscription Tiers routes
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone, timedelta
import uuid

from database import db
from config import SUBSCRIPTION_TIERS
from routes.auth import require_auth
from utils.tiers import get_agent_subscription, get_tier_config

router = APIRouter(prefix="/tiers", tags=["Subscription Tiers"])


@router.get("/config")
async def get_tier_configuration():
    """Get all available subscription tiers and their limits"""
    tiers_info = []
    for tier_name, tier in SUBSCRIPTION_TIERS.items():
        tiers_info.append({
            "tier_name": tier_name,
            "display_name": tier["display_name"],
            "daily_call_limit": tier["daily_call_limit"],
            "daily_spend_cap": tier["daily_spend_cap"],
            "monthly_price": tier.get("monthly_price", 0),
            "features": tier.get("features", [])
        })
    
    return {
        "tiers": tiers_info,
        "note": "Tier upgrades require payment integration (not yet available)"
    }


@router.get("/agent/{agent_id}")
async def get_agent_tier(agent_id: str):
    """Get an agent's current subscription tier and usage"""
    subscription = await get_agent_subscription(agent_id)
    tier = await get_tier_config(subscription["tier_name"])
    
    return {
        "agent_id": agent_id,
        "tier": {
            "name": subscription["tier_name"],
            "display_name": tier["display_name"],
            "daily_call_limit": tier["daily_call_limit"],
            "daily_spend_cap": tier["daily_spend_cap"]
        },
        "usage": {
            "daily_calls_used": subscription["daily_calls_used"],
            "daily_calls_remaining": tier["daily_call_limit"] - subscription["daily_calls_used"],
            "daily_spend_used": subscription["daily_spend_used"],
            "daily_spend_remaining": tier["daily_spend_cap"] - subscription["daily_spend_used"],
            "reset_at": subscription["daily_reset_at"]
        }
    }


@router.post("/agent/{agent_id}/upgrade")
async def request_tier_upgrade(agent_id: str, request: Request):
    """Request a tier upgrade (simulated - no actual payment)"""
    body = await request.json()
    new_tier = body.get("tier")
    
    if new_tier not in SUBSCRIPTION_TIERS:
        raise HTTPException(status_code=400, detail=f"Invalid tier. Available: {list(SUBSCRIPTION_TIERS.keys())}")
    
    subscription = await get_agent_subscription(agent_id)
    current_tier_index = list(SUBSCRIPTION_TIERS.keys()).index(subscription["tier_name"])
    new_tier_index = list(SUBSCRIPTION_TIERS.keys()).index(new_tier)
    
    if new_tier_index <= current_tier_index:
        raise HTTPException(status_code=400, detail="Can only upgrade to a higher tier")
    
    tier_config = SUBSCRIPTION_TIERS[new_tier]
    
    now = datetime.now(timezone.utc)
    await db.agent_subscriptions.update_one(
        {"agent_id": agent_id},
        {
            "$set": {
                "tier_name": new_tier,
                "upgraded_at": now.isoformat(),
                "daily_calls_used": 0,
                "daily_spend_used": 0,
                "daily_reset_at": (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
            }
        }
    )
    
    return {
        "success": True,
        "agent_id": agent_id,
        "new_tier": new_tier,
        "display_name": tier_config["display_name"],
        "new_limits": {
            "daily_calls": tier_config["daily_call_limit"],
            "daily_spend_cap": tier_config["daily_spend_cap"]
        },
        "message": f"Upgraded to {tier_config['display_name']}! Limits have been reset."
    }


@router.get("/admin/subscriptions")
async def list_all_subscriptions(request: Request, limit: int = 100):
    """List all agent subscriptions (admin only)"""
    user = await require_auth(request)
    
    subscriptions = await db.agent_subscriptions.find(
        {},
        {"_id": 0}
    ).limit(limit).to_list(limit)
    
    tier_counts = {}
    for sub in subscriptions:
        tier = sub.get("tier_name", "sandbox")
        tier_counts[tier] = tier_counts.get(tier, 0) + 1
    
    return {
        "subscriptions": subscriptions,
        "total": len(subscriptions),
        "by_tier": tier_counts
    }
