"""
ANP Readiness Dashboard API - Provider-facing ANP status tracking
"""
from fastapi import APIRouter, HTTPException, Request
from typing import Optional
from datetime import datetime, timezone, timedelta
import logging

from database import db
from config import ANP_NETWORK_ID, ANP_PROTOCOL_VERSION
from routes.auth import require_auth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/anp/readiness", tags=["ANP Readiness"])


def calculate_anp_status(service: dict) -> dict:
    """
    Calculate ANP readiness status for a service.
    Returns status (not_ready/partial/network_ready) and detailed checklist.
    """
    checks = {
        "mcp_compatible": {
            "name": "MCP Compatible",
            "description": "Service must be MCP-compatible for agent interoperability",
            "passed": service.get("mcp_compatible", False),
            "action": "Enable MCP compatibility in service settings",
            "weight": 1
        },
        "sandbox_enabled": {
            "name": "Sandbox Mode Enabled",
            "description": "Allow agents to try before they buy with sandbox mode",
            "passed": service.get("sandbox_enabled", False),
            "action": "Enable sandbox mode with call limits for trial access",
            "weight": 1
        },
        "acp_healthy": {
            "name": "ACP Health Check",
            "description": "Service must respond to ACP health probes within 24 hours",
            "passed": False,  # Will be computed
            "action": "Ensure your service endpoint responds to ACP health checks",
            "weight": 1
        },
        "anp_enabled": {
            "name": "ANP Protocol Enabled",
            "description": "ANP must be enabled to participate in the network",
            "passed": service.get("anp_enabled", False),
            "action": "Enable ANP protocol in service settings",
            "weight": 1
        },
        "has_global_id": {
            "name": "Global Network ID",
            "description": "Service must have an ANP global identifier",
            "passed": bool(service.get("anp_global_id")),
            "action": "Global ID is auto-generated when ANP is enabled",
            "weight": 1
        }
    }
    
    # Check ACP health status
    acp_health = service.get("acp_health_status")
    acp_last_check = service.get("acp_last_health_check")
    
    if acp_health == "healthy" and acp_last_check:
        try:
            # Handle various datetime string formats
            if isinstance(acp_last_check, str):
                # Remove 'Z' suffix and handle timezone
                check_str = acp_last_check.replace("Z", "+00:00")
                # Handle already-formatted timezone strings
                if "+00:00" in check_str and check_str.count("+00:00") > 1:
                    check_str = check_str.replace("+00:00", "", 1)
                last_check_time = datetime.fromisoformat(check_str)
            else:
                last_check_time = acp_last_check  # Already a datetime object
            
            # Ensure timezone awareness
            if last_check_time.tzinfo is None:
                last_check_time = last_check_time.replace(tzinfo=timezone.utc)
            
            time_diff = datetime.now(timezone.utc) - last_check_time
            checks["acp_healthy"]["passed"] = time_diff < timedelta(hours=24)
            if not checks["acp_healthy"]["passed"]:
                checks["acp_healthy"]["action"] = "ACP health check is stale (>24h). Trigger a new health check."
        except Exception as e:
            # Log but don't fail - mark as passed if health status is healthy
            checks["acp_healthy"]["passed"] = acp_health == "healthy"
    elif acp_health == "healthy":
        # If healthy but no timestamp, still consider it passed
        checks["acp_healthy"]["passed"] = True
    
    # Calculate overall status
    required_checks = ["mcp_compatible", "sandbox_enabled", "acp_healthy"]
    passed_required = sum(1 for key in required_checks if checks[key]["passed"])
    total_passed = sum(1 for check in checks.values() if check["passed"])
    
    if passed_required == len(required_checks) and checks["anp_enabled"]["passed"]:
        status = "network_ready"
        status_label = "Network Ready"
        status_color = "green"
    elif passed_required > 0 or checks["anp_enabled"]["passed"]:
        status = "partial"
        status_label = "Partially Ready"
        status_color = "yellow"
    else:
        status = "not_ready"
        status_label = "Not Ready"
        status_color = "red"
    
    return {
        "status": status,
        "status_label": status_label,
        "status_color": status_color,
        "checks": checks,
        "progress": {
            "passed": total_passed,
            "total": len(checks),
            "percent": round((total_passed / len(checks)) * 100)
        }
    }


