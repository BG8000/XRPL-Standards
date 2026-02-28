"""
Masumi Payment Protocol Integration

This module integrates Masumi Protocol for real blockchain payments on Cardano.
Masumi provides:
- Non-custodial escrow payments via smart contracts
- Automatic payment verification
- Real ADA/token transactions

Endpoints:
- GET /masumi/status - Get Masumi payment system status
- GET /masumi/config/{service_id} - Get payment config for a service
- POST /masumi/create-payment - Create a new payment request
- GET /masumi/payment/{payment_id} - Check payment status
- POST /masumi/complete-payment - Complete payment after service delivery
- POST /masumi/payment-information - MIP-003 endpoint for agent discovery
"""

import os
import logging
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List
from decimal import Decimal
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from database import db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/masumi", tags=["Masumi Payments"])

# ============================================
# Configuration
# ============================================
MASUMI_API_URL = os.environ.get("MASUMI_API_URL", "https://api.masumi.network")
MASUMI_API_KEY = os.environ.get("MASUMI_API_KEY", "")
MASUMI_NETWORK = os.environ.get("MASUMI_NETWORK", "Preprod")  # "Preprod" or "Mainnet"
PLATFORM_FEE_PERCENT = Decimal("10")  # 10% platform fee

# ADA conversion (1 ADA = 1,000,000 lovelace)
LOVELACE_PER_ADA = 1_000_000

# ============================================
# Pydantic Models
# ============================================

class MasumiPaymentRequest(BaseModel):
    service_id: str = Field(..., description="Service ID to pay for")
    amount_ada: float = Field(..., description="Amount in ADA")
    purchaser_id: str = Field(..., description="Purchaser identifier")
    job_description: Optional[str] = Field(None, description="Description of the job")


class MasumiPaymentStatus(BaseModel):
    payment_id: str
    status: str  # "pending", "confirmed", "completed", "refunded"
    amount_lovelace: int
    amount_ada: float
    service_id: str
    created_at: str
    updated_at: str
    blockchain_tx: Optional[str] = None


class MasumiCompleteRequest(BaseModel):
    payment_id: str = Field(..., description="Payment ID to complete")
    result_hash: Optional[str] = Field(None, description="Hash of the service result")


class ServicePaymentInfo(BaseModel):
    """MIP-003 compliant payment information response"""
    service_id: str
    name: str
    description: str
    price_lovelace: int
    price_ada: float
    accepted_tokens: List[str] = ["ADA"]
    network: str
    provider_address: Optional[str] = None


# ============================================
# Masumi SDK Integration
# ============================================

