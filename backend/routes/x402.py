"""
x402 Protocol routes
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid
import json
import httpx
import logging

from database import db
from config import MARKETPLACE_FEE_PERCENT
from routes.auth import require_auth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/x402", tags=["x402 Protocol"])


@router.get("/config/{service_id}")
async def get_x402_config(service_id: str):
    """Get x402 payment configuration for a service"""
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    return {
        "service_id": service_id,
        "name": service["name"],
        "price_per_request": service.get("price_per_request", 0),
        "currency": "credits",
        "payment_address": f"x402://{service_id}",
        "x402_version": "1.0",
        "marketplace_fee_percent": MARKETPLACE_FEE_PERCENT,
        "proof_format": {
            "type": "x402-signed",
            "fields": ["agent_id", "amount", "timestamp", "signature"]
        },
        "note": "This is a simulated x402 implementation for demo purposes"
    }


@router.post("/verify")
async def verify_x402_proof(request: Request):
    """Verify an x402 payment proof"""
    body = await request.json()
    proof_str = body.get("proof")
    service_id = body.get("service_id")
    
    if not proof_str or not service_id:
        raise HTTPException(status_code=400, detail="proof and service_id required")
    
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    try:
        proof = json.loads(proof_str)
        required_amount = service.get("price_per_request", 0)
        
        is_valid = (
            proof.get("amount", 0) >= required_amount and
            proof.get("agent_id") is not None and
            proof.get("signature") is not None
        )
        
        return {
            "valid": is_valid,
            "proof_id": proof.get("proof_id"),
            "agent_id": proof.get("agent_id"),
            "amount": proof.get("amount"),
            "required_amount": required_amount,
            "verified_at": datetime.now(timezone.utc).isoformat()
        }
    except json.JSONDecodeError:
        return {
            "valid": False,
            "error": "Invalid proof format"
        }


@router.get("/scan/services/{service_id}")
async def get_x402_scan_data(service_id: str):
    """Get x402 analytics data for a service (like x402scan.com)"""
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Get transaction stats
    pipeline = [
        {"$match": {"service_id": service_id}},
        {
            "$group": {
                "_id": None,
                "total_transactions": {"$sum": 1},
                "total_volume": {"$sum": "$amount"},
                "unique_agents": {"$addToSet": "$agent_id"},
                "avg_amount": {"$avg": "$amount"},
                "first_tx": {"$min": "$created_at"},
                "last_tx": {"$max": "$created_at"}
            }
        }
    ]
    
    stats = await db.transactions.aggregate(pipeline).to_list(1)
    stat = stats[0] if stats else {}
    
    return {
        "service_id": service_id,
        "name": service["name"],
        "x402_stats": {
            "total_transactions": stat.get("total_transactions", 0),
            "total_volume": round(stat.get("total_volume", 0), 2),
            "unique_agents": len(stat.get("unique_agents", [])),
            "avg_transaction": round(stat.get("avg_amount", 0), 4),
            "first_transaction": stat.get("first_tx"),
            "last_transaction": stat.get("last_tx")
        },
        "price_per_request": service.get("price_per_request", 0),
        "status": service.get("status"),
        "note": "Mock x402scan data for demonstration"
    }


@router.get("/scan/global")
async def get_global_x402_stats():
    """Get platform-wide x402 statistics (like x402scan.com global view)"""
    # Total stats
    pipeline = [
        {
            "$group": {
                "_id": None,
                "total_transactions": {"$sum": 1},
                "total_volume": {"$sum": "$amount"},
                "total_fees": {"$sum": "$marketplace_fee"},
                "unique_agents": {"$addToSet": "$agent_id"},
                "unique_services": {"$addToSet": "$service_id"}
            }
        }
    ]
    
    stats = await db.transactions.aggregate(pipeline).to_list(1)
    stat = stats[0] if stats else {}
    
    # 24h stats
    yesterday = (datetime.now(timezone.utc) - __import__('datetime').timedelta(days=1)).isoformat()
    pipeline_24h = [
        {"$match": {"created_at": {"$gte": yesterday}}},
        {
            "$group": {
                "_id": None,
                "transactions_24h": {"$sum": 1},
                "volume_24h": {"$sum": "$amount"}
            }
        }
    ]
    
    stats_24h = await db.transactions.aggregate(pipeline_24h).to_list(1)
    stat_24h = stats_24h[0] if stats_24h else {}
    
    return {
        "platform": "NEXUS AI Marketplace",
        "protocol": "x402",
        "global_stats": {
            "total_transactions": stat.get("total_transactions", 0),
            "total_volume_credits": round(stat.get("total_volume", 0), 2),
            "total_marketplace_fees": round(stat.get("total_fees", 0), 2),
            "unique_agents": len(stat.get("unique_agents", [])),
            "unique_services": len(stat.get("unique_services", [])),
            "24h_transactions": stat_24h.get("transactions_24h", 0),
            "24h_volume_credits": round(stat_24h.get("volume_24h", 0), 2)
        },
        "note": "Mock x402 global statistics for demonstration"
    }


@router.get("/external-scan/{service_id}")
async def query_external_x402scan(service_id: str):
    """Query external x402scan.com API for real data (if available)"""
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"https://api.x402scan.com/v1/services/{service_id}",
                timeout=10.0
            )
            
            if response.status_code == 200:
                return {
                    "source": "x402scan.com",
                    "service_id": service_id,
                    "data": response.json()
                }
            else:
                return {
                    "source": "internal",
                    "service_id": service_id,
                    "note": "External x402scan API unavailable, showing internal data",
                    "data": await get_x402_scan_data(service_id)
                }
    except Exception as e:
        logger.warning(f"x402scan API error: {e}")
        return {
            "source": "internal",
            "service_id": service_id,
            "note": "External x402scan API unavailable, showing internal data",
            "error": str(e)
        }
