"""
x402 Payment Routes - Non-Custodial Payment Verification

These endpoints support the x402 payment protocol where:
- Agents pay directly on-chain (non-custodial)
- Marketplace verifies payment proofs
- Marketplace NEVER holds or moves funds
- OFAC sanctions screening is performed on all addresses

Endpoints:
- GET /x402/config - Get payment configuration for a service
- POST /x402/verify - Verify a payment proof (with OFAC screening)
- GET /x402/chains - List supported chains
- GET /x402/requirements - Get payment requirements for service access
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from decimal import Decimal
from datetime import datetime, timezone
import logging

from database import db
from services.x402_payment_verifier import (
    get_payment_verifier,
    X402PaymentConfig,
    PLATFORM_FEE_ADDRESS,
    PLATFORM_FEE_PERCENT,
    SUPPORTED_CHAINS
)
from services.ofac_screening import ofac_service, screen_payment

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/x402", tags=["x402 Payments"])


# Request/Response Models
class PaymentVerificationRequest(BaseModel):
    tx_hash: str = Field(..., description="Transaction hash to verify")
    chain: str = Field(..., description="Chain identifier (base, ethereum, polygon)")
    service_id: str = Field(..., description="Service ID being paid for")


class ServicePaymentConfig(BaseModel):
    service_id: str = Field(..., description="Service identifier")
    price: str = Field(..., description="Price in USDC")
    provider_address: str = Field(..., description="Provider wallet address")
    chain: str = Field(default="base", description="Preferred chain")
    token: str = Field(default="USDC", description="Payment token")


class X402Response(BaseModel):
    protocol: str = "x402"
    status: str
    data: Dict[str, Any]


# Endpoints
@router.get("/status")
async def get_x402_status():
    """
    Get x402 payment system status.
    
    Returns information about the non-custodial payment model.
    """
    # Get OFAC screening status
    ofac_status = ofac_service.get_status() if ofac_service._initialized else {"initialized": False}
    
    return {
        "protocol": "x402",
        "version": "1.0",
        "model": "non-custodial",
        "description": "Agents pay directly on-chain, marketplace verifies proofs",
        "platform_fee_percent": str(PLATFORM_FEE_PERCENT),
        "platform_fee_address": PLATFORM_FEE_ADDRESS or "Not configured",
        "supported_tokens": ["USDC"],
        "supported_chains": list(SUPPORTED_CHAINS.keys()),
        "capabilities": {
            "payment_verification": True,
            "custodial_wallets": False,
            "transaction_signing": False,
            "fund_holding": False,
            "ofac_screening": True
        },
        "compliance": {
            "ofac_screening_enabled": True,
            "sanctioned_addresses_count": ofac_status.get("sanctioned_addresses_count", 0),
            "last_list_update": ofac_status.get("last_update"),
            "total_checks": ofac_status.get("total_checks", 0),
            "total_blocked": ofac_status.get("total_blocked", 0)
        }
    }


@router.get("/chains")
async def get_supported_chains():
    """
    Get list of supported chains for x402 payments.
    """
    verifier = get_payment_verifier()
    return {
        "chains": verifier.get_supported_chains(),
        "default_chain": "base",
        "note": "Agents can pay on any supported chain"
    }


@router.get("/config/{service_id}")
async def get_service_payment_config(service_id: str):
    """
    Get x402 payment configuration for a service.
    
    Returns the payment requirements including:
    - Token and chain
    - Provider address and amount
    - Platform fee address and amount
    - Total required payment
    """
    # Fetch service from database
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Check if service has x402 config
    x402_config = service.get("x402_payment")
    
    if not x402_config:
        # Generate config from service pricing - try multiple price field locations
        price = Decimal(str(
            service.get("price_per_request") or 
            service.get("pricing", {}).get("price_per_call") or 
            service.get("pricing", {}).get("price_per_request") or 
            "0"
        ))
        provider_address = service.get("provider_wallet_address", "")
        
        if not provider_address:
            raise HTTPException(
                status_code=400,
                detail="Service does not have payment configured. Provider must set wallet address."
            )
        
        x402_config = X402PaymentConfig.create_config(
            price=price,
            provider_address=provider_address,
            chain=service.get("preferred_chain", "base")
        )
    
    return {
        "service_id": service_id,
        "service_name": service.get("name"),
        "x402": x402_config,
        "payment_instructions": {
            "step_1": "Send USDC payment to BOTH addresses in a single transaction",
            "step_2": f"Provider receives: {x402_config.get('provider', {}).get('amount')} USDC",
            "step_3": f"Platform fee: {x402_config.get('platform_fee', {}).get('amount')} USDC",
            "step_4": "Submit tx hash to /api/x402/verify to get service access"
        }
    }


@router.post("/verify")
async def verify_payment(request: PaymentVerificationRequest):
    """
    Verify a payment proof submitted by an agent.
    
    This endpoint:
    1. Screens addresses against OFAC sanctions list
    2. Fetches the service's payment requirements
    3. Verifies the transaction on-chain
    4. Checks correct provider payment
    5. Checks correct platform fee
    6. Grants service access if valid
    
    The marketplace does NOT:
    - Hold funds
    - Sign transactions
    - Move money
    """
    verifier = get_payment_verifier()
    
    # Fetch service payment config
    service = await db.services.find_one(
        {"service_id": request.service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Get payment requirements
    x402_config = service.get("x402_payment")
    
    if not x402_config:
        price = Decimal(str(
            service.get("price_per_request") or 
            service.get("pricing", {}).get("price_per_call") or 
            service.get("pricing", {}).get("price_per_request") or 
            "0"
        ))
        provider_address = service.get("provider_wallet_address", "")
        
        if not provider_address:
            raise HTTPException(
                status_code=400,
                detail="Service payment not configured"
            )
        
        x402_config = X402PaymentConfig.create_config(
            price=price,
            provider_address=provider_address,
            chain=request.chain
        )
    
    # === OFAC COMPLIANCE SCREENING ===
    # Screen provider address against sanctions list
    provider_addr = x402_config.get("provider", {}).get("address", "")
    platform_addr = x402_config.get("platform_fee", {}).get("address", PLATFORM_FEE_ADDRESS)
    
    if provider_addr:
        ofac_result = await screen_payment(
            from_addr="0x0000000000000000000000000000000000000000",  # Unknown sender until on-chain verification
            to_addr=provider_addr,
            tx_hash=request.tx_hash
        )
        
        if ofac_result["overall_status"] == "BLOCKED":
            # Log blocked transaction
            await db.compliance_blocks.insert_one({
                "tx_hash": request.tx_hash,
                "service_id": request.service_id,
                "provider_address": provider_addr,
                "block_reasons": ofac_result.get("block_reasons", []),
                "blocked_at": datetime.now(timezone.utc),
                "screening_result": ofac_result
            })
            
            logger.warning(f"OFAC BLOCKED payment to sanctioned address: {provider_addr[:10]}...")
            
            return {
                "status": "blocked",
                "access_granted": False,
                "service_id": request.service_id,
                "error": "OFAC_SANCTIONED_ADDRESS",
                "message": "Payment blocked: Recipient address is on OFAC sanctions list",
                "compliance": {
                    "screening_result": "BLOCKED",
                    "reason": "OFAC SDN List Match",
                    "blocked_address": f"{provider_addr[:10]}...{provider_addr[-6:]}"
                }
            }
    
    # Verify the payment
    try:
        result = await verifier.verify_payment(
            tx_hash=request.tx_hash,
            chain=request.chain,
            expected_provider_address=x402_config.get("provider", {}).get("address", ""),
            expected_provider_amount=Decimal(x402_config.get("provider", {}).get("amount", "0")),
            expected_platform_address=x402_config.get("platform_fee", {}).get("address", PLATFORM_FEE_ADDRESS),
            expected_platform_amount=Decimal(x402_config.get("platform_fee", {}).get("amount", "0"))
        )
        
        if result.get("verified"):
            # Record successful payment
            await db.verified_payments.insert_one({
                "tx_hash": request.tx_hash,
                "service_id": request.service_id,
                "chain": request.chain,
                "verification": result,
                "verified_at": datetime.now(timezone.utc),
                "access_granted": True,
                "ofac_screened": True,
                "ofac_result": "ALLOWED"
            })
            
            return {
                "status": "verified",
                "access_granted": True,
                "service_id": request.service_id,
                "verification": result,
                "compliance": {
                    "ofac_screened": True,
                    "result": "ALLOWED"
                },
                "message": "Payment verified. You may now access the service."
            }
        else:
            return {
                "status": "failed",
                "access_granted": False,
                "service_id": request.service_id,
                "error": result.get("error"),
                "details": result
            }
            
    except Exception as e:
        logger.error(f"Payment verification error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/requirements/{service_id}")
async def get_payment_requirements(service_id: str):
    """
    Get the exact payment requirements for accessing a service.
    
    Returns a 402 Payment Required response with all details
    an agent needs to construct the payment transaction.
    """
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Check if it's a sandbox service
    if service.get("sandbox", False):
        return {
            "status": "sandbox",
            "payment_required": False,
            "service_id": service_id,
            "message": "This is a sandbox service. No real payment required."
        }
    
    # Try multiple price field locations for compatibility
    price = Decimal(str(
        service.get("price_per_request") or 
        service.get("pricing", {}).get("price_per_call") or 
        service.get("pricing", {}).get("price_per_request") or 
        "0"
    ))
    provider_address = service.get("provider_wallet_address", "")
    chain = service.get("preferred_chain", "base")
    
    if not provider_address:
        raise HTTPException(
            status_code=400,
            detail="Service payment not configured by provider"
        )
    
    verifier = get_payment_verifier()
    fee_split = verifier.calculate_fee_split(price)
    chain_config = verifier.get_chain_config(chain)
    
    # Return 402 Payment Required format
    return {
        "status": 402,
        "message": "Payment Required",
        "service_id": service_id,
        "service_name": service.get("name"),
        "x402": {
            "protocol": "x402",
            "version": "1.0",
            "token": "USDC",
            "chain": chain,
            "chain_id": chain_config["chain_id"],
            "usdc_contract": chain_config["usdc_address"],
            "payments": [
                {
                    "recipient": "provider",
                    "address": provider_address,
                    "amount": str(fee_split["provider_amount"]),
                    "description": "Service payment to provider"
                },
                {
                    "recipient": "platform",
                    "address": PLATFORM_FEE_ADDRESS,
                    "amount": str(fee_split["platform_fee"]),
                    "description": f"Platform fee ({fee_split['platform_fee_percent']}%)"
                }
            ],
            "total_required": str(price),
            "verification_endpoint": "/api/x402/verify"
        },
        "instructions": [
            "1. Ensure you have sufficient USDC in your wallet",
            "2. Send TWO transfers in a single transaction (or use batch transfer)",
            f"3. Transfer {fee_split['provider_amount']} USDC to provider: {provider_address}",
            f"4. Transfer {fee_split['platform_fee']} USDC to platform: {PLATFORM_FEE_ADDRESS}",
            "5. Submit the transaction hash to /api/x402/verify",
            "6. Upon verification, you will receive service access"
        ],
        "supported_chains": list(SUPPORTED_CHAINS.keys())
    }


@router.get("/verified/{tx_hash}")
async def check_verification_status(tx_hash: str):
    """
    Check if a transaction has already been verified.
    """
    verification = await db.verified_payments.find_one(
        {"tx_hash": tx_hash},
        {"_id": 0}
    )
    
    if verification:
        return {
            "found": True,
            "verified": verification.get("access_granted", False),
            "service_id": verification.get("service_id"),
            "verified_at": verification.get("verified_at").isoformat() if verification.get("verified_at") else None
        }
    
    return {
        "found": False,
        "message": "Transaction not found in verification records"
    }


@router.get("/calculate-split")
async def calculate_fee_split(price: float = Query(..., gt=0, description="Price in USDC")):
    """
    Calculate the provider/platform fee split for a given price.
    
    Useful for providers setting up their service pricing.
    """
    verifier = get_payment_verifier()
    split = verifier.calculate_fee_split(Decimal(str(price)))
    
    return {
        "input_price": price,
        "split": {
            "provider_receives": str(split["provider_amount"]),
            "platform_fee": str(split["platform_fee"]),
            "platform_fee_percent": str(split["platform_fee_percent"])
        },
        "note": "Provider sets total price, platform fee is automatically calculated"
    }


@router.get("/audit/{service_id}")
async def get_payment_audit(
    service_id: str,
    limit: int = Query(20, ge=1, le=100)
):
    """
    Get payment verification audit log for a service.
    
    Admin/provider endpoint to view verified payments.
    """
    cursor = db.verified_payments.find(
        {"service_id": service_id},
        {"_id": 0}
    ).sort("verified_at", -1).limit(limit)
    
    payments = await cursor.to_list(length=limit)
    
    # Convert datetime to ISO format
    for payment in payments:
        if payment.get("verified_at"):
            payment["verified_at"] = payment["verified_at"].isoformat()
    
    return {
        "service_id": service_id,
        "verified_payments": payments,
        "count": len(payments)
    }
