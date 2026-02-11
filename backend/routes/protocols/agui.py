"""
AG-UI (Agent Graphical User Interface) Protocol routes
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid
import logging

from database import db
from routes.auth import require_auth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agui", tags=["AG-UI Protocol"])


@router.get("/services")
async def list_agui_services():
    """List all AG-UI enabled services"""
    services = await db.services.find(
        {"status": "active", "agui_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s["description"],
                "agui_endpoint": s.get("agui_endpoint"),
                "agui_requires_approval": s.get("agui_requires_approval", False),
                "agui_preview_url": s.get("agui_preview_url"),
                "agui_interaction_count": s.get("agui_interaction_count", 0),
                "price_per_request": s.get("price_per_request", 0)
            }
            for s in services
        ],
        "total": len(services),
        "protocol": "AG-UI",
        "version": "1.0"
    }


@router.post("/interact/{service_id}")
async def agui_interact(service_id: str, request: Request):
    """Record an AG-UI interaction with a service"""
    body = await request.json()
    
    service = await db.services.find_one(
        {"service_id": service_id, "agui_enabled": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="AG-UI enabled service not found")
    
    agent_id = body.get("agent_id")
    interaction_type = body.get("interaction_type", "view")
    ui_element = body.get("ui_element")
    payload = body.get("payload", {})
    
    if not agent_id:
        raise HTTPException(status_code=400, detail="agent_id required")
    
    if service.get("agui_requires_approval") and interaction_type in ["action", "submit"]:
        return {
            "success": False,
            "requires_approval": True,
            "message": "This action requires human approval before execution",
            "approval_request_id": f"apr_{uuid.uuid4().hex[:12]}"
        }
    
    interaction_id = f"agui_{uuid.uuid4().hex[:16]}"
    now = datetime.now(timezone.utc).isoformat()
    
    interaction_doc = {
        "interaction_id": interaction_id,
        "service_id": service_id,
        "agent_id": agent_id,
        "interaction_type": interaction_type,
        "ui_element": ui_element,
        "payload": payload,
        "timestamp": now,
        "status": "completed"
    }
    await db.agui_interactions.insert_one(interaction_doc)
    
    await db.services.update_one(
        {"service_id": service_id},
        {"$inc": {"agui_interaction_count": 1}}
    )
    
    mock_response = {
        "status": "success",
        "ui_update": {
            "type": "feedback",
            "message": f"Interaction recorded: {interaction_type}",
            "element": ui_element
        }
    }
    
    return {
        "success": True,
        "interaction_id": interaction_id,
        "response": mock_response,
        "timestamp": now
    }


@router.get("/preview/{service_id}")
async def get_agui_preview(service_id: str):
    """Get AG-UI preview configuration for a service"""
    service = await db.services.find_one(
        {"service_id": service_id, "agui_enabled": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="AG-UI enabled service not found")
    
    return {
        "service_id": service_id,
        "name": service["name"],
        "preview_url": service.get("agui_preview_url"),
        "agui_endpoint": service.get("agui_endpoint"),
        "requires_approval": service.get("agui_requires_approval", False),
        "ui_schema": {
            "type": "form",
            "title": service["name"],
            "description": service["description"],
            "fields": [
                {"name": k, "type": "text", "label": k}
                for k in service.get("input_schema", {}).keys()
            ],
            "submit_button": "Execute"
        }
    }


@router.get("/interactions/{service_id}")
async def get_agui_interactions(service_id: str, limit: int = 50):
    """Get recent AG-UI interactions for a service"""
    interactions = await db.agui_interactions.find(
        {"service_id": service_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return {
        "service_id": service_id,
        "interactions": interactions,
        "count": len(interactions)
    }


@router.post("/approval/{approval_request_id}")
async def handle_agui_approval(approval_request_id: str, request: Request):
    """Handle human approval for AG-UI actions"""
    user = await require_auth(request)
    body = await request.json()
    
    decision = body.get("decision")
    
    if decision not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="decision must be 'approve' or 'reject'")
    
    now = datetime.now(timezone.utc).isoformat()
    
    approval_doc = {
        "approval_request_id": approval_request_id,
        "decision": decision,
        "decided_by": user.user_id,
        "decided_at": now
    }
    await db.agui_approvals.insert_one(approval_doc)
    
    return {
        "success": True,
        "approval_request_id": approval_request_id,
        "decision": decision,
        "decided_at": now
    }
