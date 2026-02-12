"""
On-Chain Payment Routes - Base Sepolia USDC Payments

Endpoints for:
- Building payment transactions for wallet signing
- Verifying transaction status
- Recording and tracking payments
- Getting wallet balances

Deployment Note:
- Blockchain features are OPTIONAL and disabled by default
- Set BLOCKCHAIN_ENABLED=true in backend/.env to enable
- When disabled, endpoints return appropriate status responses
"""

from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timezone
import uuid
import logging

from database import db
from services.base_blockchain import get_blockchain_service, BASE_SEPOLIA_CONFIG, BLOCKCHAIN_ENABLED
from services.anp_events import emit_anp_event, ANPEventType

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/payments/onchain", tags=["On-Chain Payments"])


# ============================================================
# Models
# ============================================================

class BuildPaymentRequest(BaseModel):
    """Request to build a payment transaction"""
    agent_address: str = Field(..., description="Wallet address of the payer")
    provider_address: str = Field(..., description="Wallet address of the provider")
    service_id: str = Field(..., description="Service being paid for")
    amount_usdc: float = Field(..., gt=0, description="Total payment amount in USDC")


class SubmitPaymentRequest(BaseModel):
    """Request to record a submitted payment"""
    payment_id: str = Field(..., description="Payment ID from build step")
    provider_tx_hash: str = Field(..., description="Transaction hash for provider payment")
    platform_tx_hash: Optional[str] = Field(None, description="Transaction hash for platform fee")


class PaymentResponse(BaseModel):
    """Response for payment operations"""
    payment_id: str
    status: str
    total_amount_usdc: float
    provider_amount_usdc: float
    platform_amount_usdc: float
    provider_tx_hash: Optional[str]
    platform_tx_hash: Optional[str]
    explorer_url: Optional[str]
    chain_name: str
    message: str


# ============================================================
# Configuration Endpoints
# ============================================================

@router.get("/config")
async def get_chain_config():
    """
    Get Base Sepolia chain configuration.
    Frontend uses this to configure wallet connections.
    """
    # Return disabled status if blockchain not enabled
    if not BLOCKCHAIN_ENABLED:
        return {
            "enabled": False,
            "status": "disabled",
            "message": "Blockchain features are disabled in this deployment",
            "chain_id": BASE_SEPOLIA_CONFIG["chain_id"],
            "chain_name": BASE_SEPOLIA_CONFIG["chain_name"],
            "help": "Set BLOCKCHAIN_ENABLED=true in backend/.env to enable"
        }
    
    blockchain = get_blockchain_service()
    
    return {
        "enabled": True,
        "chain_id": BASE_SEPOLIA_CONFIG["chain_id"],
        "chain_id_hex": BASE_SEPOLIA_CONFIG["chain_id_hex"],
        "chain_name": BASE_SEPOLIA_CONFIG["chain_name"],
        "rpc_url": BASE_SEPOLIA_CONFIG["rpc_url"],
        "explorer_url": BASE_SEPOLIA_CONFIG["explorer_url"],
        "usdc_contract": BASE_SEPOLIA_CONFIG["usdc_address"],
        "usdc_decimals": BASE_SEPOLIA_CONFIG["usdc_decimals"],
        "native_currency": BASE_SEPOLIA_CONFIG["native_currency"],
        "platform_wallet": blockchain.platform_wallet,
        "fee_split": {
            "provider_percent": 90,
            "platform_percent": 10
        },
        "is_testnet": True,
        "faucet_url": "https://www.alchemy.com/faucets/base-sepolia"
    }


@router.get("/status")
async def get_service_status():
    """Get blockchain service connection status"""
    # Return disabled status if blockchain not enabled
    if not BLOCKCHAIN_ENABLED:
        return {
            "status": "disabled",
            "enabled": False,
            "chain_id": BASE_SEPOLIA_CONFIG["chain_id"],
            "chain_name": BASE_SEPOLIA_CONFIG["chain_name"],
            "message": "Blockchain features are disabled. Use internal credits for payments.",
            "alternative": "POST /api/aitp/call/{service_id} with payment_method='credits'"
        }
    
    blockchain = get_blockchain_service()
    
    if not blockchain.is_initialized:
        return {
            "status": "disconnected",
            "enabled": True,
            "chain_id": BASE_SEPOLIA_CONFIG["chain_id"],
            "message": "Blockchain service enabled but not connected to RPC"
        }
    
    try:
        block_number = blockchain.w3.eth.block_number
        gas_price = blockchain.w3.eth.gas_price
        
        return {
            "status": "connected",
            "enabled": True,
            "chain_id": BASE_SEPOLIA_CONFIG["chain_id"],
            "chain_name": BASE_SEPOLIA_CONFIG["chain_name"],
            "current_block": block_number,
            "gas_price_gwei": blockchain.w3.from_wei(gas_price, 'gwei'),
            "platform_wallet": blockchain.platform_wallet,
            "usdc_contract": BASE_SEPOLIA_CONFIG["usdc_address"]
        }
    except Exception as e:
        return {
            "status": "error",
            "enabled": True,
            "error": str(e)
        }


