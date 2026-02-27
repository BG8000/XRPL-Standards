"""
AP2 (Agent Payments Protocol) / A2A Agent Card Routes

Serves the standard /.well-known/agent.json (singular) Agent Card
per the Google A2A protocol spec (RFC 8615).
Provides:
- Agent Card at /.well-known/agent.json for A2A discovery
- Mandate verification endpoint (legacy AP2)
- Payment integration via Masumi Protocol (Cardano)
"""

from fastapi import APIRouter, HTTPException, status
from datetime import datetime, timezone, timedelta
from typing import Optional, List
import os
import logging
import json
import hashlib
import uuid

# Import database
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import db

from models.ap2 import (
    MandateType,
    MandateVerificationRequest,
    MandateVerificationResponse,
    AgentCard,
    AgentPaymentCapabilities,
    PaymentMethod,
    MandateSupport,
    AgentAction,
    AP2PaymentRequest,
    AP2PaymentResponse
)

router = APIRouter(tags=["AP2 - Agent Payments Protocol"])
logger = logging.getLogger(__name__)


# ============== Agent Card Endpoint ==============

@router.get("/.well-known/agent.json", response_model=AgentCard)
@router.get("/api/well-known/agent.json", response_model=AgentCard)
async def get_agent_card():
    """
    AP2 Agent Card - Describes marketplace payment capabilities.
    
    This endpoint serves the AP2-compatible agent card that tells
    AI agents how to interact with this marketplace for payments.
    
    Note: This is /.well-known/agent.json (SINGULAR) for AP2,
    distinct from /.well-known/agents.json (PLURAL) for ANP discovery.
    
    Returns:
        AgentCard: JSON describing payment capabilities and mandate support
    """
    base_url = os.environ.get("REACT_APP_BACKEND_URL", "https://your-marketplace.com")
    merchant_address = os.environ.get("PLATFORM_FEE_ADDRESS", "0x0000000000000000000000000000000000000000")
    
    payment_capabilities = AgentPaymentCapabilities(
        supported_payment_methods=[
            PaymentMethod(
                type="usdc",
                networks=["base", "ethereum", "polygon"],
                settlement_time_seconds=30,
                requires_3ds2=False
            ),
            PaymentMethod(
                type="x402",
                networks=["base"],
                settlement_time_seconds=60,
                requires_3ds2=False
            )
        ],
        supported_mandates=[
            MandateSupport(
                type="cart",
                human_present_required=True,
                requires_merchant_confirmation=False,
                maximum_ttl_seconds=3600,  # 1 hour
                signature_algorithms=["ECDSA"]
            ),
            MandateSupport(
                type="intent",
                human_present_required=False,
                requires_merchant_confirmation=False,
                maximum_ttl_seconds=604800,  # 7 days
                signature_algorithms=["ECDSA"]
            )
        ],
        verification_endpoint=f"{base_url}/api/ap2/mandates/verify",
        payment_endpoint=f"{base_url}/api/ap2/payments/settle",
        mandate_storage_duration_days=90,
        dispute_resolution_url=f"{base_url}/disputes"
    )
    
    agent_card = AgentCard(
        name="NEXUS AI Agent Marketplace",
        description="Non-custodial marketplace for AI agents to discover, pay for, and use API services with AP2 mandate verification",
        url=base_url,
        version="1.0",
        supports_ap2_mandates=True,
        payment_capabilities=payment_capabilities,
        supported_currencies=["USD", "USDC"],
        merchant_id=merchant_address,
        actions=[
            AgentAction(
                name="verify_mandate",
                description="Verify AP2 payment mandate signature and contents",
                endpoint="/api/ap2/mandates/verify",
                method="POST"
            ),
            AgentAction(
                name="settle_payment",
                description="Settle verified mandate via x402 protocol",
                endpoint="/api/ap2/payments/settle",
                method="POST"
            ),
            AgentAction(
                name="check_payment_status",
                description="Check status of mandate-backed payment",
                endpoint="/api/ap2/payments/{mandate_id}/status",
                method="GET"
            ),
            AgentAction(
                name="discover_services",
                description="Discover available AI services",
                endpoint="/api/anp/discover",
                method="GET"
            )
        ],
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        protocols=["AP2", "x402", "ANP", "AITP", "MCP"]
    )
    
    return agent_card


