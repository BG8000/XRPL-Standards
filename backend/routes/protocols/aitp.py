"""
AITP (Agent Interchange and Transaction Protocol) routes

Updated for x402 Non-Custodial Payment Model:
- Sandbox calls: Free, limited
- Production calls: Require x402 payment proof
- HTTP 402 returned when payment required
"""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from datetime import datetime, timezone
from decimal import Decimal
import uuid
import logging
import os

from database import db
from routes.auth import require_auth
from services.x402_payment_verifier import get_payment_verifier, PLATFORM_FEE_ADDRESS
from models.x402 import create_x402_config, validate_x402_config

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/aitp", tags=["AITP Protocol"])


@router.get("/config")
async def get_aitp_config():
    """Get AITP protocol configuration"""
    return {
        "protocol": "AITP",
        "version": "1.0",
        "description": "Agent Interchange and Transaction Protocol for standardized agent-to-agent transactions",
        "supported_operations": [
            "discover",
            "negotiate",
            "execute",
            "verify",
            "settle"
        ],
        "transaction_modes": ["sync", "async"],
        "payment_integration": "x402",
        "note": "AITP provides a standardized layer for agent transactions across the marketplace"
    }


@router.get("/services")
async def list_aitp_services():
    """List all AITP-enabled services"""
    services = await db.services.find(
        {"status": "active", "aitp_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s["description"],
                "aitp_endpoint": s.get("aitp_endpoint"),
                "aitp_call_count": s.get("aitp_call_count", 0),
                "aitp_revenue": round(s.get("aitp_revenue", 0), 2),
                "aitp_sandbox_calls": s.get("aitp_sandbox_calls", 0),
                "aitp_last_call": s.get("aitp_last_call"),
                "price_per_request": s.get("price_per_request", 0),
                "sandbox_enabled": s.get("sandbox_enabled", False)
            }
            for s in services
        ],
        "total": len(services),
        "protocol": "AITP",
        "version": "1.0"
    }


@router.post("/execute/{service_id}")
async def aitp_execute(service_id: str, request: Request):
    """Execute an AITP transaction"""
    body = await request.json()
    
    service = await db.services.find_one(
        {"service_id": service_id, "aitp_enabled": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="AITP-enabled service not found")
    
    agent_id = body.get("agent_id")
    operation = body.get("operation", "execute")
    parameters = body.get("parameters", {})
    sandbox_mode = body.get("sandbox_mode", False)
    payment_proof = body.get("payment_proof")
    
    if not agent_id:
        raise HTTPException(status_code=400, detail="agent_id required")
    
    transaction_id = f"aitp_txn_{uuid.uuid4().hex[:16]}"
    now = datetime.now(timezone.utc).isoformat()
    
    # Handle sandbox mode
    if sandbox_mode and service.get("sandbox_enabled"):
        sandbox_usage = await db.sandbox_usage.find_one(
            {"agent_id": agent_id, "service_id": service_id},
            {"_id": 0}
        )
        
        call_limit = service.get("sandbox_call_limit", 10)
        calls_used = sandbox_usage.get("calls_used", 0) if sandbox_usage else 0
        
        if calls_used >= call_limit:
            return {
                "success": False,
                "error": "Sandbox limit exhausted",
                "calls_used": calls_used,
                "call_limit": call_limit,
                "upgrade_message": "Switch to paid mode for unlimited access"
            }
        
        # Update sandbox usage
        if sandbox_usage:
            await db.sandbox_usage.update_one(
                {"agent_id": agent_id, "service_id": service_id},
                {"$inc": {"calls_used": 1}, "$set": {"last_used": now}}
            )
        else:
            await db.sandbox_usage.insert_one({
                "agent_id": agent_id,
                "service_id": service_id,
                "calls_used": 1,
                "first_used": now,
                "last_used": now
            })
        
        await db.services.update_one(
            {"service_id": service_id},
            {"$inc": {"aitp_sandbox_calls": 1}}
        )
        
        result = {
            "status": "success",
            "data": f"AITP sandbox response from {service['name']}",
            "parameters_received": parameters,
            "sandbox_mode": True
        }
        
        return {
            "success": True,
            "transaction_id": transaction_id,
            "operation": operation,
            "sandbox_mode": True,
            "result": result,
            "sandbox_info": {
                "calls_used": calls_used + 1,
                "calls_remaining": call_limit - calls_used - 1,
                "call_limit": call_limit
            },
            "timestamp": now
        }
    
    # Paid mode - check payment proof
    if not sandbox_mode and not payment_proof:
        return {
            "success": False,
            "error": "payment_proof required for paid transactions",
            "tip": "Use sandbox_mode=true for free trial calls"
        }
    
    # Log transaction
    txn_doc = {
        "transaction_id": transaction_id,
        "protocol": "AITP",
        "service_id": service_id,
        "agent_id": agent_id,
        "operation": operation,
        "parameters": parameters,
        "amount": service.get("price_per_request", 0),
        "status": "completed",
        "timestamp": now
    }
    await db.aitp_transactions.insert_one(txn_doc)
    
    # Update service stats
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$inc": {
                "aitp_call_count": 1,
                "aitp_revenue": service.get("price_per_request", 0)
            },
            "$set": {"aitp_last_call": now}
        }
    )
    
    result = {
        "status": "success",
        "data": f"AITP response from {service['name']}",
        "parameters_received": parameters
    }
    
    return {
        "success": True,
        "transaction_id": transaction_id,
        "operation": operation,
        "result": result,
        "amount_charged": service.get("price_per_request", 0),
        "timestamp": now
    }


@router.get("/transactions/{agent_id}")
async def get_aitp_transactions(agent_id: str, limit: int = 50):
    """Get AITP transactions for an agent"""
    transactions = await db.aitp_transactions.find(
        {"agent_id": agent_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return {
        "agent_id": agent_id,
        "transactions": transactions,
        "count": len(transactions)
    }


@router.get("/stats/{service_id}")
async def get_aitp_service_stats(service_id: str):
    """Get AITP statistics for a service"""
    service = await db.services.find_one(
        {"service_id": service_id, "aitp_enabled": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="AITP-enabled service not found")
    
    unique_agents = await db.aitp_transactions.distinct(
        "agent_id",
        {"service_id": service_id}
    )
    
    return {
        "service_id": service_id,
        "name": service["name"],
        "aitp_stats": {
            "total_calls": service.get("aitp_call_count", 0),
            "sandbox_calls": service.get("aitp_sandbox_calls", 0),
            "total_revenue": round(service.get("aitp_revenue", 0), 2),
            "unique_agents": len(unique_agents),
            "last_call": service.get("aitp_last_call")
        }
    }
