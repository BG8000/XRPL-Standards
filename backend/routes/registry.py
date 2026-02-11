"""
Registry-level agents.json Export API
Phase 1: Enable external agents to index the marketplace
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from datetime import datetime, timezone
import logging

from database import db
from config import ANP_NETWORK_ID, AGENTS_JSON_VERSION

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/registry", tags=["Registry"])


@router.get("/agents.json")
async def get_registry_agents_json(
    protocol: Optional[str] = Query(None, description="Filter by protocol: mcp, acp, a2a, anp, aitp"),
    sandbox_only: Optional[bool] = Query(None, description="Filter sandbox-only services"),
    trending: Optional[str] = Query(None, description="Sort by: score, requests, conversions"),
    category: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500)
):
    """
    Get a registry-level agents.json aggregating all marketplace services.
    
    This endpoint enables external agents and registries to index the marketplace.
    """
    query = {"status": "active"}
    
    # Protocol filter
    if protocol:
        protocol_map = {
            "mcp": "mcp_compatible",
            "acp": "acp_enabled",
            "a2a": "a2a_enabled",
            "anp": "anp_enabled",
            "aitp": "aitp_enabled",
            "agents_json": "agents_json_enabled"
        }
        if protocol.lower() in protocol_map:
            query[protocol_map[protocol.lower()]] = True
    
    # Sandbox filter
    if sandbox_only is True:
        query["sandbox_only"] = True
    elif sandbox_only is False:
        query["sandbox_only"] = {"$ne": True}
    
    # Category filter
    if category:
        query["category"] = category
    
    # Sorting
    sort_field = "created_at"
    if trending == "score":
        sort_field = "trending_score"
    elif trending == "requests":
        sort_field = "total_requests"
    elif trending == "conversions":
        sort_field = "sandbox_conversion_count"
    
    services = await db.services.find(
        query,
        {"_id": 0}
    ).sort(sort_field, -1).limit(limit).to_list(limit)
    
    # Build registry agents.json
    agents = []
    for s in services:
        agent_entry = {
            "id": s["service_id"],
            "name": s["name"],
            "description": s.get("description", ""),
            "version": "1.0.0",
            "provider": s.get("provider_name"),
            "category": s.get("category"),
            "capabilities": s.get("tags", []),
            "pricing": {
                "model": "per_request",
                "price": s.get("price_per_request", 0),
                "currency": "credits",
                "sandbox_available": s.get("sandbox_enabled", False)
            },
            "protocols": {
                "mcp": s.get("mcp_compatible", False),
                "x402": True,
                "acp": s.get("acp_enabled", False),
                "a2a": s.get("a2a_enabled", False),
                "anp": s.get("anp_enabled", False),
                "aitp": s.get("aitp_enabled", False),
                "agents_json": s.get("agents_json_enabled", False)
            },
            "endpoints": {
                "mcp_execute": f"/api/mcp/execute",
                "sandbox_execute": f"/api/sandbox/execute" if s.get("sandbox_enabled") else None,
                "aitp_execute": f"/api/aitp/execute/{s['service_id']}" if s.get("aitp_enabled") else None,
                "agents_json": f"/api/agents-json/generate/{s['service_id']}" if s.get("agents_json_enabled") else None
            },
            "input_schema": s.get("input_schema", {}),
            "output_schema": s.get("output_schema", {}),
            "metadata": {
                "registered_by_agent": s.get("registered_by_agent", False),
                "sandbox_only": s.get("sandbox_only", False),
                "total_requests": s.get("total_requests", 0),
                "anp_global_id": s.get("anp_global_id") if s.get("anp_enabled") else None
            }
        }
        
        # Remove None endpoints
        agent_entry["endpoints"] = {k: v for k, v in agent_entry["endpoints"].items() if v}
        
        # Include custom agents.json URL if available
        if s.get("agents_json_custom"):
            agent_entry["custom_agents_json_url"] = s["agents_json_custom"]
        
        agents.append(agent_entry)
    
    return {
        "registry": {
            "name": "NEXUS AI Agent Marketplace",
            "version": AGENTS_JSON_VERSION,
            "network_id": ANP_NETWORK_ID,
            "generated_at": datetime.now(timezone.utc).isoformat()
        },
        "agents": agents,
        "total": len(agents),
        "query_filters": {
            "protocol": protocol,
            "sandbox_only": sandbox_only,
            "category": category,
            "trending": trending
        },
        "pagination": {
            "limit": limit,
            "has_more": len(agents) == limit
        }
    }


@router.get("/stats")
async def get_registry_stats():
    """Get registry statistics for discovery"""
    total_services = await db.services.count_documents({"status": "active"})
    
    # Protocol counts
    protocols = {}
    for proto, field in [
        ("mcp", "mcp_compatible"),
        ("acp", "acp_enabled"),
        ("a2a", "a2a_enabled"),
        ("anp", "anp_enabled"),
        ("aitp", "aitp_enabled"),
        ("agents_json", "agents_json_enabled")
    ]:
        protocols[proto] = await db.services.count_documents({
            "status": "active",
            field: True
        })
    
    # Category distribution
    cat_pipeline = [
        {"$match": {"status": "active"}},
        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    categories = await db.services.aggregate(cat_pipeline).to_list(10)
    
    return {
        "registry": {
            "name": "NEXUS AI Agent Marketplace",
            "network_id": ANP_NETWORK_ID
        },
        "total_services": total_services,
        "protocols": protocols,
        "categories": [{"name": c["_id"] or "uncategorized", "count": c["count"]} for c in categories],
        "endpoints": {
            "agents_json": "/api/registry/agents.json",
            "search": "/api/search",
            "protocols": "/api/search/protocols"
        }
    }


@router.get("/services/{service_id}/health")
async def get_service_health(service_id: str):
    """
    Get health and availability status for a specific service.
    """
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Calculate availability based on recent activity
    now = datetime.now(timezone.utc)
    hour_ago = (now - __import__('datetime').timedelta(hours=1)).isoformat()
    
    recent_txns = await db.transactions.count_documents({
        "service_id": service_id,
        "created_at": {"$gte": hour_ago}
    })
    
    # Determine health status
    status = "active" if service.get("status") == "active" else "inactive"
    
    return {
        "service_id": service_id,
        "name": service["name"],
        "health": {
            "status": status,
            "sandbox_available": service.get("sandbox_enabled", False),
            "production_available": not service.get("sandbox_only", False),
            "recent_activity": recent_txns > 0
        },
        "protocols": {
            "acp_health": service.get("acp_health_status", "unknown") if service.get("acp_enabled") else None,
            "anp_enabled": service.get("anp_enabled", False)
        },
        "diagnostics": {
            "total_requests": service.get("total_requests", 0),
            "last_activity": service.get("last_activity_at"),
            "created_at": service.get("created_at")
        }
    }