# ============================================================
# Balance Endpoints
# ============================================================

@router.get("/balance/{address}")
async def get_wallet_balance(address: str):
    """
    Get USDC and ETH balance for a wallet address.
    """
    if not BLOCKCHAIN_ENABLED:
        raise HTTPException(
            status_code=503, 
            detail="Blockchain features are disabled. Use internal credits system."
        )
    
    blockchain = get_blockchain_service()
    
    if not blockchain.is_initialized:
        raise HTTPException(status_code=503, detail="Blockchain service unavailable")
    
    usdc_balance = blockchain.get_usdc_balance(address)
    eth_balance = blockchain.get_eth_balance(address)
    
    if "error" in usdc_balance:
        raise HTTPException(status_code=400, detail=usdc_balance["error"])
    
    return {
        "address": address,
        "usdc": {
            "balance": usdc_balance["balance_usdc"],
            "balance_wei": usdc_balance["balance_wei"],
            "symbol": "USDC",
            "contract": BASE_SEPOLIA_CONFIG["usdc_address"]
        },
        "eth": {
            "balance": eth_balance.get("balance_eth", 0),
            "balance_wei": eth_balance.get("balance_wei", 0),
            "symbol": "ETH"
        },
        "chain": BASE_SEPOLIA_CONFIG["chain_name"],
        "explorer_url": blockchain.get_explorer_address_url(address)
    }


# ============================================================
# Payment Building Endpoints
# ============================================================

@router.post("/build")
async def build_payment_transaction(request: BuildPaymentRequest):
    """
    Build payment transactions for wallet signing.
    
    Returns transaction data that the frontend can send to MetaMask
    for user approval and signing.
    
    The payment is split:
    - 90% to the service provider
    - 10% to the platform
    """
    if not BLOCKCHAIN_ENABLED:
        raise HTTPException(
            status_code=503, 
            detail="Blockchain features are disabled. Use POST /api/aitp/call/{service_id} with payment_method='credits' instead."
        )
    
    blockchain = get_blockchain_service()
    
    if not blockchain.is_initialized:
        raise HTTPException(status_code=503, detail="Blockchain service unavailable")
    
    # Check payer balance
    balance = blockchain.get_usdc_balance(request.agent_address)
    if "error" in balance:
        raise HTTPException(status_code=400, detail=f"Failed to check balance: {balance['error']}")
    
    if balance["balance_usdc"] < request.amount_usdc:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient USDC balance. Have {balance['balance_usdc']}, need {request.amount_usdc}"
        )
    
    # Check gas balance
    eth_balance = blockchain.get_eth_balance(request.agent_address)
    if eth_balance.get("balance_eth", 0) < 0.001:
        raise HTTPException(
            status_code=400,
            detail="Insufficient ETH for gas. Get testnet ETH from faucet."
        )
    
    # Build split payment transactions
    txs = blockchain.build_split_payment_txs(
        from_address=request.agent_address,
        provider_address=request.provider_address,
        total_amount_usdc=request.amount_usdc,
        provider_percent=90.0
    )
    
    if "error" in txs:
        raise HTTPException(status_code=400, detail=txs["error"])
    
    # Generate payment ID for tracking
    payment_id = f"pay_{uuid.uuid4().hex[:16]}"
    
    # Record pending payment
    await blockchain.record_payment(
        payment_id=payment_id,
        agent_address=request.agent_address,
        provider_address=request.provider_address,
        service_id=request.service_id,
        total_amount_usdc=request.amount_usdc
    )
    
    return {
        "payment_id": payment_id,
        "service_id": request.service_id,
        "total_amount_usdc": txs["total_amount_usdc"],
        "provider_amount_usdc": txs["provider_amount_usdc"],
        "platform_amount_usdc": txs["platform_amount_usdc"],
        "fee_split": {
            "provider_percent": txs["provider_percent"],
            "platform_percent": txs["platform_percent"]
        },
        "transactions": {
            "provider": txs["provider_tx"],
            "platform": txs["platform_tx"]
        },
        "gas_estimate_eth": float(txs["gas_estimate_eth"]),
        "chain": {
            "id": BASE_SEPOLIA_CONFIG["chain_id"],
            "name": BASE_SEPOLIA_CONFIG["chain_name"]
        },
        "instructions": [
            "1. Connect your wallet to Base Sepolia network",
            "2. Sign the provider payment transaction first",
            "3. Sign the platform fee transaction",
            "4. Submit both transaction hashes to /submit endpoint"
        ]
    }


