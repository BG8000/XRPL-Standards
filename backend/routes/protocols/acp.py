"""
ACP (Agent Communication Protocol) routes
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid
import httpx
import logging

from database import db
from routes.auth import require_auth
from services.websocket import ws_manager, WSEventType
from utils.webhooks import trigger_webhooks

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/acp", tags=["ACP Protocol"])


@router.get("/services")
async def list_acp_services():
    """List all ACP-enabled services"""
    services = await db.services.find(
        {"status": "active", "acp_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s["description"],
                "acp_endpoint": s.get("acp_endpoint"),
                "acp_capabilities": s.get("acp_capabilities", []),
                "acp_version": s.get("acp_version", "1.0"),
                "acp_health_status": s.get("acp_health_status", "unknown"),
                "price_per_request": s.get("price_per_request", 0)
            }
            for s in services
        ],
        "total": len(services),
        "protocol": "ACP",
        "version": "1.0"
    }


@router.post("/message/{service_id}")
async def send_acp_message(service_id: str, request: Request):
    """Send an ACP message to a service"""
    body = await request.json()
    
    service = await db.services.find_one(
        {"service_id": service_id, "acp_enabled": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="ACP-enabled service not found")
    
    agent_id = body.get("agent_id")
    message_type = body.get("message_type", "request")
    payload = body.get("payload", {})
    session_id = body.get("session_id")
    
    if not agent_id:
        raise HTTPException(status_code=400, detail="agent_id required")
    
    message_id = f"acp_msg_{uuid.uuid4().hex[:16]}"
    now = datetime.now(timezone.utc).isoformat()
    
    # Log the ACP message
    acp_message_doc = {
        "message_id": message_id,
        "service_id": service_id,
        "agent_id": agent_id,
        "session_id": session_id or f"session_{uuid.uuid4().hex[:8]}",
        "message_type": message_type,
        "payload": payload,
        "timestamp": now,
        "status": "delivered"
    }
    await db.acp_messages.insert_one(acp_message_doc)
    
    # Update service ACP stats
    await db.services.update_one(
        {"service_id": service_id},
        {"$inc": {"acp_message_count": 1, "acp_success_count": 1}}
    )
    
    # Mock response
    response_payload = {
        "status": "acknowledged",
        "data": f"ACP response from {service['name']}",
        "input_received": payload
    }
    
    # Trigger webhooks
    await trigger_webhooks(
        provider_id=service["provider_id"],
        event_type="acp.message",
        payload={
            "message_id": message_id,
            "service_id": service_id,
            "agent_id": agent_id,
            "message_type": message_type
        }
    )
    
    # WebSocket notification
    await ws_manager.notify_event(
        WSEventType.ACP_MESSAGE,
        service["provider_id"],
        {
            "message_id": message_id,
            "service_name": service["name"],
            "agent_id": agent_id,
            "message_type": message_type
        }
    )
    
    return {
        "success": True,
        "message_id": message_id,
        "session_id": acp_message_doc["session_id"],
        "response": response_payload,
        "timestamp": now
    }


@router.get("/health/{service_id}")
async def check_acp_health(service_id: str):
    """Check ACP endpoint health for a service"""
    service = await db.services.find_one(
        {"service_id": service_id, "acp_enabled": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="ACP-enabled service not found")
    
    acp_endpoint = service.get("acp_endpoint")
    now = datetime.now(timezone.utc).isoformat()
    
    if not acp_endpoint:
        # No endpoint configured, assume healthy (mock mode)
        await db.services.update_one(
            {"service_id": service_id},
            {
                "$set": {
                    "acp_health_status": "healthy",
                    "acp_last_health_check": now
                }
            }
        )
        return {
            "service_id": service_id,
            "status": "healthy",
            "mode": "mock",
            "checked_at": now
        }
    
    # Try to reach the endpoint
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{acp_endpoint}/health",
                timeout=5.0
            )
            
            health_status = "healthy" if response.status_code == 200 else "degraded"
    except Exception as e:
        logger.warning(f"ACP health check failed for {service_id}: {e}")
        health_status = "unhealthy"
    
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$set": {
                "acp_health_status": health_status,
                "acp_last_health_check": now
            }
        }
    )
    
    return {
        "service_id": service_id,
        "status": health_status,
        "endpoint": acp_endpoint,
        "checked_at": now
    }


@router.get("/sessions/{agent_id}")
async def get_acp_sessions(agent_id: str, limit: int = 20):
    """Get ACP conversation sessions for an agent"""
    pipeline = [
        {"$match": {"agent_id": agent_id}},
        {
            "$group": {
                "_id": "$session_id",
                "service_id": {"$first": "$service_id"},
                "message_count": {"$sum": 1},
                "first_message": {"$min": "$timestamp"},
                "last_message": {"$max": "$timestamp"}
            }
        },
        {"$sort": {"last_message": -1}},
        {"$limit": limit}
    ]
    
    sessions = await db.acp_messages.aggregate(pipeline).to_list(limit)
    
    return {
        "agent_id": agent_id,
        "sessions": [
            {
                "session_id": s["_id"],
                "service_id": s["service_id"],
                "message_count": s["message_count"],
                "first_message": s["first_message"],
                "last_message": s["last_message"]
            }
            for s in sessions
        ]
    }


@router.get("/messages/{session_id}")
async def get_session_messages(session_id: str, limit: int = 50):
    """Get messages for an ACP session"""
    messages = await db.acp_messages.find(
        {"session_id": session_id},
        {"_id": 0}
    ).sort("timestamp", 1).limit(limit).to_list(limit)
    
    return {
        "session_id": session_id,
        "messages": messages,
        "count": len(messages)
    }
