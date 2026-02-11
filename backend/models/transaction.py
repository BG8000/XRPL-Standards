"""Transaction and payment models"""
from pydantic import BaseModel, Field
from datetime import datetime, timezone


class Transaction(BaseModel):
    transaction_id: str
    service_id: str
    service_name: str
    provider_id: str
    agent_id: str
    amount: float
    marketplace_fee: float
    provider_amount: float
    payment_proof: str
    status: str = "completed"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PaymentProof(BaseModel):
    proof_id: str
    agent_id: str
    amount: float
    timestamp: datetime
    signature: str
    valid: bool = True