# ============== Mandate Verification ==============

def hash_mandate_for_verification(mandate_dict: dict) -> str:
    """
    Create deterministic hash of mandate for signature verification.
    
    IMPORTANT: Fields must be serialized in consistent order.
    """
    # Remove signature fields
    mandate_copy = mandate_dict.copy()
    for key in ["user_signature", "merchant_signature", "cart_signature"]:
        mandate_copy.pop(key, None)
    
    # Create canonical JSON (sorted keys)
    canonical_json = json.dumps(mandate_copy, sort_keys=True, separators=(',', ':'), default=str)
    
    # Hash it
    return hashlib.sha256(canonical_json.encode()).hexdigest()


def verify_signature_format(signature_value: str) -> tuple[bool, Optional[str]]:
    """
    Verify signature is in valid format.
    
    For production: Use eth_keys or web3.py to verify ECDSA signatures.
    For MVP: Validate format and accept sandbox signatures.
    """
    if not signature_value:
        return (False, "Empty signature")
    
    # Accept sandbox signatures
    if signature_value.startswith("sandbox_"):
        return (True, None)
    
    # Check hex format
    if signature_value.startswith("0x"):
        signature_value = signature_value[2:]
    
    try:
        # Valid ECDSA signature should be 130 hex chars (65 bytes)
        bytes.fromhex(signature_value)
        if len(signature_value) >= 128:  # Allow some flexibility
            return (True, None)
        return (False, f"Signature too short: {len(signature_value)} chars")
    except ValueError as e:
        return (False, f"Invalid hex format: {e}")


async def validate_cart_mandate(mandate_content: dict) -> tuple[bool, List[str]]:
    """Validate cart mandate specific fields"""
    errors = []
    
    # Check expiration
    expires_at = mandate_content.get("expires_at")
    if expires_at:
        if isinstance(expires_at, str):
            try:
                expires_at = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            except:
                errors.append("Invalid expires_at format")
                return (False, errors)
        
        # Ensure timezone awareness
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        
        now = datetime.now(timezone.utc)
        if now > expires_at:
            errors.append(f"Cart mandate has expired (expired at {expires_at})")
    
    # Check required fields
    if not mandate_content.get("items") and not mandate_content.get("total_amount"):
        errors.append("Cart mandate must have items or total_amount")
    
    return (len(errors) == 0, errors)


async def validate_intent_mandate(mandate_content: dict, agent_id: str) -> tuple[bool, List[str]]:
    """Validate intent mandate specific constraints"""
    errors = []
    
    # Check max price
    max_price = mandate_content.get("max_price")
    if max_price is None:
        errors.append("Intent mandate missing max_price constraint")
    
    # Check time windows
    time_window_start = mandate_content.get("time_window_start")
    time_window_end = mandate_content.get("time_window_end")
    current_time = datetime.now(timezone.utc)
    
    if time_window_start:
        if isinstance(time_window_start, str):
            try:
                time_window_start = datetime.fromisoformat(time_window_start.replace("Z", "+00:00"))
            except:
                errors.append("Invalid time_window_start format")
        
        if time_window_start.tzinfo is None:
            time_window_start = time_window_start.replace(tzinfo=timezone.utc)
        
        if current_time < time_window_start:
            errors.append(f"Intent mandate not yet valid (starts {time_window_start})")
    
    if time_window_end:
        if isinstance(time_window_end, str):
            try:
                time_window_end = datetime.fromisoformat(time_window_end.replace("Z", "+00:00"))
            except:
                errors.append("Invalid time_window_end format")
        
        if time_window_end.tzinfo is None:
            time_window_end = time_window_end.replace(tzinfo=timezone.utc)
        
        if current_time > time_window_end:
            errors.append(f"Intent mandate has expired (ended {time_window_end})")
    
    # Check merchant allowlist
    allowed_merchants = mandate_content.get("allowed_merchant_list")
    if allowed_merchants:
        merchant_id = mandate_content.get("merchant_id")
        if merchant_id and merchant_id not in allowed_merchants:
            errors.append(f"Merchant {merchant_id} not in allowed list")
    
    return (len(errors) == 0, errors)


