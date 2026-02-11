"""Agent models"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime, timezone


class AgentBalance(BaseModel):
    agent_id: str
    balance: float = 100.0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MCPToolRequest(BaseModel):
    tool_name: str
    parameters: Dict[str, Any]
    payment_proof: str
    agent_id: str


class MCPToolResponse(BaseModel):
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None
    transaction_id: Optional[str] = None
