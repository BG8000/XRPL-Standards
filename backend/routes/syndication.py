"""
Syndication Routes - Cross-network service publishing

Features:
- Publish services to external networks
- Import services from external registries
- Manage syndication partnerships
- Track cross-network usage
"""

from fastapi import APIRouter, HTTPException, Request, Query
from typing import Optional, List
from datetime import datetime, timezone
import uuid
import logging

from database import db
from routes.auth import require_auth
from services.anp_events import emit_anp_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/syndication", tags=["Cross-Network Syndication"])


# ============================================================
# Syndication Configuration
# ============================================================

SYNDICATION_CONFIG = {
    "supported_networks": [
        {
            "network_id": "mcp-registry",
            "name": "MCP Registry",
            "type": "mcp",
            "endpoint": "https://registry.modelcontextprotocol.io",
            "status": "active"
        },
        {
            "network_id": "agent-tools-hub",
            "name": "Agent Tools Hub",
            "type": "anp",
            "endpoint": "https://agent-tools-hub.example.com/api/anp",
            "status": "active"
        },
        {
            "network_id": "openapi-directory",
            "name": "OpenAPI Directory",
            "type": "openapi",
            "endpoint": "https://api.apis.guru/v2",
            "status": "active"
        },
        {
            "network_id": "rapidapi",
            "name": "RapidAPI",
            "type": "rapidapi",
            "endpoint": "https://rapidapi.com",
            "status": "pending"
        }
    ],
    "auto_syndicate_threshold": 70,  # Quality score for auto-syndication
    "syndication_fee_percent": 5,  # Platform fee for syndicated calls
    "import_limit_per_day": 50
}


@router.get("/config")
async def get_syndication_config():
    """Get syndication configuration"""
    return {
        "config": SYNDICATION_CONFIG,
        "networks": SYNDICATION_CONFIG["supported_networks"]
    }


@router.get("/networks")
async def list_syndication_networks():
    """List available syndication networks"""
    networks = []
    
    for network in SYNDICATION_CONFIG["supported_networks"]:
        # Get sync status
        sync_info = await db.syndication_syncs.find_one(
            {"network_id": network["network_id"]},
            {"_id": 0},
            sort=[("timestamp", -1)]
        )
        
        networks.append({
            **network,
            "last_sync": sync_info.get("timestamp") if sync_info else None,
            "services_published": sync_info.get("services_published", 0) if sync_info else 0,
            "services_imported": sync_info.get("services_imported", 0) if sync_info else 0
        })
    
    return {"networks": networks, "total": len(networks)}


# ============================================================
# Publish to External Networks
# ============================================================