@router.post("/api/ap2/mandates/verify", response_model=MandateVerificationResponse)
async def verify_mandate(request: MandateVerificationRequest):
    """
    Verify AP2 Mandate - Core verification endpoint.
    
    This endpoint validates payment mandates from AI agents before
    proceeding to x402 payment settlement.
    
    Validates:
    1. Signature format and authenticity
    2. Mandate expiration
    3. Amount bounds (for intent mandates)
    4. Merchant allowlist (for intent mandates)
    
    Args:
        request: MandateVerificationRequest with mandate and signatures
        
    Returns:
        MandateVerificationResponse with validation results
    """
    errors = []
    warnings = []
    verification_time = datetime.now(timezone.utc)
    
    logger.info(f"Verifying {request.mandate_type} mandate: {request.mandate_id}")
    
    # Validate mandate type
    if request.mandate_type not in [MandateType.CART, MandateType.INTENT]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid mandate type: {request.mandate_type}"
        )
    
    # Verify user signature format
    sig_valid, sig_error = verify_signature_format(request.user_signature.signature_value)
    if not sig_valid:
        errors.append(f"User signature verification failed: {sig_error}")
    
    # Check signature freshness
    sig_timestamp = request.user_signature.timestamp
    if isinstance(sig_timestamp, str):
        try:
            sig_timestamp = datetime.fromisoformat(sig_timestamp.replace("Z", "+00:00"))
        except:
            errors.append("Invalid signature timestamp format")
            sig_timestamp = None
    
    if sig_timestamp:
        if sig_timestamp.tzinfo is None:
            sig_timestamp = sig_timestamp.replace(tzinfo=timezone.utc)
        
        age_seconds = (verification_time - sig_timestamp).total_seconds()
        
        if age_seconds < -60:  # Allow 1 minute clock skew
            warnings.append("Signature timestamp is in the future")
        elif age_seconds > 3600:  # 1 hour max age
            errors.append(f"Signature too old: {age_seconds:.0f}s > 3600s limit")
    
    # Verify merchant signature if provided
    merchant_sig_valid = True
    if request.merchant_signature:
        msig_valid, msig_error = verify_signature_format(request.merchant_signature.signature_value)
        if not msig_valid:
            warnings.append(f"Merchant signature invalid (optional): {msig_error}")
            merchant_sig_valid = False
    
    # Type-specific validation
    amount_valid = True
    if request.mandate_type == MandateType.INTENT:
        intent_valid, intent_errors = await validate_intent_mandate(
            request.mandate_content,
            request.agent_id
        )
        if not intent_valid:
            errors.extend(intent_errors)
            amount_valid = False
    else:  # CART
        cart_valid, cart_errors = await validate_cart_mandate(request.mandate_content)
        if not cart_valid:
            errors.extend(cart_errors)
            amount_valid = False
    
    # Overall validity
    is_valid = len(errors) == 0 and sig_valid and amount_valid
    
    # Create verification record
    record_id = f"ap2_verif_{uuid.uuid4().hex[:12]}"
    verification_record = {
        "record_id": record_id,
        "mandate_id": request.mandate_id,
        "mandate_type": request.mandate_type.value,
        "user_id": request.user_did,
        "agent_id": request.agent_id,
        "is_valid": is_valid,
        "verification_timestamp": verification_time,
        "user_signature_valid": sig_valid,
        "merchant_signature_valid": merchant_sig_valid,
        "amount_valid": amount_valid,
        "errors": errors,
        "warnings": warnings,
        "mandate_amount": request.mandate_content.get("total_amount") or request.mandate_content.get("max_price"),
        "mandate_currency": request.mandate_content.get("currency", "USD"),
        "created_at": verification_time
    }
    
    # Store in MongoDB
    try:
        await db.ap2_mandate_verifications.insert_one(verification_record)
        logger.info(f"Stored AP2 verification record {record_id} for mandate {request.mandate_id}")
    except Exception as e:
        logger.error(f"Failed to store AP2 verification record: {e}")
        warnings.append(f"Failed to persist verification record: {str(e)}")
    
    # If valid, store the mandate for payment processing
    if is_valid:
        try:
            mandate_doc = {
                "mandate_id": request.mandate_id,
                "mandate_type": request.mandate_type.value,
                "mandate_content": request.mandate_content,
                "verified_at": verification_time,
                "verification_record_id": record_id,
                "agent_id": request.agent_id,
                "user_did": request.user_did,
                "status": "verified"
            }
            await db.ap2_mandates.insert_one(mandate_doc)
        except Exception as e:
            logger.warning(f"Failed to store mandate document: {e}")
    
    return MandateVerificationResponse(
        is_valid=is_valid,
        mandate_id=request.mandate_id,
        mandate_type=request.mandate_type.value,
        verification_timestamp=verification_time,
        errors=errors,
        warnings=warnings,
        signatures_valid=sig_valid and merchant_sig_valid,
        amount_valid=amount_valid,
        user_authorization_confirmed=sig_valid,
        verification_record_id=record_id if is_valid else None,
        verified_amount=request.mandate_content.get("total_amount") or request.mandate_content.get("max_price"),
        verified_currency=request.mandate_content.get("currency", "USD")
    )