class MasumiClient:
    """Client for interacting with Masumi Payment Protocol via masumi_crewai SDK"""
    
    def __init__(self):
        self.api_url = MASUMI_API_URL
        self.api_key = MASUMI_API_KEY
        self.network = MASUMI_NETWORK
        self._initialized = bool(MASUMI_API_KEY)
        self._selling_wallet_address = None
    
    async def _get_agent_identifier(self) -> str:
        """Fetch the registered agent identifier from Masumi registry."""
        if hasattr(self, '_agent_identifier') and self._agent_identifier:
            return self._agent_identifier
        try:
            import aiohttp
            headers = {"token": self.api_key, "Content-Type": "application/json"}
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.api_url}/registry/?network={self.network}",
                    headers=headers
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        assets = data.get("data", {}).get("Assets", [])
                        for a in assets:
                            if a.get("state") == "RegistrationConfirmed" and a.get("agentIdentifier"):
                                self._agent_identifier = a["agentIdentifier"]
                                return self._agent_identifier
        except Exception as e:
            logger.error(f"Failed to fetch agent identifier: {e}")
        return None
    
    async def create_payment_request(
        self,
        service_id: str,
        amount_lovelace: int,
        purchaser_id: str,
        job_description: str = ""
    ) -> Dict[str, Any]:
        """Create a payment request that locks funds in escrow."""
        if not self._initialized:
            payment_id = f"demo_pay_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            return {
                "success": True,
                "payment_id": payment_id,
                "status": "pending",
                "amount_lovelace": amount_lovelace,
                "escrow_address": "addr_test1_demo_escrow",
                "message": "Demo mode - Masumi API key not configured"
            }
        
        try:
            import aiohttp
            import hashlib
            
            agent_id = await self._get_agent_identifier()
            if not agent_id:
                return {"success": False, "error": "Agent not registered on-chain. Call POST /api/masumi/register-agent first."}
            
            input_hash = hashlib.sha256(
                (job_description or f"Payment for service {service_id}").encode()
            ).hexdigest()
            
            purchaser_hex = hashlib.sha256(purchaser_id.encode()).hexdigest()[:26]
            
            pay_by_time = datetime.now(timezone.utc) + timedelta(minutes=30)
            submit_result_time = datetime.now(timezone.utc) + timedelta(hours=12)
            pay_by_str = pay_by_time.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
            submit_str = submit_result_time.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
            
            payload = {
                "agentIdentifier": agent_id,
                "network": self.network,
                "paymentType": "Web3CardanoV1",
                "payByTime": pay_by_str,
                "submitResultTime": submit_str,
                "identifierFromPurchaser": purchaser_hex,
                "inputHash": input_hash
            }
            
            headers = {"token": self.api_key, "Content-Type": "application/json"}
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.api_url}/payment/",
                    headers=headers,
                    json=payload
                ) as resp:
                    if resp.status != 200:
                        error_text = await resp.text()
                        return {"success": False, "error": f"Masumi API error ({resp.status}): {error_text}"}
                    
                    result = await resp.json()
                    payment_data = result.get("data", {})
                    return {
                        "success": True,
                        "payment_id": payment_data.get("blockchainIdentifier"),
                        "status": "pending",
                        "amount_lovelace": amount_lovelace,
                        "submit_result_time": payment_data.get("submitResultTime"),
                        "unlock_time": payment_data.get("unlockTime"),
                        "raw_response": result
                    }
            
        except Exception as e:
            logger.error(f"Masumi payment creation failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def check_payment_status(self, payment_id: str) -> Dict[str, Any]:
        """Check the status of a payment via Masumi API."""
        local_payment = await db.masumi_payments.find_one(
            {"payment_id": payment_id},
            {"_id": 0}
        )
        
        if not local_payment:
            return {"success": False, "error": "Payment not found"}
        
        if not self._initialized:
            return {
                "success": True,
                "payment_id": payment_id,
                "status": local_payment.get("status", "pending"),
                "amount_lovelace": local_payment.get("amount_lovelace", 0),
                "message": "Demo mode"
            }
        
        try:
            import aiohttp
            headers = {"token": self.api_key, "Content-Type": "application/json"}
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.api_url}/payment/",
                    headers=headers,
                    params={"network": self.network, "limit": 50}
                ) as resp:
                    if resp.status != 200:
                        return {
                            "success": True,
                            "payment_id": payment_id,
                            "status": local_payment.get("status", "pending"),
                            "message": "Could not reach Masumi API, returning local status"
                        }
                    
                    result = await resp.json()
                    payments = result.get("data", {}).get("Payments", [])
                    
                    for p in payments:
                        if p.get("blockchainIdentifier") == payment_id:
                            on_chain = p.get("onChainState", "unknown")
                            next_action = p.get("NextAction", {}).get("requestedAction", "unknown")
                            
                            status = "pending"
                            if on_chain == "FundsLocked":
                                status = "funds_locked"
                            elif on_chain == "Complete":
                                status = "completed"
                            elif on_chain == "ResultSubmitted":
                                status = "result_submitted"
                            
                            await db.masumi_payments.update_one(
                                {"payment_id": payment_id},
                                {"$set": {
                                    "status": status,
                                    "on_chain_state": on_chain,
                                    "next_action": next_action,
                                    "updated_at": datetime.now(timezone.utc).isoformat()
                                }}
                            )
                            
                            return {
                                "success": True,
                                "payment_id": payment_id,
                                "status": status,
                                "on_chain_state": on_chain,
                                "next_action": next_action,
                                "raw_payment": p
                            }
                    
                    return {
                        "success": True,
                        "payment_id": payment_id,
                        "status": local_payment.get("status", "pending"),
                        "message": "Payment not yet visible on chain"
                    }
            
        except Exception as e:
            logger.error(f"Masumi status check failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "local_status": local_payment.get("status")
            }
    
    async def complete_payment(
        self,
        payment_id: str,
        result_hash: str = ""
    ) -> Dict[str, Any]:
        """Complete a payment and release funds from escrow."""
        if not self._initialized:
            await db.masumi_payments.update_one(
                {"payment_id": payment_id},
                {"$set": {
                    "status": "completed",
                    "result_hash": result_hash,
                    "completed_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            return {
                "success": True,
                "payment_id": payment_id,
                "status": "completed",
                "message": "Demo mode - payment marked complete"
            }
        
        try:
            import aiohttp
            headers = {"token": self.api_key, "Content-Type": "application/json"}
            payload = {
                "network": self.network,
                "blockchainIdentifier": payment_id,
                "submitResultHash": result_hash or "completed"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.api_url}/payment/submit-result",
                    headers=headers,
                    json=payload
                ) as resp:
                    result = await resp.json()
                    
                    if resp.status != 200:
                        return {"success": False, "error": f"Masumi API error: {result}"}
                    
                    await db.masumi_payments.update_one(
                        {"payment_id": payment_id},
                        {"$set": {
                            "status": "completed",
                            "result_hash": result_hash,
                            "completed_at": datetime.now(timezone.utc).isoformat(),
                            "completion_response": str(result)
                        }}
                    )
                    
                    return {
                        "success": True,
                        "payment_id": payment_id,
                        "status": "completed",
                        "raw_response": result
                    }
            
        except Exception as e:
            logger.error(f"Masumi payment completion failed: {e}")
            return {"success": False, "error": str(e)}


# Initialize client
masumi_client = MasumiClient()


# ============================================
# API Endpoints
# ============================================

@router.get("/status")
async def get_masumi_status():
    """
    Get Masumi payment system status.
    """
    total_payments = await db.masumi_payments.count_documents({})
    completed_payments = await db.masumi_payments.count_documents({"status": "completed"})
    pending_payments = await db.masumi_payments.count_documents({"status": "pending"})
    
    # Calculate total volume
    pipeline = [
        {"$match": {"status": "completed"}},
        {"$group": {"_id": None, "total": {"$sum": "$amount_lovelace"}}}
    ]
    volume_result = await db.masumi_payments.aggregate(pipeline).to_list(1)
    total_volume_lovelace = volume_result[0]["total"] if volume_result else 0
    
    return {
        "protocol": "masumi",
        "version": "1.0",
        "network": MASUMI_NETWORK,
        "model": "non-custodial-escrow",
        "description": "Smart contract escrow payments on Cardano",
        "api_configured": masumi_client._initialized,
        "platform_fee_percent": str(PLATFORM_FEE_PERCENT),
        "accepted_tokens": ["ADA"],
        "capabilities": {
            "escrow_protection": True,
            "automatic_verification": True,
            "custodial_wallets": False,
            "fund_holding": False,
            "refund_support": True
        },
        "statistics": {
            "total_payments": total_payments,
            "completed_payments": completed_payments,
            "pending_payments": pending_payments,
            "total_volume_ada": total_volume_lovelace / LOVELACE_PER_ADA
        }
    }


@router.get("/config/{service_id}")
async def get_service_masumi_config(service_id: str):
    """
    Get Masumi payment configuration for a service.
    """
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Get price in USD, convert to ADA (approximate)
    price_usd = Decimal(str(
        service.get("price_per_request") or
        service.get("pricing", {}).get("price_per_call") or
        "0.01"
    ))
    
    # Approximate USD to ADA conversion (you'd want a real price feed)
    ADA_PRICE_USD = Decimal("0.50")  # Example: 1 ADA = $0.50
    price_ada = price_usd / ADA_PRICE_USD
    price_lovelace = int(price_ada * LOVELACE_PER_ADA)
    
    # Calculate platform fee
    platform_fee_lovelace = int(price_lovelace * PLATFORM_FEE_PERCENT / 100)
    provider_amount_lovelace = price_lovelace - platform_fee_lovelace
    
    return {
        "service_id": service_id,
        "service_name": service.get("name"),
        "masumi": {
            "network": MASUMI_NETWORK,
            "token": "ADA",
            "total_price_lovelace": price_lovelace,
            "total_price_ada": float(price_ada),
            "breakdown": {
                "provider_amount_lovelace": provider_amount_lovelace,
                "provider_amount_ada": provider_amount_lovelace / LOVELACE_PER_ADA,
                "platform_fee_lovelace": platform_fee_lovelace,
                "platform_fee_ada": platform_fee_lovelace / LOVELACE_PER_ADA,
                "platform_fee_percent": float(PLATFORM_FEE_PERCENT)
            }
        },
        "payment_instructions": {
            "step_1": "Call POST /api/masumi/create-payment with service_id and amount",
            "step_2": "Send ADA to the escrow address provided",
            "step_3": "Funds are locked until service is delivered",
            "step_4": "Upon completion, funds are released to provider"
        }
    }


@router.post("/create-payment")
async def create_masumi_payment(request: MasumiPaymentRequest):
    """
    Create a new Masumi payment request.
    
    This creates an escrow transaction where funds are locked until service delivery.
    """
    # Verify service exists
    service = await db.services.find_one(
        {"service_id": request.service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    amount_lovelace = int(request.amount_ada * LOVELACE_PER_ADA)
    
    # Create payment via Masumi
    result = await masumi_client.create_payment_request(
        service_id=request.service_id,
        amount_lovelace=amount_lovelace,
        purchaser_id=request.purchaser_id,
        job_description=request.job_description or f"Payment for {service.get('name')}"
    )
    
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "Payment creation failed"))
    
    # Store payment record
    payment_record = {
        "payment_id": result["payment_id"],
        "service_id": request.service_id,
        "service_name": service.get("name"),
        "purchaser_id": request.purchaser_id,
        "amount_lovelace": amount_lovelace,
        "amount_ada": request.amount_ada,
        "status": "pending",
        "escrow_address": result.get("escrow_address"),
        "network": MASUMI_NETWORK,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.masumi_payments.insert_one(payment_record)
    
    return {
        "success": True,
        "payment_id": result["payment_id"],
        "status": "pending",
        "amount_ada": request.amount_ada,
        "amount_lovelace": amount_lovelace,
        "escrow_address": result.get("escrow_address"),
        "network": MASUMI_NETWORK,
        "instructions": "Send ADA to the escrow address. Funds will be locked until service completion."
    }


@router.get("/payment/{payment_id}")
async def get_payment_status(payment_id: str):
    """
    Get the status of a Masumi payment.
    """
    result = await masumi_client.check_payment_status(payment_id)
    
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error", "Payment not found"))
    
    return result


@router.post("/complete-payment")
async def complete_masumi_payment(request: MasumiCompleteRequest):
    """
    Complete a payment after service delivery.
    
    This releases the escrowed funds to the service provider.
    """
    # Verify payment exists
    payment = await db.masumi_payments.find_one(
        {"payment_id": request.payment_id},
        {"_id": 0}
    )
    
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.get("status") == "completed":
        return {
            "success": True,
            "message": "Payment already completed",
            "payment_id": request.payment_id,
            "status": "completed"
        }
    
    # Complete the payment
    result = await masumi_client.complete_payment(
        payment_id=request.payment_id,
        result_hash=request.result_hash or ""
    )
    
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "Completion failed"))
    
    return {
        "success": True,
        "payment_id": request.payment_id,
        "status": "completed",
        "message": "Funds released from escrow to provider"
    }


