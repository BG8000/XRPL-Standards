"""Rate limiting models"""
from pydantic import BaseModel
from datetime import datetime


class RateLimitConfig(BaseModel):
    requests_per_minute: int = 60
    requests_per_hour: int = 1000
    requests_per_day: int = 10000


class ServiceRateLimit(BaseModel):
    service_id: str
    config: RateLimitConfig


class RateLimitUsage(BaseModel):
    key: str
    minute_count: int = 0
    hour_count: int = 0
    day_count: int = 0
    minute_reset: datetime
    hour_reset: datetime
    day_reset: datetime
