"""
Admin Approval Interface API - Review and approve agent-registered services
"""
from fastapi import APIRouter, HTTPException, Request
from typing import Optional
from datetime import datetime, timezone
import uuid
import logging

from database import db
from routes.auth import require_auth
from services.websocket import ws_manager, WSEventType
from utils.webhooks import trigger_webhooks

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/approvals", tags=["Admin Approvals"])


async def require_admin(request: Request):
    """Verify user is an admin"""
    user = await require_auth(request)
    user_data = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    if not user_data or user_data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user, user_data


async def log_audit_action(
    admin_id: str,
    action: str,
    resource_type: str,
    resource_id: str,
    details: dict,
    outcome: str = "success"
):
    """Log an auditable admin action"""
    audit_doc = {
        "audit_id": f"audit_{uuid.uuid4().hex[:12]}",
        "admin_id": admin_id,
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "details": details,
        "outcome": outcome,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "ip_address": None  # Would capture from request in production
    }
    await db.admin_audit_logs.insert_one(audit_doc)
    logger.info(f"Admin audit: {action} on {resource_type}/{resource_id} by {admin_id}")
    return audit_doc


@router.get("/pending")
async def list_pending_approvals(
    request: Request,
    status: Optional[str] = "pending_review",
    category: Optional[str] = None,
    sort_by: str = "requested_at",
    limit: int = 50,
    skip: int = 0
):
    """List services pending admin approval"""
    user, user_data = await require_admin(request)
    
    # Build query for agent-registered, sandbox-only services
    query = {
        "registered_by_agent": True,
        "sandbox_only": True
    }
    
    if status:
        query["promotion_status"] = status
    
    if category:
        query["category"] = category
    
    # Get services
    sort_field = "promotion_requested_at" if sort_by == "requested_at" else "created_at"
    services = await db.services.find(
        query,
        {"_id": 0}
    ).sort(sort_field, -1).skip(skip).limit(limit).to_list(limit)
    
    total = await db.services.count_documents(query)
    
    # Enrich with sandbox usage metrics
    enriched_services = []
    for service in services:
        # Get sandbox usage
        sandbox_usage = await db.sandbox_usage.count_documents(
            {"service_id": service["service_id"]}
        )
        
        # Get unique agents who used sandbox
        pipeline = [
            {"$match": {"service_id": service["service_id"]}},
            {"$group": {"_id": "$agent_id"}},
            {"$count": "unique_agents"}
        ]
        agent_count = await db.sandbox_usage.aggregate(pipeline).to_list(1)
        unique_agents = agent_count[0]["unique_agents"] if agent_count else 0
        
        # Check agents.json
        agents_json = None
        if service.get("agents_json_enabled"):
            if service.get("agents_json_url"):
                agents_json = {"type": "custom_url", "url": service["agents_json_url"]}
            else:
                agents_json = {"type": "auto_generated"}
        
        enriched_services.append({
            "service_id": service["service_id"],
            "name": service["name"],
            "description": service.get("description", ""),
            "category": service.get("category", "uncategorized"),
            "tags": service.get("tags", []),
            "endpoint_url": service.get("endpoint_url"),
            "price_per_request": service.get("price_per_request", 0),
            "registering_agent_id": service.get("registering_agent_id"),
            "agent_registration_date": service.get("agent_registration_date"),
            "promotion_status": service.get("promotion_status", "pending"),
            "promotion_requested_at": service.get("promotion_requested_at"),
            "promotion_justification": service.get("promotion_justification", ""),
            "protocols": {
                "mcp_compatible": service.get("mcp_compatible", False),
                "acp_enabled": service.get("acp_enabled", False),
                "a2a_enabled": service.get("a2a_enabled", False),
                "anp_enabled": service.get("anp_enabled", False),
                "aitp_enabled": service.get("aitp_enabled", False),
                "agents_json_enabled": service.get("agents_json_enabled", False)
            },
            "agents_json": agents_json,
            "sandbox_config": {
                "call_limit": service.get("sandbox_call_limit", 0),
                "rate_limit": service.get("sandbox_rate_limit", 0),
                "total_uses": service.get("sandbox_total_uses", 0)
            },
            "metrics": {
                "sandbox_calls": sandbox_usage,
                "unique_agents": unique_agents,
                "total_requests": service.get("total_requests", 0)
            },
            "input_schema": service.get("input_schema", {}),
            "output_schema": service.get("output_schema", {}),
            "created_at": service.get("created_at")
        })
    
    # Get status counts
    status_counts = {}
    for s in ["pending", "pending_review", "approved", "rejected"]:
        status_counts[s] = await db.services.count_documents({
            "registered_by_agent": True,
            "promotion_status": s
        })
    
    return {
        "services": enriched_services,
        "total": total,
        "limit": limit,
        "skip": skip,
        "status_counts": status_counts
    }