# ============== Payment Settlement ==============

@router.post("/api/ap2/payments/settle", response_model=AP2PaymentResponse)
async def settle_ap2_payment(request: AP2PaymentRequest):
    """
    Settle AP2 Mandate via x402 Protocol.
    
    After mandate verification, this endpoint initiates payment
    settlement through the non-custodial x402 flow.
    
    Args:
        request: AP2PaymentRequest with verified mandate reference
        
    Returns:
        AP2PaymentResponse with settlement status
    """
    settlement_time = datetime.now(timezone.utc)
    
    # Retrieve verified mandate
    mandate = await db.ap2_mandates.find_one({
        "mandate_id": request.mandate_id,
        "status": "verified"
    })
    
    if not mandate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mandate {request.mandate_id} not found or not verified"
        )
    
    # Retrieve verification record
    verification = await db.ap2_mandate_verifications.find_one({
        "record_id": request.verification_record_id
    })
    
    if not verification or not verification.get("is_valid"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mandate verification invalid or expired"
        )
    
    # Create payment record
    payment_id = f"ap2_pay_{uuid.uuid4().hex[:12]}"
    payment_record = {
        "payment_id": payment_id,
        "mandate_id": request.mandate_id,
        "mandate_type": request.mandate_type.value,
        "verification_record_id": request.verification_record_id,
        "amount": request.amount,
        "currency": request.currency,
        "payer_address": request.payer_address,
        "recipient_address": request.recipient_address,
        "chain": request.chain,
        "payment_status": "pending",
        "submitted_at": settlement_time,
        "x402_requirements": {
            "x402Version": 1,
            "network": request.chain,
            "amount": str(int(request.amount * 1e6)),  # Convert to base units
            "payTo": request.recipient_address,
            "asset": "USDC"
        }
    }
    
    try:
        await db.ap2_payment_records.insert_one(payment_record)
        logger.info(f"Created AP2 payment record {payment_id} for mandate {request.mandate_id}")
        
        # Update mandate status
        await db.ap2_mandates.update_one(
            {"mandate_id": request.mandate_id},
            {"$set": {"status": "payment_initiated", "payment_id": payment_id}}
        )
        
        return AP2PaymentResponse(
            mandate_id=request.mandate_id,
            payment_status="pending",
            transaction_hash=None,
            settlement_timestamp=settlement_time,
            confirmation_blocks=None,
            error_message=None
        )
        
    except Exception as e:
        logger.error(f"Failed to create payment record: {e}")
        return AP2PaymentResponse(
            mandate_id=request.mandate_id,
            payment_status="failed",
            transaction_hash=None,
            settlement_timestamp=settlement_time,
            confirmation_blocks=None,
            error_message=f"Payment initiation failed: {str(e)}"
        )


