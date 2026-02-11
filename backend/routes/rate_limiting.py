"""
Rate Limiting and Abuse Protection
Phase 5: Governance and safety for agent autonomy
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone, timedelta
import logging

from database import db
from routes.auth import require_auth
from routes.agent_keys import verify_agent_key

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rate-limits", tags=["Rate Limiting"])


# Default rate limits by key scope
RATE_LIMITS_BY_SCOPE = {
    "sandbox": {
        "requests_per_minute": 30,
        "requests_per_hour": 300,
        "requests_per_day": 1000
    },
    "discovery": {
        "requests_per_minute": 60,
        "requests_per_hour": 1000,
        "requests_per_day": 10000
    },
    "execute": {
        "requests_per_minute": 100,
        "requests_per_hour": 2000,
        "requests_per_day": 20000
    },
    "full": {
        "requests_per_minute": 200,
        "requests_per_hour": 5000,
        "requests_per_day": 50000
    }
}


async def check_api_key_rate_limit(key_id: str, scope: str) -> tuple:
    """
    Check if an API key has exceeded its rate limits.
    
    Returns (allowed, rate_info)
    """
    now = datetime.now(timezone.utc)
    
    # Get custom limits or use defaults
    key = await db.agent_api_keys.find_one(
        {"key_id": key_id},
        {"_id": 0, "rate_limit": 1, "scopes": 1}
    )
    
    if not key:
        return False, {"error": "Key not found"}
    
    # Use custom limits if set, otherwise use scope defaults
    limits = key.get("rate_limit") or RATE_LIMITS_BY_SCOPE.get(
        "full" if "full" in key.get("scopes", []) else scope,
        RATE_LIMITS_BY_SCOPE["discovery"]
    )
    
    # Check minute limit
    minute_ago = (now - timedelta(minutes=1)).isoformat()
    minute_count = await db.agent_api_key_usage.count_documents({
        "key_id": key_id,
        "timestamp": {"$gte": minute_ago}
    })
    
    if minute_count >= limits.get("requests_per_minute", 60):
        return False, {
            "exceeded": "minute",
            "current": minute_count,
            "limit": limits["requests_per_minute"],
            "retry_after_seconds": 60
        }
    
    # Check hour limit
    hour_ago = (now - timedelta(hours=1)).isoformat()
    hour_count = await db.agent_api_key_usage.count_documents({
        "key_id": key_id,
        "timestamp": {"$gte": hour_ago}
    })
    
    if hour_count >= limits.get("requests_per_hour", 1000):
        return False, {
            "exceeded": "hour",
            "current": hour_count,
            "limit": limits["requests_per_hour"],
            "retry_after_seconds": 3600
        }
    
    # Check day limit
    day_ago = (now - timedelta(days=1)).isoformat()
    day_count = await db.agent_api_key_usage.count_documents({
        "key_id": key_id,
        "timestamp": {"$gte": day_ago}
    })
    
    if day_count >= limits.get("requests_per_day", 10000):
        return False, {
            "exceeded": "day",
            "current": day_count,
            "limit": limits["requests_per_day"],
            "retry_after_seconds": 86400
        }
    
    return True, {
        "allowed": True,
        "usage": {
            "minute": {"current": minute_count, "limit": limits["requests_per_minute"]},
            "hour": {"current": hour_count, "limit": limits["requests_per_hour"]},
            "day": {"current": day_count, "limit": limits["requests_per_day"]}
        }
    }


@router.get("/config")
async def get_rate_limit_config():
    """Get rate limit configuration for different scopes"""
    return {
        "limits_by_scope": RATE_LIMITS_BY_SCOPE,
        "note": "API keys can have custom rate limits. Defaults are based on key scopes.",
        "abuse_protection": {
            "enabled": True,
            "auto_block_threshold": 1000,  # requests in 1 minute
            "block_duration_hours": 24
        }
    }


@router.get("/status")
async def get_rate_limit_status(request: Request):
    """Get current rate limit status for your API key"""
    api_key = request.headers.get("X-API-Key")
    
    if not api_key:
        raise HTTPException(status_code=400, detail="X-API-Key header required")
    
    key_data = await verify_agent_key(api_key)
    
    allowed, rate_info = await check_api_key_rate_limit(
        key_data["key_id"],
        key_data.get("scopes", ["discovery"])[0]
    )
    
    return {
        "key_id": key_data["key_id"],
        "rate_limit_status": rate_info,
        "scopes": key_data.get("scopes", []),
        "sandbox_only": key_data.get("sandbox_only", True)
    }


@router.get("/usage/{key_id}")
async def get_key_usage_stats(key_id: str, request: Request):
    """Get detailed usage statistics for an API key"""
    user = await require_auth(request)
    
    key = await db.agent_api_keys.find_one(
        {"key_id": key_id, "owner_id": user.user_id},
        {"_id": 0}
    )
    
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    now = datetime.now(timezone.utc)
    
    # Get usage by time period
    periods = {
        "last_minute": (now - timedelta(minutes=1)).isoformat(),
        "last_hour": (now - timedelta(hours=1)).isoformat(),
        "last_day": (now - timedelta(days=1)).isoformat(),
        "last_week": (now - timedelta(weeks=1)).isoformat()
    }
    
    usage = {}
    for period_name, start_time in periods.items():
        count = await db.agent_api_key_usage.count_documents({
            "key_id": key_id,
            "timestamp": {"$gte": start_time}
        })
        usage[period_name] = count
    
    # Get usage by scope
    scope_pipeline = [
        {"$match": {"key_id": key_id, "timestamp": {"$gte": periods["last_day"]}}},
        {"$group": {"_id": "$scope_used", "count": {"$sum": 1}}}
    ]
    scope_usage = await db.agent_api_key_usage.aggregate(scope_pipeline).to_list(20)
    
    return {
        "key_id": key_id,
        "usage": usage,
        "by_scope": {s["_id"] or "unknown": s["count"] for s in scope_usage},
        "rate_limits": key.get("rate_limit", RATE_LIMITS_BY_SCOPE.get("discovery"))
    }


@router.put("/{key_id}/limits")
async def update_key_rate_limits(key_id: str, request: Request):
    """Update custom rate limits for an API key"""
    user = await require_auth(request)
    body = await request.json()
    
    key = await db.agent_api_keys.find_one(
        {"key_id": key_id, "owner_id": user.user_id},
        {"_id": 0}
    )
    
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    # Validate limits
    new_limits = {}
    for limit_key in ["requests_per_minute", "requests_per_hour", "requests_per_day"]:
        if limit_key in body:
            value = body[limit_key]
            if not isinstance(value, int) or value < 1:
                raise HTTPException(
                    status_code=400,
                    detail=f"{limit_key} must be a positive integer"
                )
            # Cap at maximum allowed
            max_limits = RATE_LIMITS_BY_SCOPE["full"]
            new_limits[limit_key] = min(value, max_limits[limit_key])
    
    if new_limits:
        await db.agent_api_keys.update_one(
            {"key_id": key_id},
            {"$set": {"rate_limit": {**key.get("rate_limit", {}), **new_limits}}}
        )
    
    return {
        "key_id": key_id,
        "updated_limits": new_limits,
        "message": "Rate limits updated"
    }


async def log_abuse_detection(key_id: str, violation_type: str, details: dict):
    """Log potential abuse for monitoring"""
    await db.abuse_logs.insert_one({
        "key_id": key_id,
        "violation_type": violation_type,
        "details": details,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })
    
    # Check if auto-block threshold reached
    recent_violations = await db.abuse_logs.count_documents({
        "key_id": key_id,
        "timestamp": {"$gte": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()}
    })
    
    if recent_violations >= 10:
        # Auto-block the key
        await db.agent_api_keys.update_one(
            {"key_id": key_id},
            {
                "$set": {
                    "is_active": False,
                    "blocked_reason": "automatic_abuse_detection",
                    "blocked_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        logger.warning(f"API key {key_id} auto-blocked due to abuse detection")
