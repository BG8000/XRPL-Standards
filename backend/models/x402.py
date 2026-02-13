"""
x402 Payment Models - Non-Custodial Payment Schema

Defines the x402 payment metadata schema used by:
- Service Registry
- agents.json
- AITP responses
- UI display

This schema standardizes how services declare pricing + fee splits
for agent-native payments.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime, timezone
from enum import Enum


class PaymentToken(str, Enum):
    """Supported payment tokens"""
    USDC = "USDC"


class PaymentChain(str, Enum):
    """Supported payment chains"""
    BASE = "base"
    BASE_SEPOLIA = "base-sepolia"
    ETHEREUM = "ethereum"
    POLYGON = "polygon"


class X402PaymentRecipient(BaseModel):
    """Payment recipient configuration"""
    address: str = Field(..., description="Wallet address (0x...)")
    amount: str = Field(..., description="Amount in token units")
    description: Optional[str] = Field(None, description="Payment description")
    
    @field_validator('address')
    @classmethod
    def validate_address(cls, v):
        if not v.startswith('0x') or len(v) != 42:
            raise ValueError('Invalid Ethereum address format')
        return v.lower()


class X402PlatformFee(BaseModel):
    """Platform fee configuration"""
    address: str = Field(..., description="Platform fee recipient address")
    amount: str = Field(..., description="Fee amount in token units")
    percent: str = Field(default="10", description="Fee percentage")
    
    @field_validator('address')
    @classmethod
    def validate_address(cls, v):
        if v and (not v.startswith('0x') or len(v) != 42):
            raise ValueError('Invalid Ethereum address format')
        return v.lower() if v else v


class X402PaymentConfig(BaseModel):
    """
    x402 Payment Configuration Schema
    
    This is the standardized format for declaring service pricing
    and payment requirements. Used in:
    - Service registration
    - agents.json generation
    - AITP payment responses
    - HTTP 402 responses
    """
    protocol: str = Field(default="x402", description="Payment protocol identifier")
    version: str = Field(default="1.0", description="Protocol version")
    token: PaymentToken = Field(default=PaymentToken.USDC, description="Payment token")
    chain: PaymentChain = Field(default=PaymentChain.BASE, description="Blockchain network")
    price: str = Field(..., description="Total price in token units")
    provider: X402PaymentRecipient = Field(..., description="Provider payment details")
    platform_fee: X402PlatformFee = Field(..., description="Platform fee details")
    
    # Optional metadata
    price_model: str = Field(default="per_request", description="Pricing model")
    currency_display: str = Field(default="USD", description="Display currency")
    min_amount: Optional[str] = Field(None, description="Minimum payment amount")
    max_amount: Optional[str] = Field(None, description="Maximum payment amount")
    
    class Config:
        json_schema_extra = {
            "example": {
                "protocol": "x402",
                "version": "1.0",
                "token": "USDC",
                "chain": "base",
                "price": "0.10",
                "provider": {
                    "address": "0xProviderAddress...",
                    "amount": "0.09",
                    "description": "Service payment to provider"
                },
                "platform_fee": {
                    "address": "0xPlatformAddress...",
                    "amount": "0.01",
                    "percent": "10"
                }
            }
        }


class X402RequiredResponse(BaseModel):
    """
    HTTP 402 Payment Required Response Schema
    
    Returned when an agent requests a service without valid payment.
    Contains all information needed to construct the payment transaction.
    """
    status: int = Field(default=402, description="HTTP status code")
    message: str = Field(default="Payment Required", description="Status message")
    service_id: str = Field(..., description="Service identifier")
    service_name: str = Field(..., description="Service display name")
    x402: X402PaymentConfig = Field(..., description="Payment configuration")
    instructions: List[str] = Field(default=[], description="Payment instructions")
    verification_endpoint: str = Field(
        default="/api/x402/verify",
        description="Endpoint to verify payment"
    )
    supported_chains: List[str] = Field(default=[], description="Supported blockchains")
    expires_at: Optional[datetime] = Field(None, description="Payment window expiration")


class PaymentProof(BaseModel):
    """
    Payment proof submitted by agent
    """
    tx_hash: str = Field(..., description="Transaction hash")
    chain: PaymentChain = Field(..., description="Blockchain where payment was made")
    service_id: str = Field(..., description="Service being paid for")
    payer_address: Optional[str] = Field(None, description="Agent's wallet address")
    
    @field_validator('tx_hash')
    @classmethod
    def validate_tx_hash(cls, v):
        if not v.startswith('0x') or len(v) != 66:
            raise ValueError('Invalid transaction hash format')
        return v.lower()


class PaymentVerificationResult(BaseModel):
    """
    Result of payment verification
    """
    verified: bool = Field(..., description="Whether payment is valid")
    tx_hash: str = Field(..., description="Transaction hash")
    chain: str = Field(..., description="Blockchain")
    service_id: Optional[str] = Field(None, description="Service ID")
    
    # Payment details (if verified)
    provider_payment: Optional[Dict[str, str]] = Field(None, description="Provider payment details")
    platform_fee: Optional[Dict[str, str]] = Field(None, description="Platform fee details")
    total_paid: Optional[str] = Field(None, description="Total amount paid")
    
    # Transaction details
    block_number: Optional[int] = Field(None, description="Block number")
    confirmations: Optional[int] = Field(None, description="Number of confirmations")
    
    # Error details (if not verified)
    error: Optional[str] = Field(None, description="Error message if verification failed")
    error_code: Optional[str] = Field(None, description="Error code")
    
    # Timestamps
    verified_at: Optional[datetime] = Field(None, description="Verification timestamp")
    
    # Access grant
    access_granted: bool = Field(default=False, description="Whether service access was granted")
    access_token: Optional[str] = Field(None, description="One-time access token")
    access_expires_at: Optional[datetime] = Field(None, description="Access expiration")


class VerifiedPayment(BaseModel):
    """
    Record of a verified payment (stored in database)
    """
    tx_hash: str
    service_id: str
    chain: str
    payer_address: Optional[str] = None
    provider_address: str
    provider_amount: str
    platform_fee_address: str
    platform_fee_amount: str
    total_amount: str
    token: str = "USDC"
    block_number: Optional[int] = None
    verified_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    access_granted: bool = True
    access_used: bool = False
    access_used_at: Optional[datetime] = None


class ServicePaymentStatus(str, Enum):
    """Payment configuration status for a service"""
    NOT_CONFIGURED = "not_configured"
    SANDBOX_ONLY = "sandbox_only"
    PRODUCTION_READY = "production_ready"
    INVALID = "invalid"


class ServiceX402Config(BaseModel):
    """
    x402 configuration stored with a service
    """
    enabled: bool = Field(default=False, description="Whether x402 payments are enabled")
    status: ServicePaymentStatus = Field(
        default=ServicePaymentStatus.NOT_CONFIGURED,
        description="Payment configuration status"
    )
    payment: Optional[X402PaymentConfig] = Field(None, description="Payment configuration")
    
    # Provider settings
    provider_wallet_address: Optional[str] = Field(None, description="Provider's wallet")
    preferred_chain: PaymentChain = Field(default=PaymentChain.BASE, description="Preferred chain")
    
    # Sandbox settings
    sandbox_mode: bool = Field(default=True, description="Is this a sandbox service?")
    sandbox_call_limit: int = Field(default=10, description="Free sandbox calls")
    
    # Statistics
    total_payments: int = Field(default=0, description="Total verified payments")
    total_revenue: str = Field(default="0", description="Total revenue in USDC")
    last_payment_at: Optional[datetime] = Field(None, description="Last payment timestamp")
    
    # Validation
    config_valid: bool = Field(default=False, description="Is config valid?")
    validation_errors: List[str] = Field(default=[], description="Validation errors")


# Helper functions
def calculate_fee_split(
    total_price: Decimal,
    platform_fee_percent: Decimal = Decimal("10")
) -> Dict[str, Decimal]:
    """Calculate the provider/platform fee split"""
    platform_fee = (total_price * platform_fee_percent) / Decimal("100")
    provider_amount = total_price - platform_fee
    
    return {
        "total_price": total_price,
        "provider_amount": provider_amount,
        "platform_fee": platform_fee,
        "platform_fee_percent": platform_fee_percent
    }


def create_x402_config(
    price: Decimal,
    provider_address: str,
    platform_fee_address: str,
    chain: str = "base",
    token: str = "USDC"
) -> Dict[str, Any]:
    """
    Create a complete x402 payment configuration.
    
    Args:
        price: Service price in token units
        provider_address: Provider's wallet address
        platform_fee_address: Platform fee recipient
        chain: Blockchain network
        token: Payment token
    
    Returns:
        Complete x402 configuration dict
    """
    split = calculate_fee_split(price)
    
    return {
        "protocol": "x402",
        "version": "1.0",
        "token": token,
        "chain": chain,
        "price": str(price),
        "provider": {
            "address": provider_address.lower(),
            "amount": str(split["provider_amount"]),
            "description": "Service payment to provider"
        },
        "platform_fee": {
            "address": platform_fee_address.lower(),
            "amount": str(split["platform_fee"]),
            "percent": str(split["platform_fee_percent"])
        },
        "price_model": "per_request",
        "currency_display": "USD"
    }


def validate_x402_config(config: Dict[str, Any]) -> tuple[bool, List[str]]:
    """
    Validate an x402 payment configuration.
    
    Returns:
        Tuple of (is_valid, list of error messages)
    """
    errors = []
    
    # Required fields
    required = ["token", "chain", "price", "provider", "platform_fee"]
    for field in required:
        if field not in config:
            errors.append(f"Missing required field: {field}")
    
    if errors:
        return False, errors
    
    # Token validation
    if config.get("token") not in [t.value for t in PaymentToken]:
        errors.append(f"Unsupported token: {config.get('token')}. Only USDC is supported.")
    
    # Chain validation
    if config.get("chain") not in [c.value for c in PaymentChain]:
        errors.append(f"Unsupported chain: {config.get('chain')}")
    
    # Price validation
    try:
        price = Decimal(config.get("price", "0"))
        if price <= 0:
            errors.append("Price must be greater than 0")
    except:
        errors.append("Invalid price format")
    
    # Provider validation
    provider = config.get("provider", {})
    if not provider.get("address"):
        errors.append("Provider address is required")
    elif not provider["address"].startswith("0x") or len(provider["address"]) != 42:
        errors.append("Invalid provider address format")
    
    # Platform fee validation
    platform_fee = config.get("platform_fee", {})
    if not platform_fee.get("address"):
        errors.append("Platform fee address is required")
    elif not platform_fee["address"].startswith("0x") or len(platform_fee["address"]) != 42:
        errors.append("Invalid platform fee address format")
    
    return len(errors) == 0, errors
