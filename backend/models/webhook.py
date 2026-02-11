"""Webhook models"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone


class WebhookCreate(BaseModel):
    url: str
    events: List[str]
    secret: Optional[str] = None
    is_active: bool = True


class WebhookUpdate(BaseModel):
    url: Optional[str] = None
    events: Optional[List[str]] = None
    is_active: Optional[bool] = None


class Webhook(BaseModel):
    webhook_id: str
    provider_id: str
    url: str
    events: List[str]
    secret: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WebhookDelivery(BaseModel):
    delivery_id: str
    webhook_id: str
    event_type: str
    payload: Dict[str, Any]
    status: str  # "pending", "success", "failed"
    response_code: Optional[int] = None
    response_body: Optional[str] = None
    attempts: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    delivered_at: Optional[datetime] = None
