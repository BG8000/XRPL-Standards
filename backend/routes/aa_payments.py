"""
Account Abstraction Payment Routes - AI Agent On-Chain Execution

API endpoints for:
- Agent wallet management (Privy)
- Gas-abstracted payments (Gelato)
- UserOperation tracking
- Payment history

P1 Scope: Single-network, gas-abstracted, K8s compatible
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from services.aa_payments import get_aa_payment_service
from services.privy_wallets import get_privy_wallets_service
from services.gelato_bundler import get_gelato_bundler_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/aa", tags=["Account Abstraction Payments"])


# Request/Response Models
class CreateWalletRequest(BaseModel):
    agent_id: str = Field(..., description="Unique agent identifier")
    agent_name: str = Field(..., description="Human-readable agent name")
    chain_type: str = Field(default="ethereum", description="Blockchain type")


class ExecutePaymentRequest(BaseModel):
    agent_id: str = Field(..., description="Agent making the payment")
    service_id: str = Field(..., description="Service being paid for")
    amount_usd: float = Field(..., gt=0, description="Amount in USD")
    provider_address: str = Field(..., description="Provider's wallet address")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Additional metadata")


class GasEstimateRequest(BaseModel):
    sender: str = Field(..., description="Smart account address")
    to: str = Field(..., description="Target contract address")
    data: str = Field(default="0x", description="Call data")
    value: str = Field(default="0", description="ETH value in wei")


# Status Endpoints
@router.get("/status")
async def get_aa_status():
    """
    Get Account Abstraction payment service status.
    
    Returns the status of all AA components:
    - Privy Server Wallets
    - Gelato Bundler
    - Gelato Paymaster
    """
    service = get_aa_payment_service()
    return await service.get_status()


@router.get("/chains")
async def get_supported_chains():
    """
    Get list of supported chains for AA payments.
    """
    bundler = get_gelato_bundler_service()
    chains = await bundler.get_supported_chains()
    return {
        "chains": chains,
        "default_chain_id": bundler.default_chain_id
    }


# Agent Wallet Endpoints
@router.post("/agents/wallets")
async def create_agent_wallet(request: CreateWalletRequest):
    """
    Create a new wallet for an AI agent.
    
    The wallet is created via Privy Server Wallets and can be used
    for signing transactions without exposing private keys.
    """
    service = get_aa_payment_service()
    
    if not service.privy.is_enabled:
        raise HTTPException(
            status_code=503,
            detail="Privy wallet service not configured. Set PRIVY_APP_ID and PRIVY_APP_SECRET."
        )
    
    try:
        result = await service.create_agent_wallet(
            request.agent_id,
            request.agent_name,
            request.chain_type
        )
        return result
    except Exception as e:
        logger.error(f"Failed to create agent wallet: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agents/wallets")
async def list_agent_wallets(
    agent_id: Optional[str] = Query(None, description="Filter by agent ID"),
    limit: int = Query(50, ge=1, le=100)
):
    """
    List wallets for AI agents.
    """
    privy = get_privy_wallets_service()
    wallets = await privy.list_agent_wallets(agent_id, limit)
    return {
        "wallets": wallets,
        "count": len(wallets)
    }


@router.get("/agents/{agent_id}/wallet")
async def get_agent_wallet(agent_id: str, chain_type: str = "ethereum"):
    """
    Get wallet details for a specific agent.
    """
    privy = get_privy_wallets_service()
    wallet = await privy.get_wallet_by_agent(agent_id, chain_type)
    
    if not wallet:
        raise HTTPException(
            status_code=404,
            detail=f"No wallet found for agent {agent_id}"
        )
    
    return wallet


@router.get("/agents/{agent_id}/balance")
async def get_agent_balance(agent_id: str, chain_type: str = "ethereum"):
    """
    Get wallet balance for an agent.
    """
    privy = get_privy_wallets_service()
    
    if not privy.is_enabled:
        raise HTTPException(
            status_code=503,
            detail="Privy wallet service not configured"
        )
    
    wallet = await privy.get_wallet_by_agent(agent_id, chain_type)
    if not wallet:
        raise HTTPException(
            status_code=404,
            detail=f"No wallet found for agent {agent_id}"
        )
    
    try:
        balance = await privy.get_wallet_balance(
            wallet["privy_wallet_id"],
            chain_type
        )
        return {
            "agent_id": agent_id,
            "wallet_address": wallet["wallet_address"],
            **balance
        }
    except Exception as e:
        logger.error(f"Failed to get balance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Payment Endpoints
@router.post("/payments/execute")
async def execute_payment(request: ExecutePaymentRequest):
    """
    Execute a gas-abstracted payment from an AI agent.
    
    This endpoint:
    1. Gets the agent's wallet
    2. Builds a UserOperation for USDC transfer
    3. Gets gas sponsorship from Gelato Paymaster
    4. Signs via Privy
    5. Submits via Gelato Bundler
    
    The agent doesn't need ETH for gas - it's sponsored.
    """
    service = get_aa_payment_service()
    
    if not service.is_enabled:
        status = await service.get_status()
        raise HTTPException(
            status_code=503,
            detail={
                "error": "Account Abstraction payments not fully configured",
                "components": status["components"]
            }
        )
    
    try:
        result = await service.execute_payment(
            agent_id=request.agent_id,
            service_id=request.service_id,
            amount_usd=request.amount_usd,
            provider_address=request.provider_address,
            metadata=request.metadata
        )
        
        if result.get("error"):
            raise HTTPException(status_code=400, detail=result)
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Payment execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/payments/{user_op_hash}")
async def get_payment_status(user_op_hash: str):
    """
    Get the status of an AA payment by UserOperation hash.
    """
    service = get_aa_payment_service()
    
    try:
        result = await service.get_payment_status(user_op_hash)
        return result
    except Exception as e:
        logger.error(f"Failed to get payment status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agents/{agent_id}/payments")
async def list_agent_payments(
    agent_id: str,
    limit: int = Query(20, ge=1, le=100)
):
    """
    List payments made by an agent.
    """
    service = get_aa_payment_service()
    payments = await service.list_agent_payments(agent_id, limit)
    return {
        "agent_id": agent_id,
        "payments": payments,
        "count": len(payments)
    }


# Gas Estimation Endpoints
@router.post("/gas/estimate")
async def estimate_gas(request: GasEstimateRequest):
    """
    Estimate gas for a UserOperation without submitting.
    
    Returns preVerificationGas, verificationGasLimit, and callGasLimit.
    """
    bundler = get_gelato_bundler_service()
    
    if not bundler.is_enabled:
        raise HTTPException(
            status_code=503,
            detail="Gelato bundler service not configured"
        )
    
    user_operation = {
        "sender": request.sender,
        "nonce": "0x0",
        "initCode": "0x",
        "callData": request.data,
        "callGasLimit": "0x30d40",
        "verificationGasLimit": "0x30d40",
        "preVerificationGas": "0x5208",
        "maxFeePerGas": "0x3b9aca00",
        "maxPriorityFeePerGas": "0x3b9aca00",
        "paymasterAndData": "0x",
        "signature": "0x" + "0" * 130
    }
    
    try:
        result = await bundler.estimate_user_operation_gas(user_operation)
        return result
    except Exception as e:
        logger.error(f"Gas estimation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/gas/tank")
async def get_gas_tank_status():
    """
    Get Gelato Gas Tank balance and status.
    """
    bundler = get_gelato_bundler_service()
    
    if not bundler.is_enabled:
        return {
            "enabled": False,
            "message": "Gelato bundler not configured"
        }
    
    return await bundler.get_gas_tank_balance()


# Integration Info Endpoint
@router.get("/integration-guide")
async def get_integration_guide():
    """
    Get integration guide for AI agents to use AA payments.
    """
    service = get_aa_payment_service()
    status = await service.get_status()
    
    return {
        "title": "Account Abstraction Payments for AI Agents",
        "description": "Gas-abstracted on-chain payments without requiring ETH for gas",
        "status": status,
        "sdk_usage": {
            "python": """
