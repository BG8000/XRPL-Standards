"""
AP2 (Agent Payments Protocol) Models

Pydantic models for Google's Agent Payments Protocol integration.
Supports mandate verification for AI agent transactions.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class MandateType(str, Enum):
    """Types of AP2 mandates"""
    CART = "cart"
    INTENT = "intent"


class SignatureAlgorithm(str, Enum):
    """Supported signature algorithms"""
    ECDSA = "ECDSA"
    EdDSA = "EdDSA"


class UserSignature(BaseModel):
    """Cryptographic signature from user"""
    algorithm: str = Field(default="ECDSA", description="Signature algorithm used")
    signature_value: str = Field(..., description="Hexadecimal signature value")
    timestamp: datetime = Field(default_factory=lambda: datetime.now())
    user_did: Optional[str] = Field(None, description="User's decentralized identifier")
    device_type: Optional[str] = Field(None, description="Device type used for signing")


class MerchantSignature(BaseModel):
    """Cryptographic signature from merchant"""
    algorithm: str = Field(default="ECDSA")
    signature_value: str
    merchant_did: str
    timestamp: datetime
    public_key_id: Optional[str] = None


class CartItem(BaseModel):
    """Individual item in a cart mandate"""
    sku: str = Field(..., description="Product SKU or service ID")
    name: str = Field(..., description="Human-readable name")
    price: float = Field(..., ge=0, description="Price per unit")
    currency: str = Field(default="USD")
    quantity: int = Field(default=1, ge=1)
    
    @property
    def subtotal(self) -> float:
        return self.price * self.quantity


class CartMandate(BaseModel):
    """
    Cart Mandate - Explicit user approval for a specific purchase.
    
    Used in human-present scenarios where user reviews and signs
    the exact items they're authorizing for purchase.
    """
    mandate_id: str = Field(..., description="Unique mandate identifier")
    user_id: str = Field(..., description="User's identifier (DID or address)")
    agent_id: str = Field(..., description="Agent initiating the purchase")
    merchant_id: str = Field(..., description="Merchant receiving payment")
    
    # Cart contents
    items: List[CartItem] = Field(default_factory=list)
    total_amount: float = Field(..., ge=0)
    currency: str = Field(default="USD")
    
    # Authorization
    human_present: bool = Field(default=True, description="User actively approved")
    
    # Timestamps
    created_at: datetime = Field(default_factory=lambda: datetime.now())
    expires_at: datetime = Field(..., description="Mandate expiration time")
    request_id: str = Field(..., description="Unique request tracking ID")


class IntentMandate(BaseModel):
    """
    Intent Mandate - Pre-authorization for autonomous agent purchases.
    
    Used when user grants agent authority to make purchases
    within specified constraints (max price, time window, etc.)
    """
    mandate_id: str = Field(..., description="Unique mandate identifier")
    user_id: str = Field(..., description="User's identifier")
    agent_id: str = Field(..., description="Agent granted purchasing authority")
    merchant_id: Optional[str] = Field(None, description="Specific merchant or any")
    
    # Intent description
    natural_language_intent: str = Field(..., description="User's purchase intent in natural language")
    
    # Constraints
    max_price: float = Field(..., ge=0, description="Maximum allowed purchase amount")
    price_currency: str = Field(default="USD")
    max_items_count: Optional[int] = Field(None, ge=1)
    allowed_merchant_list: Optional[List[str]] = Field(None, description="Whitelist of allowed merchants")
    
    # Time window
    time_window_start: datetime
    time_window_end: datetime
    
    # Flags
    human_present: bool = Field(default=False, description="Agent acts autonomously")
    refund_required: bool = Field(default=True, description="Refund support required")
    
    # Timestamps
    created_at: datetime = Field(default_factory=lambda: datetime.now())
    expires_at: datetime


# ============== Request/Response Models ==============

class MandateVerificationRequest(BaseModel):
    """Request to verify an AP2 mandate"""
    mandate_id: str = Field(..., description="Unique mandate identifier")
    mandate_type: MandateType = Field(..., description="Type of mandate (cart or intent)")
    mandate_content: Dict[str, Any] = Field(..., description="Full mandate payload")
    user_signature: UserSignature = Field(..., description="User's cryptographic signature")
    merchant_signature: Optional[MerchantSignature] = Field(None, description="Optional merchant signature")
    user_did: str = Field(..., description="User's decentralized identifier")
    agent_id: str = Field(..., description="Agent ID initiating verification")
    user_public_key: Optional[str] = Field(None, description="User's public key for signature verification")


class MandateVerificationResponse(BaseModel):
    """Response from mandate verification"""
    is_valid: bool = Field(..., description="Whether mandate is valid")
    mandate_id: str
    mandate_type: str
    verification_timestamp: datetime
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    signatures_valid: bool = Field(default=False)
    amount_valid: bool = Field(default=False)
    user_authorization_confirmed: bool = Field(default=False)
    verification_record_id: Optional[str] = None
    
    # Additional context for payment processing
    verified_amount: Optional[float] = None
    verified_currency: Optional[str] = None


class PaymentMethod(BaseModel):
    """Supported payment method in agent card"""
    type: str = Field(..., description="Payment type (usdc, credit_card, etc.)")
    networks: List[str] = Field(default_factory=list, description="Supported networks")
    settlement_time_seconds: int = Field(default=30)
    requires_3ds2: bool = Field(default=False)


class MandateSupport(BaseModel):
    """Mandate type support descriptor"""
    type: str = Field(..., description="Mandate type (cart or intent)")
    human_present_required: bool = Field(default=True)
    requires_merchant_confirmation: bool = Field(default=False)
    maximum_ttl_seconds: int = Field(default=3600)
    signature_algorithms: List[str] = Field(default_factory=lambda: ["ECDSA"])


class AgentPaymentCapabilities(BaseModel):
    """Payment capabilities advertised in agent card"""
    supported_payment_methods: List[PaymentMethod]
    supported_mandates: List[MandateSupport]
    verification_endpoint: str
    payment_endpoint: str
    mandate_storage_duration_days: int = Field(default=90)
    dispute_resolution_url: Optional[str] = None


class AgentAction(BaseModel):
    """Action exposed by the agent"""
    name: str
    description: str
    endpoint: str
    method: str = Field(default="POST")


class AgentCard(BaseModel):
    """
    AP2 Agent Card - Describes marketplace payment capabilities.
    
    This is served at /.well-known/agent.json (singular)
    and is distinct from the ANP agents.json (plural) listing.
    """
    # Identity
    name: str
    description: str
    url: str
    version: str = Field(default="1.0")
    
    # AP2 Support
    supports_ap2_mandates: bool = Field(default=True)
    payment_capabilities: AgentPaymentCapabilities
    supported_currencies: List[str] = Field(default_factory=lambda: ["USD", "USDC"])
    merchant_id: str
    
    # Actions
    actions: List[AgentAction] = Field(default_factory=list)
    
    # Metadata
    created_at: datetime = Field(default_factory=lambda: datetime.now())
    updated_at: datetime = Field(default_factory=lambda: datetime.now())
    
    # Protocol compatibility
    protocols: List[str] = Field(default_factory=lambda: ["AP2", "x402", "ANP"])


# ============== Payment Settlement Models ==============

class AP2PaymentRequest(BaseModel):
    """Request to settle AP2 mandate via x402"""
    mandate_id: str
    mandate_type: MandateType
    verification_record_id: str
    amount: float
    currency: str = Field(default="USD")
    payer_address: str
    recipient_address: str
    chain: str = Field(default="base")


class AP2PaymentResponse(BaseModel):
    """Response from AP2 payment settlement"""
    mandate_id: str
    payment_status: str  # "pending", "confirmed", "failed"
    transaction_hash: Optional[str] = None
    settlement_timestamp: datetime
    confirmation_blocks: Optional[int] = None
    error_message: Optional[str] = None