@router.post("/publish")
async def publish_service(request: Request):
    """Publish a service to external networks"""
    user = await require_auth(request)
    body = await request.json()
    
    service_id = body.get("service_id")
    target_networks = body.get("networks", [])  # List of network IDs
    
    if not service_id:
        raise HTTPException(status_code=400, detail="Service ID is required")
    
    # Verify service ownership
    service = await db.services.find_one(
        {"service_id": service_id, "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found or not owned by you")
    
    # Check quality threshold
    quality_score = service.get("composite_score") or service.get("quality_score", 0)
    if quality_score < SYNDICATION_CONFIG["auto_syndicate_threshold"]:
        raise HTTPException(
            status_code=400,
            detail=f"Service quality score ({quality_score}) is below threshold ({SYNDICATION_CONFIG['auto_syndicate_threshold']})"
        )
    
    now = datetime.now(timezone.utc).isoformat()
    results = []
    
    # If no networks specified, publish to all active
    if not target_networks:
        target_networks = [n["network_id"] for n in SYNDICATION_CONFIG["supported_networks"] if n["status"] == "active"]
    
    for network_id in target_networks:
        network = next(
            (n for n in SYNDICATION_CONFIG["supported_networks"] if n["network_id"] == network_id),
            None
        )
        
        if not network or network["status"] != "active":
            results.append({
                "network_id": network_id,
                "status": "skipped",
                "reason": "Network not found or inactive"
            })
            continue
        
        # Create syndication record
        syndication_id = f"synd_{uuid.uuid4().hex[:12]}"
        
        syndication = {
            "syndication_id": syndication_id,
            "service_id": service_id,
            "service_name": service.get("name"),
            "network_id": network_id,
            "network_name": network["name"],
            "provider_id": user.user_id,
            "status": "published",
            "published_at": now,
            "external_calls": 0,
            "external_revenue": 0
        }
        
        await db.syndications.update_one(
            {"service_id": service_id, "network_id": network_id},
            {"$set": syndication},
            upsert=True
        )
        
        results.append({
            "network_id": network_id,
            "network_name": network["name"],
            "syndication_id": syndication_id,
            "status": "published"
        })
    
    # Update service syndication status
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$set": {
                "syndicated": True,
                "syndication_networks": target_networks,
                "syndicated_at": now
            }
        }
    )
    
    # Emit ANP event
    await emit_anp_event(
        event_type="syndication.service.published",
        service_id=service_id,
        agent_id=user.user_id,
        payload={
            "networks": [r["network_id"] for r in results if r["status"] == "published"]
        }
    )
    
    return {
        "service_id": service_id,
        "results": results,
        "published_count": len([r for r in results if r["status"] == "published"])
    }


