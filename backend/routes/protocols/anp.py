"""
ANP (Agent Network Protocol) routes - Internal Only Mode
"""
from fastapi import APIRouter, HTTPException, Request
from typing import Optional
from datetime import datetime, timezone
import uuid
import logging

from database import db
from config import ANP_NETWORK_ID, ANP_PROTOCOL_VERSION
from routes.auth import require_auth
from services.websocket import ws_manager, WSEventType
from utils.webhooks import trigger_webhooks

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/anp", tags=["ANP Protocol"])


@router.get("/config")
async def get_anp_config():
    """Get ANP network configuration"""
    return {
        "network_id": ANP_NETWORK_ID,
        "protocol_version": ANP_PROTOCOL_VERSION,
        "mode": "federated",
        "federation_enabled": True,
        "supported_events": [
            "service.published",
            "service.updated",
            "service.deprecated",
            "agent.registered",
            "capability.announced",
            "federation.joined",
            "federation.sync"
        ],
        "discovery_methods": ["local_registry", "broadcast", "federation", "well_known"],
        "federation": {
            "accepts_external_agents": True,
            "cross_network_discovery": True,
            "payment_protocol": "masumi",
            "supported_auth": ["api_key", "masumi_payment", "oauth2"]
        },
        "well_known_endpoint": "/.well-known/agents.json",
        "note": "ANP is running in federated mode. External agents can discover and use services."
    }


@router.get("/services")
async def list_anp_services():
    """List all ANP-enabled services in the network"""
    services = await db.services.find(
        {"status": "active", "anp_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "network_id": ANP_NETWORK_ID,
        "services": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s["description"],
                "anp_network_id": s.get("anp_network_id"),
                "anp_global_id": s.get("anp_global_id"),
                "anp_broadcast_events": s.get("anp_broadcast_events", []),
                "anp_last_broadcast": s.get("anp_last_broadcast"),
                "anp_discovery_count": s.get("anp_discovery_count", 0),
                "protocols": {
                    "mcp": s.get("mcp_compatible", False),
                    "acp": s.get("acp_enabled", False),
                    "a2a": s.get("a2a_enabled", False),
                    "masumi": True
                },
                "price_per_request": s.get("price_per_request", 0)
            }
            for s in services
        ],
        "total": len(services),
        "protocol_version": ANP_PROTOCOL_VERSION
    }


@router.post("/broadcast")
async def broadcast_anp_event(request: Request):
    """Broadcast an ANP event to the network"""
    user = await require_auth(request)
    body = await request.json()
    
    event_type = body.get("event_type")
    service_id = body.get("service_id")
    payload = body.get("payload", {})
    
    if not event_type:
        raise HTTPException(status_code=400, detail="event_type required")
    
    valid_events = ["service.published", "service.updated", "service.deprecated",
                    "capability.announced", "custom"]
    if event_type not in valid_events:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid event_type. Valid types: {valid_events}"
        )
    
    if service_id:
        service = await db.services.find_one(
            {"service_id": service_id, "provider_id": user.user_id},
            {"_id": 0}
        )
        if not service:
            raise HTTPException(status_code=404, detail="Service not found or not owned by you")
    
    broadcast_id = f"bc_{uuid.uuid4().hex[:16]}"
    now = datetime.now(timezone.utc).isoformat()
    
    broadcast_doc = {
        "broadcast_id": broadcast_id,
        "event_type": event_type,
        "source_network": ANP_NETWORK_ID,
        "source_provider": user.user_id,
        "service_id": service_id,
        "payload": payload,
        "timestamp": now,
        "protocol_version": ANP_PROTOCOL_VERSION,
        "reach": "internal"
    }
    await db.anp_broadcasts.insert_one(broadcast_doc)
    
    if service_id:
        await db.services.update_one(
            {"service_id": service_id},
            {
                "$set": {"anp_last_broadcast": now},
                "$push": {
                    "anp_broadcast_events": {
                        "$each": [{"event_type": event_type, "timestamp": now}],
                        "$slice": -50
                    }
                }
            }
        )
    
    # Trigger webhooks
    await trigger_webhooks(
        provider_id=user.user_id,
        event_type="anp.broadcast",
        payload={
            "broadcast_id": broadcast_id,
            "event_type": event_type,
            "service_id": service_id
        }
    )
    
    # WebSocket notification
    await ws_manager.notify_event(
        WSEventType.ANP_BROADCAST,
        user.user_id,
        {
            "broadcast_id": broadcast_id,
            "event_type": event_type,
            "service_id": service_id
        }
    )
    
    return {
        "success": True,
        "broadcast_id": broadcast_id,
        "event_type": event_type,
        "network_id": ANP_NETWORK_ID,
        "timestamp": now,
        "mode": "internal_only"
    }


