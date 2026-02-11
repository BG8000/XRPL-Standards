"""
x402 Protocol routes
"""
from fastapi import APIRouter, HTTPException, Request
from typing import Optional
from datetime import datetime, timezone, timedelta
import uuid
import json
import httpx
import logging

from database import db
from config import MARKETPLACE_FEE_PERCENT
from routes.auth import require_auth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/x402", tags=["x402 Protocol"])

# x402 Ecosystem data - Official Coinbase x402 tools
X402_ECOSYSTEM_TOOLS = {
    "clients": [
        {
            "name": "x402 TypeScript Client",
            "description": "Official TypeScript SDK for x402 client integration",
            "url": "https://github.com/coinbase/x402",
            "tags": ["sdk", "TypeScript", "JavaScript"]
        },
        {
            "name": "x402 Go Client",
            "description": "Go SDK for x402 payment flows",
            "url": "https://github.com/coinbase/x402",
            "tags": ["sdk", "Go"]
        }
    ],
    "servers": [
        {
            "name": "Express Middleware",
            "description": "x402 payment middleware for Express.js servers",
            "url": "https://www.npmjs.com/package/@x402/express-middleware",
            "tags": ["middleware", "Express", "Node.js"]
        },
        {
            "name": "Hono Middleware",
            "description": "x402 payment middleware for Hono framework",
            "url": "https://www.npmjs.com/package/@x402/hono-middleware",
            "tags": ["middleware", "Hono", "Cloudflare Workers"]
        }
    ],
    "wallets": [
        {
            "name": "Coinbase Wallet",
            "description": "Web3 wallet with native x402 support",
            "url": "https://www.coinbase.com/wallet",
            "networks": ["base-mainnet", "ethereum"],
            "tags": ["wallet", "web3"]
        },
        {
            "name": "MetaMask",
            "description": "Browser extension wallet for EVM chains",
            "url": "https://metamask.io",
            "networks": ["ethereum", "polygon", "base-mainnet", "arbitrum", "optimism"],
            "tags": ["wallet", "browser", "extension"]
        },
        {
            "name": "Rainbow",
            "description": "Mobile-first Ethereum wallet",
            "url": "https://rainbow.me",
            "networks": ["ethereum", "base-mainnet", "arbitrum", "optimism"],
            "tags": ["wallet", "mobile"]
        }
    ],
    "analytics": [
        {
            "name": "x402scan",
            "description": "Ecosystem explorer and analytics for x402 payments",
            "url": "https://www.x402scan.com/",
            "tags": ["analytics", "Transaction tracking", "Server activity", "Usage analytics"]
        },
        {
            "name": "x402 Index",
            "description": "Directory of x402-enabled services and APIs",
            "url": "https://www.x402index.com/",
            "tags": ["directory", "Service discovery", "Pricing info", "Category filtering"]
        }
    ]
}

X402_NETWORKS = [
    {
        "id": "base-mainnet",
        "name": "Base Mainnet",
        "chain_id": 8453,
        "currency": "ETH",
        "status": "active",
        "explorer": "https://basescan.org"
    },
    {
        "id": "base-sepolia",
        "name": "Base Sepolia",
        "chain_id": 84532,
        "currency": "ETH",
        "status": "testnet",
        "explorer": "https://sepolia.basescan.org"
    },
    {
        "id": "ethereum",
        "name": "Ethereum Mainnet",
        "chain_id": 1,
        "currency": "ETH",
        "status": "active",
        "explorer": "https://etherscan.io"
    },
    {
        "id": "polygon",
        "name": "Polygon",
        "chain_id": 137,
        "currency": "MATIC",
        "status": "active",
        "explorer": "https://polygonscan.com"
    },
    {
        "id": "arbitrum",
        "name": "Arbitrum One",
        "chain_id": 42161,
        "currency": "ETH",
        "status": "active",
        "explorer": "https://arbiscan.io"
    },
    {
        "id": "optimism",
        "name": "Optimism",
        "chain_id": 10,
        "currency": "ETH",
        "status": "active",
        "explorer": "https://optimistic.etherscan.io"
    }
]


@router.get("/ecosystem/tools")
async def get_x402_ecosystem_tools():
    """Get x402 ecosystem tools (clients, servers, wallets, analytics)"""
    return {
        "ecosystem": X402_ECOSYSTEM_TOOLS,
        "total_tools": sum(len(v) for v in X402_ECOSYSTEM_TOOLS.values()),
        "categories": list(X402_ECOSYSTEM_TOOLS.keys())
    }


@router.get("/ecosystem/networks")
async def get_x402_networks():
    """Get supported x402 networks"""
    return {
        "networks": X402_NETWORKS,
        "total": len(X402_NETWORKS),
        "active_networks": [n for n in X402_NETWORKS if n["status"] == "active"]
    }