@router.get("/service/{service_id}")
async def get_service_approval_details(service_id: str, request: Request):
    """Get detailed information about a service pending approval"""
    user, user_data = await require_admin(request)
    
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Get sandbox logs
    sandbox_logs = await db.sandbox_logs.find(
        {"service_id": service_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(20).to_list(20)
    
    # Get unique agents
    pipeline = [
        {"$match": {"service_id": service_id}},
        {"$group": {
            "_id": "$agent_id",
            "calls": {"$sum": 1},
            "last_call": {"$max": "$timestamp"}
        }},
        {"$sort": {"calls": -1}},
        {"$limit": 10}
    ]
    agent_usage = await db.sandbox_logs.aggregate(pipeline).to_list(10)
    
    # Get previous approval history if any
    approval_history = await db.admin_audit_logs.find(
        {"resource_id": service_id, "resource_type": "service_approval"},
        {"_id": 0}
    ).sort("timestamp", -1).limit(10).to_list(10)
    
    # Get agents.json if enabled
    agents_json_data = None
    if service.get("agents_json_enabled"):
        if service.get("agents_json_url"):
            agents_json_data = {
                "type": "custom_url",
                "url": service["agents_json_url"],
                "note": "External agents.json URL provided by agent"
            }
        else:
            # Generate preview of auto-generated agents.json
            agents_json_data = {
                "type": "auto_generated",
                "preview": {
                    "agent": {
                        "id": service_id,
                        "name": service["name"],
                        "description": service.get("description", "")[:200]
                    },
                    "capabilities": [
                        p for p, enabled in {
                            "mcp": service.get("mcp_compatible"),
                            "sandbox": service.get("sandbox_enabled"),
                            "acp": service.get("acp_enabled"),
                            "a2a": service.get("a2a_enabled"),
                            "anp": service.get("anp_enabled"),
                            "aitp": service.get("aitp_enabled")
                        }.items() if enabled
                    ],
                    "payment": {
                        "methods": [{"type": "credits", "price": service.get("price_per_request", 0)}]
                    }
                }
            }
    
    return {
        "service": {
            "service_id": service_id,
            "name": service["name"],
            "description": service.get("description", ""),
            "endpoint_url": service.get("endpoint_url"),
            "category": service.get("category"),
            "tags": service.get("tags", []),
            "price_per_request": service.get("price_per_request", 0),
            "input_schema": service.get("input_schema", {}),
            "output_schema": service.get("output_schema", {}),
            "rate_limits": service.get("rate_limits", {}),
            "status": service.get("status"),
            "created_at": service.get("created_at")
        },
        "registration": {
            "registered_by_agent": service.get("registered_by_agent", False),
            "registering_agent_id": service.get("registering_agent_id"),
            "agent_registration_date": service.get("agent_registration_date"),
            "promotion_status": service.get("promotion_status"),
            "promotion_requested_at": service.get("promotion_requested_at"),
            "promotion_justification": service.get("promotion_justification", ""),
            "sandbox_only": service.get("sandbox_only", True)
        },
        "protocols": {
            "mcp_compatible": service.get("mcp_compatible", False),
            "acp_enabled": service.get("acp_enabled", False),
            "a2a_enabled": service.get("a2a_enabled", False),
            "anp_enabled": service.get("anp_enabled", False),
            "aitp_enabled": service.get("aitp_enabled", False),
            "agents_json_enabled": service.get("agents_json_enabled", False),
            "x402_enabled": service.get("x402_enabled", False)
        },
        "agents_json": agents_json_data,
        "sandbox": {
            "enabled": service.get("sandbox_enabled", False),
            "call_limit": service.get("sandbox_call_limit", 0),
            "rate_limit": service.get("sandbox_rate_limit", 0),
            "total_uses": service.get("sandbox_total_uses", 0)
        },
        "usage_metrics": {
            "sandbox_calls": len(sandbox_logs),
            "unique_agents": len(agent_usage),
            "total_requests": service.get("total_requests", 0),
            "total_revenue": service.get("total_revenue", 0)
        },
        "agent_usage": agent_usage,
        "recent_sandbox_logs": sandbox_logs[:10],
        "approval_history": approval_history
    }


@router.post("/service/{service_id}/approve")
async def approve_service(service_id: str, request: Request):
    """Approve a service for production access"""
    user, user_data = await require_admin(request)
    
    body = await request.json()
    notes = body.get("notes", "")
    
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if not service.get("registered_by_agent"):
        raise HTTPException(
            status_code=400, 
            detail="Only agent-registered services require approval"
        )
    
    if service.get("promotion_status") == "approved":
        raise HTTPException(
            status_code=400,
            detail="Service is already approved"
        )
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Update service
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$set": {
                "promotion_status": "approved",
                "promotion_reviewed_at": now,
                "promotion_reviewer_id": user.user_id,
                "promotion_notes": notes,
                "sandbox_only": False,
                "requires_human_approval": False,
                "approved_at": now
            }
        }
    )
    
    # Update promotion request if exists
    await db.service_promotion_requests.update_one(
        {"service_id": service_id, "status": {"$in": ["pending", "pending_review"]}},
        {
            "$set": {
                "status": "approved",
                "reviewed_at": now,
                "reviewer_id": user.user_id,
                "review_notes": notes
            }
        }
    )
    
    # Log audit action
    await log_audit_action(
        admin_id=user.user_id,
        action="approve_service",
        resource_type="service_approval",
        resource_id=service_id,
        details={
            "service_name": service["name"],
            "registering_agent_id": service.get("registering_agent_id"),
            "notes": notes,
            "previous_status": service.get("promotion_status")
        },
        outcome="success"
    )
    
    # Notify via WebSocket
    await ws_manager.notify_event(
        WSEventType.SERVICE_STATUS,
        service.get("registering_agent_id"),
        {
            "service_id": service_id,
            "event": "promotion_approved",
            "message": f"Service '{service['name']}' has been approved for production"
        }
    )
    
    return {
        "success": True,
        "service_id": service_id,
        "name": service["name"],
        "decision": "approved",
        "sandbox_only": False,
        "reviewed_at": now,
        "reviewer_id": user.user_id,
        "message": "Service approved for production. It is now accessible outside sandbox mode."
    }