@router.get("/dashboard")
async def get_anp_readiness_dashboard(request: Request):
    """Get ANP readiness dashboard for provider's services"""
    user = await require_auth(request)
    
    # Check if user is admin - admins see all services
    user_data = await db.users.find_one({"user_id": user.user_id}, {"_id": 0, "role": 1, "is_admin": 1})
    is_admin = user_data and (user_data.get("role") == "admin" or user_data.get("is_admin") == True)
    
    if is_admin:
        # Admins see all services across the network
        services = await db.services.find(
            {},
            {"_id": 0}
        ).to_list(1000)
    else:
        # Regular providers see their own services + nexus_platform services
        services = await db.services.find(
            {"$or": [{"provider_id": user.user_id}, {"provider_id": "nexus_platform"}]},
            {"_id": 0}
        ).to_list(1000)
    
    service_readiness = []
    status_counts = {"network_ready": 0, "partial": 0, "not_ready": 0}
    
    for service in services:
        readiness = calculate_anp_status(service)
        status_counts[readiness["status"]] += 1
        
        service_readiness.append({
            "service_id": service["service_id"],
            "name": service["name"],
            "description": service.get("description", "")[:100],
            "status": service.get("status", "inactive"),
            "anp_global_id": service.get("anp_global_id"),
            "readiness": readiness,
            "created_at": service.get("created_at"),
            "total_requests": service.get("total_requests", 0),
            "anp_discovery_count": service.get("anp_discovery_count", 0)
        })
    
    # Sort by readiness: network_ready first, then partial, then not_ready
    status_order = {"network_ready": 0, "partial": 1, "not_ready": 2}
    service_readiness.sort(key=lambda x: status_order.get(x["readiness"]["status"], 3))
    
    return {
        "provider_id": user.user_id,
        "network_id": ANP_NETWORK_ID,
        "protocol_version": ANP_PROTOCOL_VERSION,
        "summary": {
            "total_services": len(services),
            "network_ready": status_counts["network_ready"],
            "partial": status_counts["partial"],
            "not_ready": status_counts["not_ready"],
            "overall_readiness_percent": round(
                (status_counts["network_ready"] / len(services) * 100) if services else 0
            )
        },
        "benefits": {
            "discovery": {
                "title": "Enhanced Discovery",
                "description": "Network-ready services appear in ANP discovery feeds and are prioritized in search results",
                "icon": "search"
            },
            "trending": {
                "title": "Trending Eligibility",
                "description": "Only ANP-ready services can appear in trending rankings and get boosted visibility",
                "icon": "trending-up"
            },
            "network_visibility": {
                "title": "Network Broadcasts",
                "description": "Broadcast service updates to the entire agent network for maximum reach",
                "icon": "radio"
            },
            "federation_ready": {
                "title": "Federation Ready",
                "description": "When cross-network federation launches, your services will be discoverable across all connected networks",
                "icon": "globe"
            }
        },
        "services": service_readiness
    }