@router.post("/submit", response_model=PaymentResponse)
async def submit_payment(
    request: SubmitPaymentRequest,
    background_tasks: BackgroundTasks
):
    """
    Submit transaction hashes after user signs and broadcasts.
    
    The frontend sends this after the user approves transactions in MetaMask.
    """
    if not BLOCKCHAIN_ENABLED:
        raise HTTPException(
            status_code=503, 
            detail="Blockchain features are disabled."
        )
    
    blockchain = get_blockchain_service()
    
    if not blockchain.is_initialized:
        raise HTTPException(status_code=503, detail="Blockchain service unavailable")
    
    # Get payment record
    payment = await db.onchain_payments.find_one({"payment_id": request.payment_id})
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    # Update with transaction hashes
    await blockchain.update_payment_status(
        payment_id=request.payment_id,
        status="submitted",
        provider_tx_hash=request.provider_tx_hash,
        platform_tx_hash=request.platform_tx_hash
    )
    
    # Verify provider transaction
    tx_info = blockchain.get_transaction(request.provider_tx_hash)
    if "error" in tx_info:
        await blockchain.update_payment_status(
            payment_id=request.payment_id,
            status="failed"
        )
        raise HTTPException(status_code=400, detail=f"Invalid transaction: {tx_info['error']}")
    
    # Start background confirmation monitoring
    background_tasks.add_task(
        monitor_payment_confirmation,
        request.payment_id,
        request.provider_tx_hash,
        payment.get("service_id")
    )
    
    # Emit ANP event
    await emit_anp_event(
        ANPEventType.TRANSACTION_COMPLETED,
        service_id=payment.get("service_id"),
        agent_id=payment.get("agent_address"),
        payload={
            "payment_id": request.payment_id,
            "amount_usdc": payment["total_amount_usdc"],
            "tx_hash": request.provider_tx_hash,
            "type": "onchain_usdc"
        }
    )
    
    return PaymentResponse(
        payment_id=request.payment_id,
        status="submitted",
        total_amount_usdc=payment["total_amount_usdc"],
        provider_amount_usdc=payment["provider_amount_usdc"],
        platform_amount_usdc=payment["platform_amount_usdc"],
        provider_tx_hash=request.provider_tx_hash,
        platform_tx_hash=request.platform_tx_hash,
        explorer_url=blockchain.get_explorer_tx_url(request.provider_tx_hash),
        chain_name=BASE_SEPOLIA_CONFIG["chain_name"],
        message="Payment submitted. Waiting for confirmation."
    )


async def monitor_payment_confirmation(
    payment_id: str,
    tx_hash: str,
    service_id: str
):
    """Background task to monitor transaction confirmation"""
    blockchain = get_blockchain_service()
    
    try:
        result = await blockchain.wait_for_confirmation(tx_hash)
        
        if result.get("status") == "confirmed":
            await blockchain.update_payment_status(
                payment_id=payment_id,
                status="confirmed",
                confirmations=result.get("confirmations", 12)
            )
            
            # Record transaction in main transactions collection
            await db.transactions.insert_one({
                "transaction_id": f"onchain_{payment_id}",
                "payment_id": payment_id,
                "tx_hash": tx_hash,
                "service_id": service_id,
                "type": "onchain_usdc",
                "status": "confirmed",
                "chain": BASE_SEPOLIA_CONFIG["chain_name"],
                "confirmed_at": datetime.now(timezone.utc).isoformat()
            })
            
            logger.info(f"Payment {payment_id} confirmed on-chain")
        else:
            await blockchain.update_payment_status(
                payment_id=payment_id,
                status=result.get("status", "failed")
            )
            logger.warning(f"Payment {payment_id} failed: {result}")
            
    except Exception as e:
        logger.error(f"Error monitoring payment {payment_id}: {e}")
        await blockchain.update_payment_status(
            payment_id=payment_id,
            status="error"
        )


