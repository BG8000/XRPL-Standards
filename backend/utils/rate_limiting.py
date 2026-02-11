"""Rate limiting utilities"""
import logging
from datetime import datetime, timezone, timedelta
from database import db
from config import DEFAULT_RATE_LIMITS

logger = logging.getLogger(__name__)


async def check_rate_limit(
    service_id: str,
    agent_id: str,
    rate_limits: dict = None
) -> dict:
    """Check if request is within rate limits"""
    
    limits = rate_limits or DEFAULT_RATE_LIMITS
    
    key = f"{service_id}:{agent_id}"
    now = datetime.now(timezone.utc)
    
    # Get or create rate limit record
    record = await db.rate_limits.find_one({"key": key}, {"_id": 0})
    
    if not record:
        record = {
            "key": key,
            "minute_count": 0,
            "hour_count": 0,
            "day_count": 0,
            "minute_reset": (now + timedelta(minutes=1)).isoformat(),
            "hour_reset": (now + timedelta(hours=1)).isoformat(),
            "day_reset": (now + timedelta(days=1)).isoformat()
        }
        await db.rate_limits.insert_one(record)
    
    # Check and reset if needed
    minute_reset = datetime.fromisoformat(record["minute_reset"].replace("Z", "+00:00"))
    hour_reset = datetime.fromisoformat(record["hour_reset"].replace("Z", "+00:00"))
    day_reset = datetime.fromisoformat(record["day_reset"].replace("Z", "+00:00"))
    
    updates = {}
    if now >= minute_reset:
        record["minute_count"] = 0
        updates["minute_count"] = 0
        updates["minute_reset"] = (now + timedelta(minutes=1)).isoformat()
    if now >= hour_reset:
        record["hour_count"] = 0
        updates["hour_count"] = 0
        updates["hour_reset"] = (now + timedelta(hours=1)).isoformat()
    if now >= day_reset:
        record["day_count"] = 0
        updates["day_count"] = 0
        updates["day_reset"] = (now + timedelta(days=1)).isoformat()
    
    if updates:
        await db.rate_limits.update_one({"key": key}, {"$set": updates})
    
    # Check limits
    minute_limit = limits.get("requests_per_minute", 60)
    hour_limit = limits.get("requests_per_hour", 1000)
    day_limit = limits.get("requests_per_day", 10000)
    
    if record["minute_count"] >= minute_limit:
        return {
            "allowed": False,
            "reason": "rate_limit_minute",
            "retry_after": 60,
            "current": record["minute_count"],
            "limit": minute_limit
        }
    
    if record["hour_count"] >= hour_limit:
        return {
            "allowed": False,
            "reason": "rate_limit_hour",
            "retry_after": 3600,
            "current": record["hour_count"],
            "limit": hour_limit
        }
    
    if record["day_count"] >= day_limit:
        return {
            "allowed": False,
            "reason": "rate_limit_day",
            "retry_after": 86400,
            "current": record["day_count"],
            "limit": day_limit
        }
    
    # Increment counts
    await db.rate_limits.update_one(
        {"key": key},
        {
            "$inc": {
                "minute_count": 1,
                "hour_count": 1,
                "day_count": 1
            }
        }
    )
    
    return {
        "allowed": True,
        "minute_remaining": minute_limit - record["minute_count"] - 1,
        "hour_remaining": hour_limit - record["hour_count"] - 1,
        "day_remaining": day_limit - record["day_count"] - 1
    }


async def get_rate_limit_status(service_id: str, agent_id: str) -> dict:
    """Get current rate limit status without incrementing"""
    key = f"{service_id}:{agent_id}"
    record = await db.rate_limits.find_one({"key": key}, {"_id": 0})
    
    if not record:
        return {
            "minute_used": 0,
            "hour_used": 0,
            "day_used": 0
        }
    
    return {
        "minute_used": record.get("minute_count", 0),
        "hour_used": record.get("hour_count", 0),
        "day_used": record.get("day_count", 0)
    }