# ============================================
# MIP-003 Compliant Endpoints
# ============================================

@router.get("/payment-information/{service_id}")
async def get_payment_information(service_id: str):
    """
    MIP-003 compliant endpoint for agent discovery.
    
    Returns payment information that other agents can use to pay for services.
    """
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Calculate price
    price_usd = Decimal(str(
        service.get("price_per_request") or
        service.get("pricing", {}).get("price_per_call") or
        "0.01"
    ))
    
    ADA_PRICE_USD = Decimal("0.50")
    price_ada = price_usd / ADA_PRICE_USD
    price_lovelace = int(price_ada * LOVELACE_PER_ADA)
    
    return ServicePaymentInfo(
        service_id=service_id,
        name=service.get("name", ""),
        description=service.get("description", ""),
        price_lovelace=price_lovelace,
        price_ada=float(price_ada),
        accepted_tokens=["ADA"],
        network=MASUMI_NETWORK,
        provider_address=service.get("provider_wallet_address")
    )


# ============================================
# Masumi Wallet & Registration Management
# ============================================

@router.get("/wallets")
async def get_masumi_wallets(request: Request):
    """Get wallet addresses and funding status. Admin only."""
    from routes.auth import require_admin
    await require_admin(request)
    if not masumi_client._initialized:
        return {"configured": False, "message": "Masumi API not configured"}
    
    try:
        import aiohttp
        headers = {"token": masumi_client.api_key, "Content-Type": "application/json"}
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{masumi_client.api_url}/payment-source/",
                headers=headers
            ) as resp:
                if resp.status != 200:
                    raise HTTPException(status_code=502, detail="Failed to reach Masumi service")
                data = await resp.json()
                sources = data.get("data", {}).get("PaymentSources", [])
                
                result = []
                for src in sources:
                    if src.get("network") == MASUMI_NETWORK:
                        selling = [{"id": w["id"], "address": w["walletAddress"], "vkey": w["walletVkey"], "type": "selling"} for w in src.get("SellingWallets", [])]
                        purchasing = [{"id": w["id"], "address": w["walletAddress"], "vkey": w["walletVkey"], "type": "purchasing"} for w in src.get("PurchasingWallets", [])]
                        result.append({
                            "network": src["network"],
                            "selling_wallets": selling,
                            "purchasing_wallets": purchasing,
                            "faucet_url": "https://docs.cardano.org/cardano-testnets/tools/faucet/"
                        })
                
                return {"configured": True, "payment_sources": result}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/register-agent")
