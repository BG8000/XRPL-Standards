"""
A2A (Agent-to-Agent) Protocol routes
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid
import logging

from database import db
from routes.auth import require_auth
from services.websocket import ws_manager, WSEventType
from utils.webhooks import trigger_webhooks

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/a2a", tags=["A2A Protocol"])


@router.get("/services")
async def list_a2a_services():
    """List all A2A-enabled services"""
    services = await db.services.find(
        {"status": "active", "a2a_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s["description"],
                "a2a_endpoint": s.get("a2a_endpoint"),
                "a2a_callable_by": s.get("a2a_callable_by", []),
                "a2a_can_call": s.get("a2a_can_call", []),
                "a2a_workflow_metadata": s.get("a2a_workflow_metadata"),
                "a2a_call_count": s.get("a2a_call_count", 0),
                "a2a_called_by_count": s.get("a2a_called_by_count", 0),
                "price_per_request": s.get("price_per_request", 0)
            }
            for s in services
        ],
        "total": len(services),
        "protocol": "A2A",
        "version": "1.0"
    }


@router.post("/call/{target_service_id}")
async def a2a_call(target_service_id: str, request: Request):
    """Make an A2A call from one service to another"""
    body = await request.json()
    
    target_service = await db.services.find_one(
        {"service_id": target_service_id, "a2a_enabled": True},
        {"_id": 0}
    )
    
    if not target_service:
        raise HTTPException(status_code=404, detail="A2A-enabled target service not found")
    
    caller_service_id = body.get("caller_service_id")
    caller_agent_id = body.get("caller_agent_id")
    payload = body.get("payload", {})
    workflow_context = body.get("workflow_context")
    
    if not caller_agent_id:
        raise HTTPException(status_code=400, detail="caller_agent_id required")
    
    # Check if caller is allowed
    callable_by = target_service.get("a2a_callable_by", [])
    if callable_by and caller_service_id and caller_service_id not in callable_by:
        raise HTTPException(
            status_code=403, 
            detail=f"Service {caller_service_id} is not authorized to call this service"
        )
    
    call_id = f"a2a_call_{uuid.uuid4().hex[:16]}"
    now = datetime.now(timezone.utc).isoformat()
    
    # Log the A2A call
    a2a_call_doc = {
        "call_id": call_id,
        "caller_service_id": caller_service_id,
        "caller_agent_id": caller_agent_id,
        "target_service_id": target_service_id,
        "payload": payload,
        "workflow_context": workflow_context,
        "timestamp": now,
        "status": "completed"
    }
    await db.a2a_calls.insert_one(a2a_call_doc)
    
    # Update stats
    await db.services.update_one(
        {"service_id": target_service_id},
        {"$inc": {"a2a_called_by_count": 1}}
    )
    
    if caller_service_id:
        await db.services.update_one(
            {"service_id": caller_service_id},
            {"$inc": {"a2a_call_count": 1}}
        )
    
    # Mock response
    response_payload = {
        "status": "success",
        "data": f"A2A response from {target_service['name']}",
        "input_received": payload,
        "workflow_context": workflow_context
    }
    
    # Trigger webhooks
    await trigger_webhooks(
        provider_id=target_service["provider_id"],
        event_type="a2a.call",
        payload={
            "call_id": call_id,
            "caller_service_id": caller_service_id,
            "caller_agent_id": caller_agent_id,
            "target_service_id": target_service_id
        }
    )
    
    # WebSocket notification
    await ws_manager.notify_event(
        WSEventType.A2A_CALL,
        target_service["provider_id"],
        {
            "call_id": call_id,
            "target_service": target_service["name"],
            "caller_agent_id": caller_agent_id
        }
    )
    
    return {
        "success": True,
        "call_id": call_id,
        "response": response_payload,
        "timestamp": now
    }


@router.get("/graph")
async def get_a2a_graph():
    """Get the A2A service interaction graph"""
    services = await db.services.find(
        {"status": "active", "a2a_enabled": True},
        {"_id": 0, "service_id": 1, "name": 1, "a2a_callable_by": 1, "a2a_can_call": 1}
    ).to_list(1000)
    
    nodes = []
    edges = []
    
    service_map = {s["service_id"]: s["name"] for s in services}
    
    for service in services:
        nodes.append({
            "id": service["service_id"],
            "label": service["name"]
        })
        
        for target in service.get("a2a_can_call", []):
            if target in service_map:
                edges.append({
                    "source": service["service_id"],
                    "target": target,
                    "type": "can_call"
                })
    
    return {
        "nodes": nodes,
        "edges": edges,
        "total_services": len(nodes),
        "total_connections": len(edges)
    }


@router.get("/calls/{service_id}")
async def get_a2a_calls_for_service(service_id: str, limit: int = 50):
    """Get recent A2A calls for a service (as caller or target)"""
    calls = await db.a2a_calls.find(
        {
            "$or": [
                {"caller_service_id": service_id},
                {"target_service_id": service_id}
            ]
        },
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return {
        "service_id": service_id,
        "calls": calls,
        "count": len(calls)
    }


@router.post("/workflow")
async def create_a2a_workflow(request: Request):
    """Create a workflow definition for A2A orchestration"""
    user = await require_auth(request)
    body = await request.json()
    
    workflow_id = f"wf_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    
    workflow_doc = {
        "workflow_id": workflow_id,
        "name": body.get("name", "Unnamed Workflow"),
        "description": body.get("description", ""),
        "creator_id": user.user_id,
        "steps": body.get("steps", []),
        "created_at": now,
        "updated_at": now,
        "execution_count": 0
    }
    
    await db.a2a_workflows.insert_one(workflow_doc)
    del workflow_doc["_id"]
    
    return workflow_doc


@router.get("/workflows")
async def list_a2a_workflows(request: Request):
    """List A2A workflows"""
    workflows = await db.a2a_workflows.find(
        {},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    return {"workflows": workflows}