@router.get("/scan/trending")
async def get_x402_trending():
    """Get trending services by x402 transaction volume"""
    # Get services with most transactions in last 24h
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    
    pipeline = [
        {"$match": {"created_at": {"$gte": yesterday}}},
        {
            "$group": {
                "_id": "$service_id",
                "service_name": {"$first": "$service_name"},
                "transactions_24h": {"$sum": 1},
                "volume_24h": {"$sum": "$amount"},
                "unique_agents": {"$addToSet": "$agent_id"}
            }
        },
        {"$sort": {"volume_24h": -1}},
        {"$limit": 10}
    ]
    
    trending = await db.transactions.aggregate(pipeline).to_list(10)
    
    # If no real data, return mock trending data
    if not trending:
        trending = [
            {"_id": "svc_mock1", "service_name": "GPT-5 API", "transactions_24h": 1250, "volume_24h": 3750.00, "unique_agents": ["a1", "a2", "a3"]},
            {"_id": "svc_mock2", "service_name": "Image Generation", "transactions_24h": 890, "volume_24h": 2670.00, "unique_agents": ["a2", "a4"]},
            {"_id": "svc_mock3", "service_name": "Code Analysis", "transactions_24h": 567, "volume_24h": 1701.00, "unique_agents": ["a1", "a5"]},
            {"_id": "svc_mock4", "service_name": "Data Extraction", "transactions_24h": 432, "volume_24h": 864.00, "unique_agents": ["a3"]},
            {"_id": "svc_mock5", "service_name": "Translation API", "transactions_24h": 321, "volume_24h": 642.00, "unique_agents": ["a4", "a5"]}
        ]
    
    return {
        "trending": [
            {
                "rank": idx + 1,
                "service_id": t["_id"],
                "name": t.get("service_name", t["_id"]),
                "transactions_24h": t["transactions_24h"],
                "volume_24h": round(t["volume_24h"], 2),
                "unique_agents": len(t.get("unique_agents", [])),
                "x402scan_url": f"https://x402scan.com/service/{t['_id']}"
            }
            for idx, t in enumerate(trending)
        ],
        "period": "24h",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.get("/registry")
async def get_x402_enabled_services(
    network: Optional[str] = None,
    limit: int = 50
):
    """Get all x402-enabled services in the marketplace"""
    query = {"status": "active", "x402_enabled": True}
    
    if network:
        query["x402_network"] = network
    
    services = await db.services.find(query, {"_id": 0}).limit(limit).to_list(limit)
    
    return {
        "services": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s.get("description", "")[:200],
                "price_per_request": s.get("price_per_request", 0),
                "x402_network": s.get("x402_network", "base-mainnet"),
                "x402_payment_address": s.get("x402_payment_address"),
                "total_requests": s.get("total_requests", 0)
            }
            for s in services
        ],
        "total": len(services),
        "filter": {"network": network}
    }


@router.put("/service/{service_id}/x402-config")
async def configure_x402_for_service(service_id: str, request: Request):
    """Configure x402 settings for a service"""
    user = await require_auth(request)
    body = await request.json()
    
    service = await db.services.find_one(
        {"service_id": service_id, "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found or not owned by you")
    
    update_doc = {
        "x402_enabled": body.get("enabled", True),
        "x402_network": body.get("network", "base-mainnet"),
        "x402_payment_address": body.get("payment_address"),
        "x402_asset": body.get("asset", "USDC")
    }
    
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": update_doc}
    )
    
    return {
        "success": True,
        "service_id": service_id,
        "x402_config": update_doc
    }


@router.post("/import/trending")
async def import_trending_x402_services(request: Request):
    """Import trending services from x402scan as marketplace listings"""
    user = await require_auth(request)
    
    # This would import from x402scan in production
    # For now, return mock success
    return {
        "success": True,
        "imported": 0,
        "message": "x402scan import is mocked for demonstration"
    }


@router.get("/payment-instructions/{service_id}")
async def get_x402_payment_instructions(service_id: str):
    """Get x402-compliant payment instructions for a service"""
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    return {
        "x402_version": "1.0",
        "service_id": service_id,
        "name": service["name"],
        "payment": {
            "amount": service.get("price_per_request", 0),
            "currency": "credits",
            "network": service.get("x402_network", "internal"),
            "address": service.get("x402_payment_address", f"x402://{service_id}"),
            "asset": service.get("x402_asset", "CREDITS")
        },
        "proof_requirements": {
            "format": "x402-signed",
            "required_fields": ["agent_id", "amount", "timestamp", "signature"],
            "expires_in_seconds": 300
        }
    }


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
