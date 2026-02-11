"""Alert preferences models"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone


class AlertPreferences(BaseModel):
    user_id: str
    tier_limit_alerts: bool = True
    rate_limit_alerts: bool = True
    payment_alerts: bool = True
    alert_threshold_percent: int = 80
    webhook_url: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