from nexus_sdk import NexusClient

# Initialize client
client = NexusClient(api_key="your_api_key")

# Create agent wallet (one-time)
wallet = client.aa.create_wallet(
    agent_id="my_agent_001",
    agent_name="Trading Bot"
)

# Execute payment (gas-free!)
payment = client.aa.execute_payment(
    agent_id="my_agent_001",
    service_id="svc_translation_api",
    amount_usd=0.50,
    provider_address="0x..."
)

# Check status
status = client.aa.get_payment_status(payment.user_op_hash)
""",
            "javascript": """
import { NexusClient } from '@nexus/aimarket-sdk';

// Initialize client
const client = new NexusClient({ apiKey: 'your_api_key' });

// Create agent wallet (one-time)
const wallet = await client.aa.createWallet({
    agentId: 'my_agent_001',
    agentName: 'Trading Bot'
});

// Execute payment (gas-free!)
const payment = await client.aa.executePayment({
    agentId: 'my_agent_001',
    serviceId: 'svc_translation_api',
    amountUsd: 0.50,
    providerAddress: '0x...'
});

// Check status
const status = await client.aa.getPaymentStatus(payment.userOpHash);
"""
        },
        "api_endpoints": {
            "create_wallet": "POST /api/aa/agents/wallets",
            "execute_payment": "POST /api/aa/payments/execute",
            "get_status": "GET /api/aa/payments/{user_op_hash}",
            "list_payments": "GET /api/aa/agents/{agent_id}/payments"
        },
        "benefits": [
            "No ETH required for gas - payments are sponsored",
            "Server-side signing - no wallet exposure",
            "Works in K8s environments - all REST APIs",
            "Automatic fee splitting (90/10)",
            "Multi-chain support coming in P2"
        ],
        "requirements": {
            "for_agents": "Fund agent wallet with USDC on Base Sepolia",
            "for_platform": "Configure Gelato Gas Tank for sponsorship"
        }
    }
