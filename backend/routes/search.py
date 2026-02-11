"""
Programmatic Access APIs for AI Agents
Phase 1: Core Discovery, Search, and Metrics APIs
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import logging

from database import db
from config import (
    ANP_NETWORK_ID, ANP_PROTOCOL_VERSION, 
    AITP_VERSION, AGENTS_JSON_VERSION
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/search", tags=["Programmatic Search"])


@router.get("/")
async def search_services(
    query: Optional[str] = None,
    category: Optional[str] = None,
    protocol: Optional[str] = Query(None, description="Filter by protocol: mcp, acp, a2a, anp, aitp, agui"),
    sandbox: Optional[bool] = Query(None, description="Filter by sandbox availability"),
    production: Optional[bool] = Query(None, description="Filter by production status (not sandbox-only)"),
    trending: Optional[str] = Query(None, description="Sort by trending metric: score, rising, hot"),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    registered_by_agent: Optional[bool] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0)
):
    """
    Advanced service search API for programmatic agent discovery.
    
    Supports filtering by protocols, sandbox status, pricing, and trending metrics.
    """
    db_query = {"status": "active"}
    
    # Text search
    if query:
        db_query["$or"] = [
            {"name": {"$regex": query, "$options": "i"}},
            {"description": {"$regex": query, "$options": "i"}},
            {"tags": {"$in": [query.lower()]}}
        ]
    
    # Category filter
    if category:
        db_query["category"] = category
    
    # Protocol filters
    if protocol:
        protocol_map = {
            "mcp": "mcp_compatible",
            "acp": "acp_enabled",
            "a2a": "a2a_enabled",
            "anp": "anp_enabled",
            "aitp": "aitp_enabled",
            "agui": "agui_enabled",
            "agents_json": "agents_json_enabled"
        }
        if protocol.lower() in protocol_map:
            db_query[protocol_map[protocol.lower()]] = True
    
    # Sandbox filters
    if sandbox is True:
        db_query["sandbox_enabled"] = True
    if production is True:
        db_query["sandbox_only"] = {"$ne": True}
    
    # Price filters
    if min_price is not None:
        db_query["price_per_request"] = {"$gte": min_price}
    if max_price is not None:
        if "price_per_request" in db_query:
            db_query["price_per_request"]["$lte"] = max_price
        else:
            db_query["price_per_request"] = {"$lte": max_price}
    
    # Agent registered filter
    if registered_by_agent is not None:
        db_query["registered_by_agent"] = registered_by_agent
    
    # Sorting
    sort_field = "created_at"
    sort_order = -1
    
    if trending:
        if trending == "score":
            sort_field = "trending_score"
        elif trending == "rising":
            sort_field = "total_requests"
        elif trending == "hot":
            sort_field = "sandbox_total_uses"
    
    services = await db.services.find(
        db_query,
        {"_id": 0}
    ).sort(sort_field, sort_order).skip(offset).limit(limit).to_list(limit)
    
    total = await db.services.count_documents(db_query)
    
    # Format results for agent consumption
    results = []
    for s in services:
        results.append({
            "service_id": s["service_id"],
            "name": s["name"],
            "description": s.get("description", ""),
            "category": s.get("category"),
            "price_per_request": s.get("price_per_request", 0),
            "protocols": {
                "mcp": s.get("mcp_compatible", False),
                "acp": s.get("acp_enabled", False),
                "a2a": s.get("a2a_enabled", False),
                "anp": s.get("anp_enabled", False),
                "aitp": s.get("aitp_enabled", False),
                "agui": s.get("agui_enabled", False),
                "agents_json": s.get("agents_json_enabled", False)
            },
            "sandbox": {
                "enabled": s.get("sandbox_enabled", False),
                "only": s.get("sandbox_only", False),
                "call_limit": s.get("sandbox_call_limit", 10) if s.get("sandbox_enabled") else None
            },
            "metrics": {
                "total_requests": s.get("total_requests", 0),
                "total_revenue": round(s.get("total_revenue", 0), 2),
                "sandbox_conversions": s.get("sandbox_conversion_count", 0)
            },
            "registered_by_agent": s.get("registered_by_agent", False),
            "provider_name": s.get("provider_name")
        })
    
    return {
        "results": results,
        "total": total,
        "limit": limit,
        "offset": offset,
        "query": {
            "text": query,
            "category": category,
            "protocol": protocol,
            "sandbox": sandbox,
            "production": production,
            "trending": trending
        }
    }


@router.get("/protocols")
async def list_supported_protocols():
    """
    List all supported protocols and their metadata.
    
    Useful for agents to understand platform capabilities.
    """
    return {
        "protocols": [
            {
                "name": "MCP",
                "key": "mcp",
                "description": "Model Context Protocol - Standard tool interface for AI agents",
                "version": "1.0",
                "endpoints": {
                    "tools": "/api/mcp/tools",
                    "execute": "/api/mcp/execute"
                },
                "payment_required": True
            },
            {
                "name": "x402",
                "key": "x402",
                "description": "Machine-verifiable payment protocol for API access",
                "version": "1.0",
                "endpoints": {
                    "config": "/api/x402/config/{service_id}",
                    "verify": "/api/x402/verify"
                },
                "payment_required": True
            },
            {
                "name": "ACP",
                "key": "acp",
                "description": "Agent Communication Protocol - Structured agent messaging",
                "version": "1.0",
                "endpoints": {
                    "services": "/api/acp/services",
                    "message": "/api/acp/message/{service_id}",
                    "health": "/api/acp/health/{service_id}"
                },
                "payment_required": False
            },
            {
                "name": "A2A",
                "key": "a2a",
                "description": "Agent-to-Agent Protocol - Service orchestration and chaining",
                "version": "1.0",
                "endpoints": {
                    "services": "/api/a2a/services",
                    "call": "/api/a2a/call/{service_id}",
                    "graph": "/api/a2a/graph"
                },
                "payment_required": False
            },
            {
                "name": "ANP",
                "key": "anp",
                "description": "Agent Network Protocol - Service discovery and federation",
                "version": ANP_PROTOCOL_VERSION,
                "network_id": ANP_NETWORK_ID,
                "mode": "internal_only",
                "endpoints": {
                    "services": "/api/anp/services",
                    "discover": "/api/anp/discover",
                    "broadcast": "/api/anp/broadcast"
                },
                "payment_required": False
            },
            {
                "name": "AITP",
                "key": "aitp",
                "description": "Agent Interchange and Transaction Protocol - Standardized transactions",
                "version": AITP_VERSION,
                "endpoints": {
                    "services": "/api/aitp/services",
                    "execute": "/api/aitp/execute/{service_id}",
                    "config": "/api/aitp/config"
                },
                "payment_required": True,
                "sandbox_available": True
            },
            {
                "name": "agents.json",
                "key": "agents_json",
                "description": "Discovery file format for AI agents",
                "version": AGENTS_JSON_VERSION,
                "endpoints": {
                    "schema": "/api/agents-json/schema",
                    "generate": "/api/agents-json/generate/{service_id}",
                    "validate": "/api/agents-json/validate"
                },
                "payment_required": False
            },
            {
                "name": "AG-UI",
                "key": "agui",
                "description": "Agent Graphical User Interface Protocol - Human approval workflows",
                "version": "1.0",
                "endpoints": {
                    "services": "/api/agui/services",
                    "interact": "/api/agui/interact/{service_id}"
                },
                "payment_required": False
            }
        ],
        "sandbox_mode": {
            "enabled": True,
            "endpoint": "/api/sandbox/execute",
            "description": "Free trial calls with limited quota per agent"
        }
    }


@router.get("/categories")
async def list_categories():
    """List all service categories with counts"""
    pipeline = [
        {"$match": {"status": "active"}},
        {
            "$group": {
                "_id": "$category",
                "count": {"$sum": 1},
                "sandbox_count": {
                    "$sum": {"$cond": [{"$eq": ["$sandbox_enabled", True]}, 1, 0]}
                }
            }
        },
        {"$sort": {"count": -1}}
    ]
    
    categories = await db.services.aggregate(pipeline).to_list(50)
    
    return {
        "categories": [
            {
                "name": cat["_id"] or "uncategorized",
                "service_count": cat["count"],
                "sandbox_count": cat["sandbox_count"]
            }
            for cat in categories
        ]
    }
