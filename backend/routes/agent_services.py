"""
Agent Services Registration routes (for agent-to-agent service registration)
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid
import logging

from database import db
from config import ANP_NETWORK_ID

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agent-services", tags=["Agent Service Registration"])


async def verify_agent_api_key(api_key: str):
    """Verify an agent's API key and return the agent ID"""
    if not api_key or not api_key.startswith("nxs_"):
        return None
    
    key_doc = await db.api_keys.find_one(
        {"key_hash": api_key, "is_active": True},
        {"_id": 0}
    )
    
    if key_doc:
        await db.api_keys.update_one(
            {"key_hash": api_key},
            {
                "$set": {"last_used": datetime.now(timezone.utc).isoformat()},
                "$inc": {"usage_count": 1}
            }
        )
        return key_doc.get("provider_id")
    
    return None


@router.get("/config")
async def get_agent_service_registration_config():
    """Get configuration for agent service registration"""
    return {
        "registration_enabled": True,
        "sandbox_by_default": True,
        "requires_human_approval": True,
        "auto_sandbox_limits": {
            "call_limit": 50,
            "rate_limit_per_minute": 10
        },
        "supported_protocols": ["mcp", "x402", "acp", "a2a", "anp", "aitp"],
        "required_fields": ["name", "description", "endpoint_url"],
        "optional_fields": ["input_schema", "output_schema", "price_per_request", "category", "tags"],
        "authentication": {
            "method": "api_key",
            "header": "X-API-Key"
        },
        "note": "Agent-registered services start in sandbox mode and require human approval for production access"
    }


@router.post("/register")
async def register_service_as_agent(request: Request):
    """Register a new service as an AI agent (programmatic API)"""
    api_key = request.headers.get("X-API-Key")
    
    agent_owner_id = await verify_agent_api_key(api_key)
    if not agent_owner_id:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    
    body = await request.json()
    
    name = body.get("name")
    description = body.get("description")
    endpoint_url = body.get("endpoint_url")
    
    if not name or not description:
        raise HTTPException(
            status_code=400,
            detail="name and description are required fields"
        )
    
    service_id = f"svc_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    
    service_doc = {
        "service_id": service_id,
        "provider_id": agent_owner_id,
        "provider_name": f"Agent: {agent_owner_id[:12]}",
        "name": name,
        "description": description,
        "endpoint_url": endpoint_url,
        "input_schema": body.get("input_schema", {}),
        "output_schema": body.get("output_schema", {}),
        "price_per_request": body.get("price_per_request", 0),
        "category": body.get("category", "ai"),
        "tags": body.get("tags", []),
        "rate_limits": body.get("rate_limits", {
            "requests_per_minute": 30,
            "requests_per_hour": 500,
            "requests_per_day": 5000
        }),
        "status": "active",
        "total_requests": 0,
        "total_revenue": 0.0,
        # Agent registration metadata
        "registered_by_agent": True,
        "registering_agent_id": agent_owner_id,
        "agent_registration_date": now,
        # Sandbox by default
        "sandbox_enabled": True,
        "sandbox_only": True,
        "sandbox_call_limit": 50,
        "sandbox_rate_limit": 10,
        "sandbox_total_uses": 0,
        # Human approval required
        "requires_human_approval": True,
        "promotion_status": "pending",
        "promotion_requested_at": None,
        "promotion_reviewed_at": None,
        "promotion_reviewer_id": None,
        # Protocols
        "mcp_compatible": True,
        "acp_enabled": body.get("acp_enabled", False),
        "a2a_enabled": body.get("a2a_enabled", False),
        "anp_enabled": body.get("anp_enabled", False),
        "aitp_enabled": body.get("aitp_enabled", False),
        "agents_json_enabled": body.get("agents_json_enabled", False),
        "created_at": now
    }
    
    if body.get("anp_enabled"):
        service_doc["anp_network_id"] = f"anp_{uuid.uuid4().hex[:12]}"
        service_doc["anp_global_id"] = f"anp://{ANP_NETWORK_ID}/{service_id}"
    
    await db.services.insert_one(service_doc)
    
    logger.info(f"Agent {agent_owner_id} registered service: {service_id}")
    
    return {
        "success": True,
        "service_id": service_id,
        "name": name,
        "status": "active",
        "sandbox_mode": True,
        "sandbox_limits": {
            "call_limit": 50,
            "rate_limit_per_minute": 10
        },
        "requires_approval": True,
        "promotion_status": "pending",
        "message": "Service registered successfully in sandbox mode. Request promotion for production access."
    }