async def register_agent_on_chain(request: Request):
    """
    Register NEXUS as an agent on the Masumi on-chain registry. Admin only.
    Requires the selling wallet to be funded with ADA first.
    """
    from routes.auth import require_admin
    await require_admin(request)
    if not masumi_client._initialized:
        raise HTTPException(status_code=400, detail="Masumi API not configured")
    
    try:
        import aiohttp
        headers = {"token": masumi_client.api_key, "Content-Type": "application/json"}
        
        # Get selling wallet vkey
        selling_vkey = None
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{masumi_client.api_url}/payment-source/",
                headers=headers
            ) as resp:
                data = await resp.json()
                sources = data.get("data", {}).get("PaymentSources", [])
                for src in sources:
                    if src.get("network") == MASUMI_NETWORK:
                        wallets = src.get("SellingWallets", [])
                        if wallets:
                            selling_vkey = wallets[0]["walletVkey"]
                            break
        
        if not selling_vkey:
            raise HTTPException(status_code=400, detail="No selling wallet found")
        
        api_base = os.environ.get("REACT_APP_BACKEND_URL", "https://masumi-payments.preview.emergentagent.com")
        
        payload = {
            "network": MASUMI_NETWORK,
            "sellingWalletVkey": selling_vkey,
            "name": "NEXUS AI Services",
            "apiBaseUrl": f"{api_base}/api/masumi",
            "description": "AI-powered services marketplace with 29+ tools",
            "Tags": ["ai", "marketplace"],
            "ExampleOutputs": [
                {"name": "AI Analysis Output", "url": "https://example.com/output.txt", "mimeType": "text/plain"}
            ],
            "Capability": {"name": "MultiAIService", "version": "1.0"},
            "AgentPricing": {
                "pricingType": "Fixed",
                "Pricing": [{"unit": "", "amount": "2000000"}]
            },
            "Author": {
                "name": "NEXUS Marketplace",
                "contactEmail": "admin@nexus.ai",
                "organization": "NEXUS AI"
            }
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{masumi_client.api_url}/registry/",
                headers=headers,
                json=payload
            ) as resp:
                result = await resp.json()
                if result.get("status") != "success":
                    raise HTTPException(status_code=400, detail=result.get("error", {}).get("message", "Registration failed"))
                return {
                    "success": True,
                    "registration": result.get("data", {}),
                    "message": "Agent registration requested. The monitoring service will submit the on-chain transaction. Ensure the selling wallet is funded with test ADA."
                }
                
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/registry-status")
async def get_registry_status(request: Request):
    """Check agent registration status on the blockchain. Admin only."""
    from routes.auth import require_admin
    await require_admin(request)
    """Check the on-chain registration status of the NEXUS agent."""
    if not masumi_client._initialized:
        return {"configured": False, "message": "Masumi API not configured"}
    
    try:
        import aiohttp
        headers = {"token": masumi_client.api_key, "Content-Type": "application/json"}
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{masumi_client.api_url}/registry/?network={MASUMI_NETWORK}",
                headers=headers
            ) as resp:
                data = await resp.json()
                assets = data.get("data", {}).get("Assets", [])
                
                return {
                    "configured": True,
                    "registered_agents": len(assets),
                    "agents": [
                        {
                            "id": a.get("id"),
                            "name": a.get("name"),
                            "state": a.get("state"),
                            "agent_identifier": a.get("agentIdentifier"),
                            "error": a.get("error"),
                            "wallet": a.get("SmartContractWallet", {}).get("walletAddress"),
                            "pricing": a.get("AgentPricing"),
                            "transaction": a.get("CurrentTransaction")
                        }
                        for a in assets
                    ]
                }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/start_job")
