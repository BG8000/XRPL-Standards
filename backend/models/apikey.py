"""API Key models"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timezone


class APIKeyCreate(BaseModel):
    name: str
    scopes: List[str] = ["read", "execute"]


class APIKey(BaseModel):
    key_id: str
    agent_id: str
    name: str
    key_prefix: str
    key_hash: str
    scopes: List[str]
    is_active: bool = True
    last_used_at: Optional[datetime] = None
    requests_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