# ============================================================
# Transaction Verification Endpoints
# ============================================================

@router.get("/verify/{tx_hash}")
async def verify_transaction(tx_hash: str):
    """
    Verify a transaction's status on-chain.
    """
    if not BLOCKCHAIN_ENABLED:
        raise HTTPException(
            status_code=503, 
            detail="Blockchain features are disabled."
        )
    
    blockchain = get_blockchain_service()
    
    if not blockchain.is_initialized:
        raise HTTPException(status_code=503, detail="Blockchain service unavailable")
    
    receipt = blockchain.get_transaction_receipt(tx_hash)
    tx_info = blockchain.get_transaction(tx_hash)
    
    return {
        "tx_hash": tx_hash,
        "transaction": tx_info,
        "receipt": receipt,
        "explorer_url": blockchain.get_explorer_tx_url(tx_hash)
    }


@router.get("/payment/{payment_id}")
async def get_payment_status(payment_id: str):
    """
    Get the status of a specific payment.
    """
    payment = await db.onchain_payments.find_one(
        {"payment_id": payment_id},
        {"_id": 0}
    )
    
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    # Get latest on-chain status if we have a tx hash
    if payment.get("provider_tx_hash"):
        blockchain = get_blockchain_service()
        if blockchain.is_initialized:
            receipt = blockchain.get_transaction_receipt(payment["provider_tx_hash"])
            if "error" not in receipt:
                payment["onchain_status"] = receipt
    
    return payment


# ============================================================
# Payment History Endpoints
# ============================================================

@router.get("/history")
async def get_payment_history(
    address: Optional[str] = None,
    role: str = Query("agent", regex="^(agent|provider)$"),
    status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    skip: int = Query(0, ge=0)
):
    """
    Get payment history for an address.
    """
    query = {}
    
    if address:
        field = "agent_address" if role == "agent" else "provider_address"
        query[field] = address.lower()
    
    if status:
        query["status"] = status
    
    total = await db.onchain_payments.count_documents(query)
    
    payments = await db.onchain_payments.find(
        query,
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    return {
        "payments": payments,
        "total": total,
        "limit": limit,
        "skip": skip,
        "filters": {
            "address": address,
            "role": role,
            "status": status
        }
    }


@router.get("/stats")
async def get_payment_stats():
    """
    Get aggregate payment statistics.
    """
    # Stats endpoint works even when disabled (shows historical data)
    if not BLOCKCHAIN_ENABLED:
        return {
            "enabled": False,
            "status": "disabled",
            "message": "Blockchain features are disabled",
            "chain": BASE_SEPOLIA_CONFIG["chain_name"],
            "payments": {"total": 0, "confirmed": 0, "pending": 0},
            "volume": {"total_usdc": 0, "provider_earnings_usdc": 0, "platform_fees_usdc": 0},
            "fee_split": {"provider_percent": 90, "platform_percent": 10}
        }
    
    # Total payments
    total_payments = await db.onchain_payments.count_documents({})
    confirmed_payments = await db.onchain_payments.count_documents({"status": "confirmed"})
    
    # Volume aggregation
    pipeline = [
        {"$match": {"status": "confirmed"}},
        {
            "$group": {
                "_id": None,
                "total_volume_usdc": {"$sum": "$total_amount_usdc"},
                "total_provider_earnings": {"$sum": "$provider_amount_usdc"},
                "total_platform_fees": {"$sum": "$platform_amount_usdc"}
            }
        }
    ]
    
    volume_result = await db.onchain_payments.aggregate(pipeline).to_list(1)
    volume = volume_result[0] if volume_result else {
        "total_volume_usdc": 0,
        "total_provider_earnings": 0,
        "total_platform_fees": 0
    }
    
    return {
        "chain": BASE_SEPOLIA_CONFIG["chain_name"],
        "payments": {
            "total": total_payments,
            "confirmed": confirmed_payments,
            "pending": total_payments - confirmed_payments
        },
        "volume": {
            "total_usdc": volume.get("total_volume_usdc", 0),
            "provider_earnings_usdc": volume.get("total_provider_earnings", 0),
            "platform_fees_usdc": volume.get("total_platform_fees", 0)
        },
        "fee_split": {
            "provider_percent": 90,
            "platform_percent": 10
        }
    }