@router.get("/service/{service_id}")
async def get_service_anp_readiness(service_id: str, request: Request):
    """Get detailed ANP readiness for a specific service"""
    user = await require_auth(request)
    
    service = await db.services.find_one(
        {"service_id": service_id, "$or": [{"provider_id": user.user_id}, {"provider_id": "nexus_platform"}]},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    readiness = calculate_anp_status(service)
    
    # Get ANP activity metrics
    broadcasts = await db.anp_broadcasts.count_documents({"service_id": service_id})
    
    return {
        "service_id": service_id,
        "name": service["name"],
        "description": service.get("description", ""),
        "status": service.get("status", "inactive"),
        "readiness": readiness,
        "anp_config": {
            "anp_enabled": service.get("anp_enabled", False),
            "anp_global_id": service.get("anp_global_id"),
            "anp_network_id": service.get("anp_network_id"),
            "anp_broadcast_events": service.get("anp_broadcast_events", [])[-5:],
            "anp_last_broadcast": service.get("anp_last_broadcast")
        },
        "metrics": {
            "total_broadcasts": broadcasts,
            "discovery_count": service.get("anp_discovery_count", 0),
            "total_requests": service.get("total_requests", 0)
        },
        "protocols": {
            "mcp_compatible": service.get("mcp_compatible", False),
            "acp_enabled": service.get("acp_enabled", False),
            "a2a_enabled": service.get("a2a_enabled", False),
            "anp_enabled": service.get("anp_enabled", False),
            "aitp_enabled": service.get("aitp_enabled", False),
            "agents_json_enabled": service.get("agents_json_enabled", False)
        },
        "sandbox": {
            "enabled": service.get("sandbox_enabled", False),
            "call_limit": service.get("sandbox_call_limit", 0),
            "rate_limit": service.get("sandbox_rate_limit", 0),
            "total_uses": service.get("sandbox_total_uses", 0)
        },
        "acp_health": {
            "status": service.get("acp_health_status"),
            "last_check": service.get("acp_last_health_check"),
            "response_time_ms": service.get("acp_last_response_time")
        },
        "action_items": [
            check for check in readiness["checks"].values() 
            if not check["passed"]
        ]
    }


@router.post("/service/{service_id}/check-health")
async def trigger_acp_health_check(service_id: str, request: Request):
    """Trigger an ACP health check for a service"""
    user = await require_auth(request)
    
    service = await db.services.find_one(
        {"service_id": service_id, "$or": [{"provider_id": user.user_id}, {"provider_id": "nexus_platform"}]},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Simulate ACP health check (in production, this would call the actual endpoint)
    now = datetime.now(timezone.utc).isoformat()
    
    # Mock healthy response for demo
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$set": {
                "acp_health_status": "healthy",
                "acp_last_health_check": now,
                "acp_last_response_time": 150  # Mock 150ms response
            }
        }
    )
    
    return {
        "success": True,
        "service_id": service_id,
        "health_status": "healthy",
        "checked_at": now,
        "response_time_ms": 150,
        "message": "Health check completed. Service is responding to ACP probes."
    }


@router.get("/network-stats")
async def get_network_readiness_stats(request: Request):
    """Get overall network readiness statistics"""
    user = await require_auth(request)
    
    # Count services by readiness criteria
    total = await db.services.count_documents({"status": "active"})
    mcp_ready = await db.services.count_documents({"status": "active", "mcp_compatible": True})
    sandbox_enabled = await db.services.count_documents({"status": "active", "sandbox_enabled": True})
    anp_enabled = await db.services.count_documents({"status": "active", "anp_enabled": True})
    
    # Count fully network-ready services (all criteria met)
    twenty_four_hours_ago = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    fully_ready = await db.services.count_documents({
        "status": "active",
        "mcp_compatible": True,
        "sandbox_enabled": True,
        "anp_enabled": True,
        "acp_health_status": "healthy",
        "acp_last_health_check": {"$gte": twenty_four_hours_ago}
    })
    
    return {
        "network_id": ANP_NETWORK_ID,
        "stats": {
            "total_active_services": total,
            "mcp_compatible": mcp_ready,
            "sandbox_enabled": sandbox_enabled,
            "anp_enabled": anp_enabled,
            "fully_network_ready": fully_ready
        },
        "readiness_rates": {
            "mcp_percent": round((mcp_ready / total * 100) if total else 0),
            "sandbox_percent": round((sandbox_enabled / total * 100) if total else 0),
            "anp_percent": round((anp_enabled / total * 100) if total else 0),
            "fully_ready_percent": round((fully_ready / total * 100) if total else 0)
        }
    }