async def start_job(request: Request):
    """
    MIP-003 compliant endpoint to start a job after payment.
    """
    body = await request.json()
    
    payment_id = body.get("payment_id")
    service_id = body.get("service_id")
    input_data = body.get("input_data", {})
    
    if not payment_id or not service_id:
        raise HTTPException(status_code=400, detail="payment_id and service_id required")
    
    # Verify payment
    payment = await db.masumi_payments.find_one(
        {"payment_id": payment_id},
        {"_id": 0}
    )
    
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.get("status") not in ["pending", "confirmed"]:
        raise HTTPException(status_code=400, detail=f"Invalid payment status: {payment.get('status')}")
    
    # Create job record
    job_id = f"job_{datetime.now().strftime('%Y%m%d%H%M%S')}_{service_id[:8]}"
    
    job_record = {
        "job_id": job_id,
        "payment_id": payment_id,
        "service_id": service_id,
        "input_data": input_data,
        "status": "started",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.masumi_jobs.insert_one(job_record)
    
    # Update payment status
    await db.masumi_payments.update_one(
        {"payment_id": payment_id},
        {"$set": {"status": "confirmed", "job_id": job_id}}
    )
    
    return {
        "success": True,
        "job_id": job_id,
        "status": "started",
        "message": "Job started. Service will process your request."
    }


@router.get("/job_status/{job_id}")
async def get_job_status(job_id: str):
    """
    MIP-003 compliant endpoint to check job status.
    """
    job = await db.masumi_jobs.find_one(
        {"job_id": job_id},
        {"_id": 0}
    )
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return {
        "job_id": job_id,
        "status": job.get("status"),
        "result": job.get("result"),
        "created_at": job.get("created_at"),
        "completed_at": job.get("completed_at")
    }