@router.post("/service/{service_id}/reject")
async def reject_service(service_id: str, request: Request):
    """Reject a service promotion request"""
    user, user_data = await require_admin(request)
    
    body = await request.json()
    reason = body.get("reason", "")
    notes = body.get("notes", "")
    
    if not reason:
        raise HTTPException(
            status_code=400,
            detail="Rejection reason is required"
        )
    
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if not service.get("registered_by_agent"):
        raise HTTPException(
            status_code=400,
            detail="Only agent-registered services require approval"
        )
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Update service
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$set": {
                "promotion_status": "rejected",
                "promotion_reviewed_at": now,
                "promotion_reviewer_id": user.user_id,
                "promotion_rejection_reason": reason,
                "promotion_notes": notes,
                "sandbox_only": True  # Keep in sandbox
            }
        }
    )
    
    # Update promotion request if exists
    await db.service_promotion_requests.update_one(
        {"service_id": service_id, "status": {"$in": ["pending", "pending_review"]}},
        {
            "$set": {
                "status": "rejected",
                "reviewed_at": now,
                "reviewer_id": user.user_id,
                "rejection_reason": reason,
                "review_notes": notes
            }
        }
    )
    
    # Log audit action
    await log_audit_action(
        admin_id=user.user_id,
        action="reject_service",
        resource_type="service_approval",
        resource_id=service_id,
        details={
            "service_name": service["name"],
            "registering_agent_id": service.get("registering_agent_id"),
            "reason": reason,
            "notes": notes,
            "previous_status": service.get("promotion_status")
        },
        outcome="success"
    )
    
    # Notify via WebSocket
    await ws_manager.notify_event(
        WSEventType.SERVICE_STATUS,
        service.get("registering_agent_id"),
        {
            "service_id": service_id,
            "event": "promotion_rejected",
            "reason": reason,
            "message": f"Service '{service['name']}' promotion was rejected"
        }
    )
    
    return {
        "success": True,
        "service_id": service_id,
        "name": service["name"],
        "decision": "rejected",
        "reason": reason,
        "sandbox_only": True,
        "reviewed_at": now,
        "reviewer_id": user.user_id,
        "message": "Service promotion rejected. The agent can address the concerns and request promotion again."
    }


