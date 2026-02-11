"""
Subscription tier utility functions
"""
from datetime import datetime, timezone, timedelta
import logging

from database import db
from config import SUBSCRIPTION_TIERS

logger = logging.getLogger(__name__)


async def get_tier_config(tier_name: str) -> dict:
    """Get configuration for a subscription tier"""
    if tier_name in SUBSCRIPTION_TIERS:
        return SUBSCRIPTION_TIERS[tier_name]
    return SUBSCRIPTION_TIERS["sandbox"]


async def get_agent_subscription(agent_id: str) -> dict:
    """Get an agent's subscription details"""
    subscription = await db.agent_subscriptions.find_one(
        {"agent_id": agent_id},
        {"_id": 0}
    )
    
    if subscription:
        # Check if daily reset is needed
        reset_at = subscription.get("daily_reset_at")
        if reset_at:
            if isinstance(reset_at, str):
                reset_at = datetime.fromisoformat(reset_at.replace('Z', '+00:00'))
            if reset_at.tzinfo is None:
                reset_at = reset_at.replace(tzinfo=timezone.utc)
            
            if datetime.now(timezone.utc) >= reset_at:
                # Reset daily counters
                new_reset = (datetime.now(timezone.utc) + timedelta(days=1)).replace(
                    hour=0, minute=0, second=0, microsecond=0
                )
                await db.agent_subscriptions.update_one(
                    {"agent_id": agent_id},
                    {
                        "$set": {
                            "daily_calls_used": 0,
                            "daily_spend_used": 0,
                            "daily_reset_at": new_reset.isoformat()
                        }
                    }
                )
                subscription["daily_calls_used"] = 0
                subscription["daily_spend_used"] = 0
                subscription["daily_reset_at"] = new_reset.isoformat()
        
        return subscription
    
    # Create default subscription
    now = datetime.now(timezone.utc)
    default_subscription = {
        "agent_id": agent_id,
        "tier_name": "sandbox",
        "daily_calls_used": 0,
        "daily_spend_used": 0.0,
        "daily_reset_at": (now + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        ).isoformat(),
        "created_at": now.isoformat()
    }
    await db.agent_subscriptions.insert_one(default_subscription)
    
    return default_subscription


async def check_tier_limits(agent_id: str, request_cost: float) -> tuple:
    """Check if an agent can make a request based on tier limits"""
    subscription = await get_agent_subscription(agent_id)
    tier = await get_tier_config(subscription["tier_name"])
    
    daily_calls_used = subscription.get("daily_calls_used", 0)
    daily_spend_used = subscription.get("daily_spend_used", 0)
    
    # Check daily call limit
    if daily_calls_used >= tier["daily_call_limit"]:
        return False, {
            "exceeded": "daily_calls",
            "message": f"Daily call limit reached ({tier['daily_call_limit']} calls). Upgrade for more.",
            "daily_calls_used": daily_calls_used,
            "daily_call_limit": tier["daily_call_limit"],
            "tier_display_name": tier["display_name"]
        }
    
    # Check daily spend cap
    if daily_spend_used + request_cost > tier["daily_spend_cap"]:
        return False, {
            "exceeded": "daily_spend",
            "message": f"Daily spend cap reached (${tier['daily_spend_cap']}). Upgrade for more.",
            "daily_spend_used": daily_spend_used,
            "daily_spend_cap": tier["daily_spend_cap"],
            "tier_display_name": tier["display_name"]
        }
    
    return True, {
        "allowed": True,
        "daily_calls_used": daily_calls_used,
        "daily_calls_remaining": tier["daily_call_limit"] - daily_calls_used,
        "daily_call_limit": tier["daily_call_limit"],
        "daily_spend_used": daily_spend_used,
        "daily_spend_remaining": tier["daily_spend_cap"] - daily_spend_used,
        "daily_spend_cap": tier["daily_spend_cap"],
        "tier_display_name": tier["display_name"]
    }


async def record_tier_usage(agent_id: str, calls: int = 1, spend: float = 0):
    """Record usage against tier limits"""
    await db.agent_subscriptions.update_one(
        {"agent_id": agent_id},
        {
            "$inc": {
                "daily_calls_used": calls,
                "daily_spend_used": spend
            }
        }
    )