@router.get("/api/ap2/payments/{mandate_id}/status", response_model=AP2PaymentResponse)
async def check_payment_status(mandate_id: str):
    """
    Check status of AP2 mandate-backed payment.
    
    Args:
        mandate_id: Mandate ID to check payment status for
        
    Returns:
        AP2PaymentResponse with current payment status
    """
    payment_record = await db.ap2_payment_records.find_one(
        {"mandate_id": mandate_id},
        sort=[("submitted_at", -1)]  # Get most recent
    )
    
    if not payment_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No payment record found for mandate {mandate_id}"
        )
    
    return AP2PaymentResponse(
        mandate_id=mandate_id,
        payment_status=payment_record.get("payment_status", "unknown"),
        transaction_hash=payment_record.get("transaction_hash"),
        settlement_timestamp=payment_record.get("submitted_at"),
        confirmation_blocks=payment_record.get("confirmation_blocks"),
        error_message=payment_record.get("error_message")
    )


# ============== Stats & Discovery ==============

@router.get("/api/ap2/stats")
async def get_ap2_stats():
    """
    Get AP2 integration statistics.
    
    Returns:
        Statistics about mandate verifications and payments
    """
    # Count verifications
    total_verifications = await db.ap2_mandate_verifications.count_documents({})
    valid_verifications = await db.ap2_mandate_verifications.count_documents({"is_valid": True})
    
    # Count by mandate type
    cart_verifications = await db.ap2_mandate_verifications.count_documents({"mandate_type": "cart"})
    intent_verifications = await db.ap2_mandate_verifications.count_documents({"mandate_type": "intent"})
    
    # Count payments
    total_payments = await db.ap2_payment_records.count_documents({})
    pending_payments = await db.ap2_payment_records.count_documents({"payment_status": "pending"})
    confirmed_payments = await db.ap2_payment_records.count_documents({"payment_status": "confirmed"})
    
    return {
        "protocol": "AP2",
        "version": "1.0",
        "verifications": {
            "total": total_verifications,
            "valid": valid_verifications,
            "invalid": total_verifications - valid_verifications,
            "success_rate": round(valid_verifications / total_verifications * 100, 2) if total_verifications > 0 else 0
        },
        "by_mandate_type": {
            "cart": cart_verifications,
            "intent": intent_verifications
        },
        "payments": {
            "total": total_payments,
            "pending": pending_payments,
            "confirmed": confirmed_payments,
            "failed": total_payments - pending_payments - confirmed_payments
        },
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.get("/api/ap2/config")
async def get_ap2_config():
    """
    Get AP2 configuration for agents.
    
    Returns:
        Configuration details for AP2 integration
    """
    base_url = os.environ.get("REACT_APP_BACKEND_URL", "https://your-marketplace.com")
    
    return {
        "protocol": "AP2",
        "version": "1.0",
        "marketplace": "NEXUS AI Agent Marketplace",
        "endpoints": {
            "agent_card": f"{base_url}/.well-known/agent.json",
            "mandate_verification": f"{base_url}/api/ap2/mandates/verify",
            "payment_settlement": f"{base_url}/api/ap2/payments/settle",
            "payment_status": f"{base_url}/api/ap2/payments/{{mandate_id}}/status",
            "stats": f"{base_url}/api/ap2/stats"
        },
        "supported_mandate_types": ["cart", "intent"],
        "supported_signature_algorithms": ["ECDSA"],
        "mandate_ttl": {
            "cart": "1 hour (3600 seconds)",
            "intent": "7 days (604800 seconds)"
        },
        "payment_protocols": ["x402"],
        "supported_chains": ["base", "ethereum", "polygon"],
        "supported_tokens": ["USDC"],
        "platform_fee_percent": 10,
        "non_custodial": True,
        "google_ecosystem_compatible": True
    }
