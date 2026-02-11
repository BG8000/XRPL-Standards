"""
Rate limiting utility functions
"""
from datetime import datetime, timezone, timedelta
import logging

from database import db

logger = logging.getLogger(__name__)


async def check_rate_limit(agent_id: str, service_id: str) -> tuple:
    """Check if an agent has exceeded rate limits for a service"""
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0, "rate_limits": 1}
    )
    
    if not service:
        return True, {}
    
    rate_limits = service.get("rate_limits", {
        "requests_per_minute": 60,
        "requests_per_hour": 1000,
        "requests_per_day": 10000
    })
    
    now = datetime.now(timezone.utc)
    
    # Check minute limit
    minute_ago = (now - timedelta(minutes=1)).isoformat()
    minute_count = await db.transactions.count_documents({
        "agent_id": agent_id,
        "service_id": service_id,
        "created_at": {"$gte": minute_ago}
    })
    
    if minute_count >= rate_limits.get("requests_per_minute", 60):
        return False, {
            "exceeded": "minute",
            "current": minute_count,
            "limit": rate_limits.get("requests_per_minute", 60),
            "reset_minute": (now + timedelta(minutes=1)).isoformat()
        }
    
    # Check hour limit
    hour_ago = (now - timedelta(hours=1)).isoformat()
    hour_count = await db.transactions.count_documents({
        "agent_id": agent_id,
        "service_id": service_id,
        "created_at": {"$gte": hour_ago}
    })
    
    if hour_count >= rate_limits.get("requests_per_hour", 1000):
        return False, {
            "exceeded": "hour",
            "current": hour_count,
            "limit": rate_limits.get("requests_per_hour", 1000),
            "reset_hour": (now + timedelta(hours=1)).isoformat()
        }
    
    # Check day limit
    day_ago = (now - timedelta(days=1)).isoformat()
    day_count = await db.transactions.count_documents({
        "agent_id": agent_id,
        "service_id": service_id,
        "created_at": {"$gte": day_ago}
    })
    
    if day_count >= rate_limits.get("requests_per_day", 10000):
        return False, {
            "exceeded": "day",
            "current": day_count,
            "limit": rate_limits.get("requests_per_day", 10000),
            "reset_day": (now + timedelta(days=1)).isoformat()
        }
    
    return True, {
        "minute_count": minute_count,
        "hour_count": hour_count,
        "day_count": day_count
    }


async def check_sandbox_rate_limit(agent_id: str, service_id: str) -> tuple:
    """Check sandbox-specific rate limits (typically stricter)"""
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0, "sandbox_rate_limit": 1}
    )
    
    if not service:
        return True, {}
    
    sandbox_rate_limit = service.get("sandbox_rate_limit", 5)  # per minute
    
    now = datetime.now(timezone.utc)
    minute_ago = (now - timedelta(minutes=1)).isoformat()
    
    minute_count = await db.sandbox_usage.count_documents({
        "agent_id": agent_id,
        "service_id": service_id,
        "last_used": {"$gte": minute_ago}
    })
    
    if minute_count >= sandbox_rate_limit:
        return False, {
            "exceeded": True,
            "current": minute_count,
            "limit": sandbox_rate_limit,
            "retry_after": 60
        }
    
    return True, {
        "current": minute_count,
        "limit": sandbox_rate_limit
    }