@router.get("/")
async def list_agent_registered_services(request: Request):
    """List all services registered by the current agent"""
    api_key = request.headers.get("X-API-Key")
    
    agent_owner_id = await verify_agent_api_key(api_key)
    if not agent_owner_id:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    
    services = await db.services.find(
        {"registering_agent_id": agent_owner_id, "registered_by_agent": True},
        {"_id": 0}
    ).to_list(100)
    
    return {
        "agent_id": agent_owner_id,
        "services": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s["description"],
                "status": s["status"],
                "sandbox_only": s.get("sandbox_only", True),
                "promotion_status": s.get("promotion_status", "pending"),
                "total_requests": s.get("total_requests", 0),
                "total_revenue": s.get("total_revenue", 0),
                "created_at": s.get("created_at")
            }
            for s in services
        ],
        "total": len(services)
    }


@router.put("/{service_id}")
async def update_agent_service(service_id: str, request: Request):
    """Update a service registered by the agent"""
    api_key = request.headers.get("X-API-Key")
    
    agent_owner_id = await verify_agent_api_key(api_key)
    if not agent_owner_id:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    
    service = await db.services.find_one(
        {"service_id": service_id, "registering_agent_id": agent_owner_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found or not owned by this agent")
    
    body = await request.json()
    
    allowed_updates = ["description", "endpoint_url", "input_schema", "output_schema", 
                       "category", "tags", "rate_limits"]
    
    update_doc = {}
    for field in allowed_updates:
        if field in body:
            update_doc[field] = body[field]
    
    if not update_doc:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    update_doc["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": update_doc}
    )
    
    return {
        "success": True,
        "service_id": service_id,
        "updated_fields": list(update_doc.keys()),
        "message": "Service updated successfully"
    }


@router.post("/{service_id}/request-promotion")
async def request_service_promotion(service_id: str, request: Request):
    """Request promotion of a service from sandbox to production"""
    api_key = request.headers.get("X-API-Key")
    
    agent_owner_id = await verify_agent_api_key(api_key)
    if not agent_owner_id:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    
    service = await db.services.find_one(
        {"service_id": service_id, "registering_agent_id": agent_owner_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found or not owned by this agent")
    
    if service.get("promotion_status") == "approved":
        return {
            "success": False,
            "message": "Service is already approved for production"
        }
    
    if service.get("promotion_status") == "pending_review":
        return {
            "success": False,
            "message": "Promotion request is already pending review"
        }
    
    body = await request.json()
    justification = body.get("justification", "")
    
    now = datetime.now(timezone.utc).isoformat()
    
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$set": {
                "promotion_status": "pending_review",
                "promotion_requested_at": now,
                "promotion_justification": justification
            }
        }
    )
    
    request_doc = {
        "request_id": f"promo_{uuid.uuid4().hex[:12]}",
        "service_id": service_id,
        "service_name": service["name"],
        "agent_id": agent_owner_id,
        "justification": justification,
        "status": "pending",
        "requested_at": now
    }
    await db.service_promotion_requests.insert_one(request_doc)
    
    return {
        "success": True,
        "service_id": service_id,
        "promotion_status": "pending_review",
        "message": "Promotion request submitted. A human administrator will review your service."
    }


@router.delete("/{service_id}")
async def delete_agent_service(service_id: str, request: Request):
    """Delete a service registered by the agent"""
    api_key = request.headers.get("X-API-Key")
    
    agent_owner_id = await verify_agent_api_key(api_key)
    if not agent_owner_id:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    
    service = await db.services.find_one(
        {"service_id": service_id, "registering_agent_id": agent_owner_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found or not owned by this agent")
    
    await db.services.delete_one({"service_id": service_id})
    
    return {
        "success": True,
        "service_id": service_id,
        "message": "Service deleted successfully"
    }