@router.delete("/unpublish/{service_id}")
async def unpublish_service(service_id: str, request: Request):
    """Remove service from external networks"""
    user = await require_auth(request)
    body = await request.json() if await request.body() else {}
    
    target_networks = body.get("networks", [])  # Empty = all networks
    
    # Verify ownership
    service = await db.services.find_one(
        {"service_id": service_id, "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found or not owned by you")
    
    # Build query
    query = {"service_id": service_id, "provider_id": user.user_id}
    if target_networks:
        query["network_id"] = {"$in": target_networks}
    
    # Update syndications
    result = await db.syndications.update_many(
        query,
        {"$set": {"status": "unpublished", "unpublished_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Update service if all unpublished
    remaining = await db.syndications.count_documents({
        "service_id": service_id,
        "status": "published"
    })
    
    if remaining == 0:
        await db.services.update_one(
            {"service_id": service_id},
            {"$set": {"syndicated": False, "syndication_networks": []}}
        )
    
    return {
        "service_id": service_id,
        "unpublished_count": result.modified_count,
        "remaining_syndications": remaining
    }


# ============================================================
# Import from External Networks
# ============================================================

@router.post("/import")
async def import_from_network(request: Request):
    """Import services from an external network"""
    user = await require_auth(request)
    body = await request.json()
    
    network_id = body.get("network_id")
    service_ids = body.get("service_ids", [])  # External service IDs to import
    
    if not network_id:
        raise HTTPException(status_code=400, detail="Network ID is required")
    
    network = next(
        (n for n in SYNDICATION_CONFIG["supported_networks"] if n["network_id"] == network_id),
        None
    )
    
    if not network:
        raise HTTPException(status_code=404, detail="Network not found")
    
    # Check daily import limit
    today = datetime.now(timezone.utc).date().isoformat()
    imports_today = await db.syndication_imports.count_documents({
        "importer_id": user.user_id,
        "date": today
    })
    
    if imports_today >= SYNDICATION_CONFIG["import_limit_per_day"]:
        raise HTTPException(
            status_code=429,
            detail=f"Daily import limit ({SYNDICATION_CONFIG['import_limit_per_day']}) reached"
        )
    
    now = datetime.now(timezone.utc).isoformat()
    imported = []
    
    # Simulate importing services
    for i, ext_id in enumerate(service_ids[:10]):  # Max 10 per request
        import_id = f"imp_{uuid.uuid4().hex[:12]}"
        
        # Create imported service record
        imported_service = {
            "import_id": import_id,
            "external_id": ext_id,
            "network_id": network_id,
            "network_name": network["name"],
            "importer_id": user.user_id,
            "name": f"Imported Service from {network['name']}",
            "status": "pending_review",
            "imported_at": now
        }
        
        await db.syndication_imports.insert_one(imported_service)
        
        imported.append({
            "import_id": import_id,
            "external_id": ext_id,
            "status": "pending_review"
        })
    
    # Record import batch
    await db.syndication_imports.insert_one({
        "type": "batch",
        "importer_id": user.user_id,
        "network_id": network_id,
        "count": len(imported),
        "date": today,
        "timestamp": now
    })
    
    return {
        "network_id": network_id,
        "imported": imported,
        "total_imported": len(imported)
    }


# ============================================================
# Syndication Analytics
# ============================================================

@router.get("/my-syndications")
async def get_my_syndications(request: Request):
    """Get user's syndicated services"""
    user = await require_auth(request)
    
    syndications = await db.syndications.find(
        {"provider_id": user.user_id},
        {"_id": 0}
    ).to_list(100)
    
    # Group by service
    by_service = {}
    for synd in syndications:
        sid = synd["service_id"]
        if sid not in by_service:
            by_service[sid] = {
                "service_id": sid,
                "service_name": synd.get("service_name"),
                "networks": [],
                "total_external_calls": 0,
                "total_external_revenue": 0
            }
        
        by_service[sid]["networks"].append({
            "network_id": synd["network_id"],
            "network_name": synd.get("network_name"),
            "status": synd["status"],
            "external_calls": synd.get("external_calls", 0),
            "external_revenue": synd.get("external_revenue", 0)
        })
        by_service[sid]["total_external_calls"] += synd.get("external_calls", 0)
        by_service[sid]["total_external_revenue"] += synd.get("external_revenue", 0)
    
    return {
        "services": list(by_service.values()),
        "total_services": len(by_service),
        "total_networks": len(set(s["network_id"] for s in syndications))
    }


@router.get("/stats")
async def get_syndication_stats():
    """Get platform-wide syndication statistics"""
    # Count syndicated services
    syndicated_count = await db.services.count_documents({"syndicated": True})
    
    # Count by network
    pipeline = [
        {"$match": {"status": "published"}},
        {"$group": {
            "_id": "$network_id",
            "count": {"$sum": 1},
            "total_calls": {"$sum": "$external_calls"},
            "total_revenue": {"$sum": "$external_revenue"}
        }}
    ]
    
    by_network = await db.syndications.aggregate(pipeline).to_list(20)
    
    network_stats = {}
    for stat in by_network:
        network = next(
            (n for n in SYNDICATION_CONFIG["supported_networks"] if n["network_id"] == stat["_id"]),
            None
        )
        network_stats[stat["_id"]] = {
            "network_name": network["name"] if network else stat["_id"],
            "services_published": stat["count"],
            "total_external_calls": stat["total_calls"],
            "total_external_revenue": stat["total_revenue"]
        }
    
    return {
        "total_syndicated_services": syndicated_count,
        "networks": network_stats,
        "supported_networks": len(SYNDICATION_CONFIG["supported_networks"])
    }


@router.get("/service/{service_id}")
async def get_service_syndication(service_id: str):
    """Get syndication status for a specific service"""
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    syndications = await db.syndications.find(
        {"service_id": service_id},
        {"_id": 0}
    ).to_list(20)
    
    return {
        "service_id": service_id,
        "service_name": service.get("name"),
        "syndicated": service.get("syndicated", False),
        "quality_score": service.get("composite_score") or service.get("quality_score", 0),
        "meets_threshold": (service.get("composite_score") or service.get("quality_score", 0)) >= SYNDICATION_CONFIG["auto_syndicate_threshold"],
        "syndications": syndications
    }
