"""Subscription tier models"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timezone


class SubscriptionTier(BaseModel):
    tier_id: str
    name: str
    display_name: str
    daily_call_limit: int
    daily_spend_cap: float
    rate_limit_multiplier: float
    priority: int
    features: List[str]
    is_default: bool = False


class AgentSubscription(BaseModel):
    agent_id: str
    tier_name: str
    daily_calls_used: int = 0
    daily_spend_used: float = 0.0
    daily_reset_at: datetime
    upgraded_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AgentTierUpdate(BaseModel):
    tier_name: str
