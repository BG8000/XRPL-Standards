"""
Sandbox Mode routes
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid
import logging

from database import db
from models import MCPToolRequest
from services.behavior import AgentBehaviorSignal, log_agent_behavior
from utils.rate_limiting import check_sandbox_rate_limit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sandbox", tags=["Sandbox Mode"])


@router.get("/services")
async def list_sandbox_services():
    """List all services with sandbox mode enabled"""
    services = await db.services.find(
        {"status": "active", "sandbox_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s["description"],
                "sandbox_call_limit": s.get("sandbox_call_limit", 10),
                "sandbox_rate_limit": s.get("sandbox_rate_limit", 5),
                "sandbox_endpoints": s.get("sandbox_endpoints", []),
                "price_per_request": s.get("price_per_request", 0),
                "category": s.get("category"),
                "sandbox_only": s.get("sandbox_only", False),
                "registered_by_agent": s.get("registered_by_agent", False)
            }
            for s in services
        ],
        "total": len(services)
    }


@router.get("/usage/{agent_id}")
async def get_sandbox_usage(agent_id: str):
    """Get sandbox usage for an agent across all services"""
    usage = await db.sandbox_usage.find(
        {"agent_id": agent_id},
        {"_id": 0}
    ).to_list(100)
    
    result = []
    for u in usage:
        service = await db.services.find_one(
            {"service_id": u["service_id"]},
            {"_id": 0, "name": 1, "sandbox_call_limit": 1}
        )
        result.append({
            "service_id": u["service_id"],
            "service_name": service.get("name") if service else "Unknown",
            "calls_used": u["calls_used"],
            "call_limit": service.get("sandbox_call_limit", 10) if service else 10,
            "first_used": u.get("first_used"),
            "last_used": u.get("last_used")
        })
    
    return {"agent_id": agent_id, "usage": result}


@router.get("/usage/{agent_id}/{service_id}")
async def get_sandbox_usage_for_service(agent_id: str, service_id: str):
    """Get sandbox usage for a specific service"""
    service = await db.services.find_one(
        {"service_id": service_id, "sandbox_enabled": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found or sandbox not enabled")
    
    usage = await db.sandbox_usage.find_one(
        {"agent_id": agent_id, "service_id": service_id},
        {"_id": 0}
    )
    
    call_limit = service.get("sandbox_call_limit", 10)
    calls_used = usage.get("calls_used", 0) if usage else 0
    
    return {
        "agent_id": agent_id,
        "service_id": service_id,
        "service_name": service.get("name"),
        "calls_used": calls_used,
        "calls_remaining": max(0, call_limit - calls_used),
        "call_limit": call_limit,
        "rate_limit_per_minute": service.get("sandbox_rate_limit", 5)
    }


@router.post("/execute")
async def execute_sandbox_tool(tool_request: MCPToolRequest):
    """Execute a tool in sandbox mode (free, limited calls)"""
    service = await db.services.find_one({
        "$or": [
            {"name": {"$regex": f"^{tool_request.tool_name}$", "$options": "i"}},
            {"service_id": tool_request.tool_name}
        ],
        "status": "active",
        "sandbox_enabled": True
    }, {"_id": 0})
    
    if not service:
        return {"success": False, "error": "Tool not found or sandbox not enabled"}
    
    # Check sandbox rate limit
    is_allowed, rate_info = await check_sandbox_rate_limit(
        tool_request.agent_id, 
        service["service_id"]
    )
    if not is_allowed:
        return {
            "success": False,
            "error": f"Sandbox rate limit exceeded. Wait {rate_info['retry_after']} seconds.",
            "rate_info": rate_info
        }
    
    # Check sandbox usage limit
    call_limit = service.get("sandbox_call_limit", 10)
    usage = await db.sandbox_usage.find_one(
        {"agent_id": tool_request.agent_id, "service_id": service["service_id"]},
        {"_id": 0}
    )
    
    calls_used = usage.get("calls_used", 0) if usage else 0
    
    if calls_used >= call_limit:
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.SANDBOX_EXHAUSTED,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "call_limit": call_limit,
                "calls_used": calls_used,
                "action": "upgrade_to_paid"
            },
            severity="info"
        )
        
        return {
            "success": False,
            "error": f"Sandbox limit reached ({call_limit} calls). Upgrade to paid for unlimited access.",
            "calls_used": calls_used,
            "call_limit": call_limit,
            "upgrade_url": f"/api/mcp/execute?tool_name={tool_request.tool_name}"
        }
    
    # Update sandbox usage
    now = datetime.now(timezone.utc).isoformat()
    if usage:
        await db.sandbox_usage.update_one(
            {"agent_id": tool_request.agent_id, "service_id": service["service_id"]},
            {"$inc": {"calls_used": 1}, "$set": {"last_used": now}}
        )
    else:
        await db.sandbox_usage.insert_one({
            "agent_id": tool_request.agent_id,
            "service_id": service["service_id"],
            "calls_used": 1,
            "first_used": now,
            "last_used": now
        })
    
    # Update service sandbox stats
    await db.services.update_one(
        {"service_id": service["service_id"]},
        {"$inc": {"sandbox_total_uses": 1}}
    )
    
    await log_agent_behavior(
        agent_id=tool_request.agent_id,
        signal_type=AgentBehaviorSignal.SANDBOX_USE,
        service_id=service["service_id"],
        service_name=service["name"],
        details={
            "calls_used": calls_used + 1,
            "calls_remaining": call_limit - calls_used - 1
        },
        severity="info"
    )
    
    # Mock response
    mock_result = {
        "status": "success",
        "data": f"Sandbox response from {service['name']}",
        "input_received": tool_request.parameters,
        "processed_at": now,
        "sandbox_mode": True
    }
    
    return {
        "success": True,
        "result": mock_result,
        "sandbox_info": {
            "calls_used": calls_used + 1,
            "calls_remaining": call_limit - calls_used - 1,
            "call_limit": call_limit
        }
    }


@router.post("/reset/{agent_id}/{service_id}")
async def reset_sandbox_usage(agent_id: str, service_id: str, request: Request):
    """Reset sandbox usage for an agent (provider only)"""
    from routes.auth import require_auth
    user = await require_auth(request)
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    if service["provider_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.sandbox_usage.delete_one({
        "agent_id": agent_id,
        "service_id": service_id
    })
    
    return {
        "message": f"Sandbox usage reset for agent {agent_id}",
        "service_id": service_id
    }