@router.get("/audit-log")
async def get_approval_audit_log(
    request: Request,
    action: Optional[str] = None,
    admin_id: Optional[str] = None,
    days: int = 30,
    limit: int = 100
):
    """Get audit log of admin approval actions"""
    user, user_data = await require_admin(request)
    
    query = {"resource_type": "service_approval"}
    
    if action:
        query["action"] = action
    
    if admin_id:
        query["admin_id"] = admin_id
    
    # Time filter
    from datetime import timedelta
    start_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    query["timestamp"] = {"$gte": start_date}
    
    logs = await db.admin_audit_logs.find(
        query,
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    # Get action counts
    action_counts = {}
    for a in ["approve_service", "reject_service"]:
        action_counts[a] = await db.admin_audit_logs.count_documents({
            "resource_type": "service_approval",
            "action": a,
            "timestamp": {"$gte": start_date}
        })
    
    return {
        "logs": logs,
        "total": len(logs),
        "action_counts": action_counts,
        "filters": {
            "action": action,
            "admin_id": admin_id,
            "days": days
        }
    }


@router.get("/stats")
async def get_approval_stats(request: Request):
    """Get approval workflow statistics"""
    user, user_data = await require_admin(request)
    
    # Count services by promotion status
    pending = await db.services.count_documents({
        "registered_by_agent": True,
        "promotion_status": {"$in": ["pending", "pending_review"]}
    })
    
    approved = await db.services.count_documents({
        "registered_by_agent": True,
        "promotion_status": "approved"
    })
    
    rejected = await db.services.count_documents({
        "registered_by_agent": True,
        "promotion_status": "rejected"
    })
    
    total_agent_services = await db.services.count_documents({
        "registered_by_agent": True
    })
    
    # Get recent activity
    from datetime import timedelta
    seven_days_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    
    recent_approvals = await db.admin_audit_logs.count_documents({
        "resource_type": "service_approval",
        "action": "approve_service",
        "timestamp": {"$gte": seven_days_ago}
    })
    
    recent_rejections = await db.admin_audit_logs.count_documents({
        "resource_type": "service_approval",
        "action": "reject_service",
        "timestamp": {"$gte": seven_days_ago}
    })
    
    return {
        "total_agent_services": total_agent_services,
        "status_breakdown": {
            "pending_review": pending,
            "approved": approved,
            "rejected": rejected
        },
        "approval_rate": round((approved / (approved + rejected) * 100) if (approved + rejected) > 0 else 0),
        "last_7_days": {
            "approvals": recent_approvals,
            "rejections": recent_rejections
        }
    }
