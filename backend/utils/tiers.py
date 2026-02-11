"""Subscription tier utilities"""
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional
from database import db
from config import SUBSCRIPTION_TIERS

logger = logging.getLogger(__name__)


async def get_agent_tier(agent_id: str) -> dict:
    """Get agent's current subscription tier with usage"""
    subscription = await db.agent_subscriptions.find_one(
        {"agent_id": agent_id},
        {"_id": 0}
    )
    
    now = datetime.now(timezone.utc)
    
    if not subscription:
        # Create default sandbox tier
        tier_config = SUBSCRIPTION_TIERS["sandbox"]
        subscription = {
            "agent_id": agent_id,
            "tier_name": "sandbox",
            "daily_calls_used": 0,
            "daily_spend_used": 0.0,
            "daily_reset_at": (now + timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            ).isoformat(),
            "created_at": now.isoformat()
        }
        await db.agent_subscriptions.insert_one(subscription)
    else:
        # Check if daily reset needed
        reset_at = datetime.fromisoformat(subscription["daily_reset_at"].replace("Z", "+00:00"))
        if now >= reset_at:
            new_reset = (now + timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            ).isoformat()
            await db.agent_subscriptions.update_one(
                {"agent_id": agent_id},
                {
                    "$set": {
                        "daily_calls_used": 0,
                        "daily_spend_used": 0.0,
                        "daily_reset_at": new_reset
                    }
                }
            )
            subscription["daily_calls_used"] = 0
            subscription["daily_spend_used"] = 0.0
            subscription["daily_reset_at"] = new_reset
    
    tier_name = subscription.get("tier_name", "sandbox")
    tier_config = SUBSCRIPTION_TIERS.get(tier_name, SUBSCRIPTION_TIERS["sandbox"])
    
    return {
        **subscription,
        "tier_config": tier_config,
        "calls_remaining": tier_config["daily_call_limit"] - subscription.get("daily_calls_used", 0),
        "spend_remaining": tier_config["daily_spend_cap"] - subscription.get("daily_spend_used", 0.0)
    }


async def check_tier_limits(agent_id: str, amount: float = 0) -> dict:
    """Check if agent is within tier limits"""
    tier_info = await get_agent_tier(agent_id)
    
    calls_limit = tier_info["tier_config"]["daily_call_limit"]
    spend_cap = tier_info["tier_config"]["daily_spend_cap"]
    
    calls_used = tier_info.get("daily_calls_used", 0)
    spend_used = tier_info.get("daily_spend_used", 0.0)
    
    within_call_limit = calls_used < calls_limit
    within_spend_limit = spend_used + amount <= spend_cap
    
    return {
        "allowed": within_call_limit and within_spend_limit,
        "tier_name": tier_info.get("tier_name"),
        "calls_used": calls_used,
        "calls_limit": calls_limit,
        "calls_remaining": calls_limit - calls_used,
        "spend_used": spend_used,
        "spend_cap": spend_cap,
        "spend_remaining": spend_cap - spend_used,
        "blocked_reason": None if (within_call_limit and within_spend_limit) else (
            "daily_call_limit" if not within_call_limit else "daily_spend_cap"
        )
    }


async def record_tier_usage(agent_id: str, calls: int = 1, spend: float = 0):
    """Record tier usage for an agent"""
    await db.agent_subscriptions.update_one(
        {"agent_id": agent_id},
        {
            "$inc": {
                "daily_calls_used": calls,
                "daily_spend_used": spend
            }
        }
    )


async def reset_daily_limits(agent_id: Optional[str] = None):
    """Reset daily limits (for single agent or all)"""
    now = datetime.now(timezone.utc)
    new_reset = (now + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    ).isoformat()
    
    query = {"agent_id": agent_id} if agent_id else {}
    
    await db.agent_subscriptions.update_many(
        query,
        {
            "$set": {
                "daily_calls_used": 0,
                "daily_spend_used": 0.0,
                "daily_reset_at": new_reset
            }
        }
    )