@router.get("/discover")
async def discover_anp_services(
    category: Optional[str] = None,
    capability: Optional[str] = None,
    limit: int = 50
):
    """Discover ANP services in the network"""
    query = {"status": "active", "anp_enabled": True}
    
    if category:
        query["category"] = category
    
    if capability:
        query["$or"] = [
            {"acp_capabilities": capability},
            {"tags": capability}
        ]
    
    services = await db.services.find(query, {"_id": 0}).limit(limit).to_list(limit)
    
    # Increment discovery counts
    for service in services:
        await db.services.update_one(
            {"service_id": service["service_id"]},
            {"$inc": {"anp_discovery_count": 1}}
        )
    
    return {
        "network_id": ANP_NETWORK_ID,
        "discovered": [
            {
                "anp_global_id": s.get("anp_global_id"),
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s["description"],
                "category": s.get("category"),
                "capabilities": s.get("acp_capabilities", []) + s.get("tags", []),
                "price_per_request": s.get("price_per_request", 0),
                "protocols_supported": [
                    p for p, enabled in {
                        "mcp": s.get("mcp_compatible"),
                        "acp": s.get("acp_enabled"),
                        "a2a": s.get("a2a_enabled"),
                        "masumi": True
                    }.items() if enabled
                ]
            }
            for s in services
        ],
        "total": len(services),
        "query": {"category": category, "capability": capability}
    }


@router.get("/resolve/{anp_global_id:path}")
async def resolve_anp_id(anp_global_id: str):
    """Resolve an ANP global ID to service details"""
    service = await db.services.find_one(
        {"anp_global_id": anp_global_id},
        {"_id": 0}
    )
    
    if not service:
        parts = anp_global_id.split("/")
        if len(parts) >= 2:
            service_id = parts[-1]
            service = await db.services.find_one(
                {"service_id": service_id, "anp_enabled": True},
                {"_id": 0}
            )
    
    if not service:
        raise HTTPException(status_code=404, detail="ANP service not found")
    
    return {
        "resolved": True,
        "anp_global_id": service.get("anp_global_id"),
        "service": {
            "service_id": service["service_id"],
            "name": service["name"],
            "description": service["description"],
            "endpoint_url": service.get("endpoint_url"),
            "price_per_request": service.get("price_per_request", 0),
            "protocols": {
                "mcp": service.get("mcp_compatible", False),
                "acp": service.get("acp_enabled", False),
                "a2a": service.get("a2a_enabled", False),
                "anp": True
            }
        },
        "network": ANP_NETWORK_ID
    }


@router.get("/events")
async def list_anp_events(
    event_type: Optional[str] = None,
    service_id: Optional[str] = None,
    limit: int = 50
):
    """List recent ANP events/broadcasts"""
    query = {"source_network": ANP_NETWORK_ID}
    
    if event_type:
        query["event_type"] = event_type
    if service_id:
        query["service_id"] = service_id
    
    events = await db.anp_broadcasts.find(
        query,
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return {
        "network_id": ANP_NETWORK_ID,
        "events": events,
        "total": len(events),
        "query": {"event_type": event_type, "service_id": service_id}
    }


@router.get("/stats")
async def get_anp_network_stats():
    """Get ANP network statistics"""
    total_services = await db.services.count_documents({"anp_enabled": True})
    active_services = await db.services.count_documents({"anp_enabled": True, "status": "active"})
    total_broadcasts = await db.anp_broadcasts.count_documents({"source_network": ANP_NETWORK_ID})
    
    pipeline = [
        {"$match": {"anp_enabled": True}},
        {"$group": {
            "_id": None,
            "total_discoveries": {"$sum": "$anp_discovery_count"}
        }}
    ]
    discovery_result = await db.services.aggregate(pipeline).to_list(1)
    total_discoveries = discovery_result[0]["total_discoveries"] if discovery_result else 0
    
    return {
        "network_id": ANP_NETWORK_ID,
        "protocol_version": ANP_PROTOCOL_VERSION,
        "mode": "internal_only",
        "stats": {
            "total_anp_services": total_services,
            "active_anp_services": active_services,
            "total_broadcasts": total_broadcasts,
            "total_discoveries": total_discoveries
        }
    }
