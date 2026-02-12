"""
Agent Economy API routes

Provides endpoints for:
- Agent status and management
- Event-triggered agent execution
- ANP feed access
- Activity metrics
"""

from fastapi import APIRouter, HTTPException, Request
from typing import Optional, List
from datetime import datetime, timezone
import logging

from database import db
from routes.auth import require_auth
from agents.scheduler import agent_scheduler
from agents.workflow_agent import WorkflowAgent
from services.anp_events import get_anp_feed, get_anp_event_stats, ANPEventType

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agent-economy", tags=["Agent Economy"])


# ============================================================
# Agent Status & Management
# ============================================================

@router.get("/status")
async def get_agent_economy_status():
    """Get status of all marketplace resident agents"""
    try:
        status = await agent_scheduler.get_status()
        return {
            "status": "operational",
            "agents": status["agents"],
            "scheduler": {
                "running": status["scheduler_running"],
                "schedules": status["schedules"],
                "last_runs": status["last_runs"]
            }
        }
    except Exception as e:
        logger.error(f"Error getting agent economy status: {e}")
        return {
            "status": "error",
            "error": str(e)
        }


@router.get("/agents")
async def list_marketplace_agents():
    """List all marketplace resident agents"""
    agents = await db.marketplace_agents.find(
        {"is_marketplace_agent": True},
        {"_id": 0}
    ).to_list(100)
    
    return {
        "agents": agents,
        "total": len(agents)
    }


@router.get("/agents/{agent_type}")
async def get_agent_details(agent_type: str):
    """Get details for a specific agent type"""
    agent = await db.marketplace_agents.find_one(
        {"agent_type": agent_type},
        {"_id": 0}
    )
    
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent type not found: {agent_type}")
    
    # Get recent actions
    recent_actions = await db.agent_actions.find(
        {"agent_type": agent_type},
        {"_id": 0}
    ).sort("timestamp", -1).limit(10).to_list(10)
    
    return {
        "agent": agent,
        "recent_actions": recent_actions
    }


# ============================================================
# Event-Triggered Execution
# ============================================================

@router.post("/trigger/discovery")
async def trigger_discovery_agent(request: Request):
    """Trigger discovery agent (admin only)"""
    user = await require_auth(request)
    
    body = await request.json() if await request.body() else {}
    url = body.get("url")
    
    result = await agent_scheduler.trigger_discovery(url)
    
    return {
        "triggered": True,
        "agent": "discovery",
        "url": url,
        "result": result
    }


@router.post("/trigger/health-check")
async def trigger_health_check_agent(request: Request):
    """Trigger health check agent (admin only)"""
    user = await require_auth(request)
    
    body = await request.json() if await request.body() else {}
    service_id = body.get("service_id")
    
    result = await agent_scheduler.trigger_health_check(service_id)
    
    return {
        "triggered": True,
        "agent": "health_check",
        "service_id": service_id,
        "result": result
    }


@router.post("/trigger/workflow")
async def trigger_workflow_agent(request: Request):
    """Trigger workflow agent (admin only)"""
    user = await require_auth(request)
    
    body = await request.json() if await request.body() else {}
    workflow_id = body.get("workflow_id")
    
    result = await agent_scheduler.trigger_workflow(workflow_id)
    
    return {
        "triggered": True,
        "agent": "workflow",
        "workflow_id": workflow_id,
        "result": result
    }


@router.post("/trigger/recommendation")
async def trigger_recommendation_agent(request: Request):
    """Trigger recommendation agent (admin only)"""
    user = await require_auth(request)
    
    result = await agent_scheduler.trigger_recommendation()
    
    return {
        "triggered": True,
        "agent": "recommendation",
        "result": result
    }


@router.post("/trigger/benchmark")
async def trigger_benchmark_agent(request: Request):
    """Trigger benchmark agent (admin only)"""
    user = await require_auth(request)
    
    body = await request.json() if await request.body() else {}
    category = body.get("category")
    
    result = await agent_scheduler.trigger_benchmark(category)
    
    return {
        "triggered": True,
        "agent": "benchmark",
        "category": category,
        "result": result
    }


@router.post("/trigger/onboarding")
async def trigger_onboarding_agent(request: Request):
    """Trigger onboarding agent (admin only)"""
    user = await require_auth(request)
    
    body = await request.json() if await request.body() else {}
    service_id = body.get("service_id")
    
    result = await agent_scheduler.trigger_onboarding(service_id)
    
    return {
        "triggered": True,
        "agent": "onboarding",
        "service_id": service_id,
        "result": result
    }


@router.post("/trigger/documentation")
async def trigger_documentation_agent(request: Request):
    """Trigger documentation agent (admin only)"""
    user = await require_auth(request)
    
    body = await request.json() if await request.body() else {}
    service_id = body.get("service_id")
    
    result = await agent_scheduler.trigger_documentation(service_id)
    
    return {
        "triggered": True,
        "agent": "documentation",
        "service_id": service_id,
        "result": result
    }


@router.post("/trigger/quality-audit")
async def trigger_quality_audit_agent(request: Request):
    """Trigger quality audit agent (admin only)"""
    user = await require_auth(request)
    
    body = await request.json() if await request.body() else {}
    service_id = body.get("service_id")
    
    result = await agent_scheduler.trigger_quality_audit(service_id)
    
    return {
        "triggered": True,
        "agent": "quality_audit",
        "service_id": service_id,
        "result": result
    }


@router.post("/trigger/test-suite")
async def trigger_test_suite_agent(request: Request):
    """Trigger test suite agent (admin only)"""
    user = await require_auth(request)
    
    body = await request.json() if await request.body() else {}
    service_id = body.get("service_id")
    
    result = await agent_scheduler.trigger_test_suite(service_id)
    
    return {
        "triggered": True,
        "agent": "test_suite",
        "service_id": service_id,
        "result": result
    }


@router.post("/trigger/usage-analytics")
async def trigger_usage_analytics_agent(request: Request):
    """Trigger usage analytics agent (admin only)"""
    user = await require_auth(request)
    
    result = await agent_scheduler.trigger_usage_analytics()
    
    return {
        "triggered": True,
        "agent": "usage_analytics",
        "result": result
    }


@router.post("/trigger/curation")
async def trigger_curation_agent(request: Request):
    """Trigger curation agent (admin only)"""
    user = await require_auth(request)
    
    result = await agent_scheduler.trigger_curation()
    
    return {
        "triggered": True,
        "agent": "curation",
        "result": result
    }


@router.post("/trigger/federation")
async def trigger_federation_agent(request: Request):
    """Trigger federation agent (admin only)"""
    user = await require_auth(request)
    
    result = await agent_scheduler.trigger_federation()
    
    return {
        "triggered": True,
        "agent": "federation",
        "result": result
    }


@router.post("/trigger/arbitrage")
async def trigger_arbitrage_agent(request: Request):
    """Trigger arbitrage agent (admin only)"""
    user = await require_auth(request)
    
    result = await agent_scheduler.trigger_arbitrage()
    
    return {
        "triggered": True,
        "agent": "arbitrage",
        "result": result
    }


# ============================================================
# Workflow Templates
# ============================================================

@router.get("/workflows/templates")
async def get_workflow_templates():
    """Get available workflow templates"""
    templates = agent_scheduler.get_workflow_templates()
    return {
        "templates": templates,
        "total": len(templates)
    }


@router.get("/workflows/executions")
async def get_workflow_executions(
    limit: int = 20,
    workflow_id: Optional[str] = None,
    success_only: bool = False
):
    """Get recent workflow executions"""
    query = {}
    
    if workflow_id:
        query["workflow_id"] = workflow_id
    
    if success_only:
        query["success"] = True
    
    executions = await db.workflow_executions.find(
        query,
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return {
        "executions": executions,
        "total": len(executions)
    }


# ============================================================
# ANP Feed
# ============================================================

@router.get("/anp/feed")
async def get_anp_activity_feed(
    limit: int = 50,
    event_types: Optional[str] = None,
    since: Optional[str] = None
):
    """Get ANP activity feed"""
    types_list = event_types.split(",") if event_types else None
    
    events = await get_anp_feed(
        limit=limit,
        event_types=types_list,
        since=since
    )
    
    return {
        "events": events,
        "total": len(events),
        "supported_types": ANPEventType.ALL_TYPES
    }


@router.get("/anp/stats")
async def get_anp_statistics():
    """Get ANP event statistics"""
    stats = await get_anp_event_stats()
    return stats


# ============================================================
# Activity Metrics & Feed
# ============================================================

@router.get("/activity/feed")
async def get_activity_feed(limit: int = 30):
    """
    Get unified activity feed for dashboard display.
    Combines ANP events, health checks, and workflow executions.
    """
    # Get recent ANP events
    anp_events = await db.anp_feed.find(
        {},
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    # Get recent health checks
    health_checks = await db.service_health_checks.find(
        {},
        {"_id": 0}
    ).sort("timestamp", -1).limit(10).to_list(10)
    
    # Get recent workflow executions
    workflows = await db.workflow_executions.find(
        {},
        {"_id": 0}
    ).sort("timestamp", -1).limit(10).to_list(10)
    
    # Combine and sort by timestamp
    activities = []
    
    for event in anp_events:
        activities.append({
            "type": "anp_event",
            "event_type": event.get("event_type"),
            "summary": event.get("summary"),
            "timestamp": event.get("timestamp"),
            "service_id": event.get("service_id"),
            "agent_id": event.get("agent_id")
        })
    
    for check in health_checks:
        activities.append({
            "type": "health_check",
            "event_type": "service.health.updated",
            "summary": f"Health check: {check.get('status')} for {check.get('service_id')}",
            "timestamp": check.get("timestamp"),
            "service_id": check.get("service_id"),
            "status": check.get("status"),
            "latency_ms": check.get("latency_ms")
        })
    
    for wf in workflows:
        activities.append({
            "type": "workflow",
            "event_type": "workflow.executed",
            "summary": f"Workflow '{wf.get('workflow_name')}': {'Success' if wf.get('success') else 'Failed'}",
            "timestamp": wf.get("timestamp"),
            "workflow_id": wf.get("workflow_id"),
            "success": wf.get("success"),
            "services_used": wf.get("services_used", [])
        })
    
    # Sort by timestamp descending
    activities.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    
    return {
        "activities": activities[:limit],
        "total": len(activities[:limit])
    }


@router.get("/activity/summary")
async def get_activity_summary():
    """Get summary of agent activity for dashboard cards"""
    now = datetime.now(timezone.utc).isoformat()
    
    # Count recent activities (last 24 hours)
    one_day_ago = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0).isoformat()
    
    # ANP events today
    anp_count = await db.anp_events.count_documents(
        {"timestamp": {"$gte": one_day_ago}}
    )
    
    # Health checks today
    health_check_count = await db.service_health_checks.count_documents(
        {"timestamp": {"$gte": one_day_ago}}
    )
    
    # Workflows today
    workflow_count = await db.workflow_executions.count_documents(
        {"timestamp": {"$gte": one_day_ago}}
    )
    
    # Successful workflows today
    successful_workflows = await db.workflow_executions.count_documents(
        {"timestamp": {"$gte": one_day_ago}, "success": True}
    )
    
    # Services discovered today
    discovered_services = await db.services.count_documents(
        {"discovery_source": {"$exists": True}, "created_at": {"$gte": one_day_ago}}
    )
    
    # Services with healthy status
    healthy_services = await db.services.count_documents(
        {"health_status": "healthy"}
    )
    
    total_services = await db.services.count_documents({"status": "active"})
    
    return {
        "period": "24h",
        "anp_events": anp_count,
        "health_checks": health_check_count,
        "workflows_executed": workflow_count,
        "workflows_successful": successful_workflows,
        "services_discovered": discovered_services,
        "services_healthy": healthy_services,
        "services_total": total_services,
        "health_rate": round((healthy_services / total_services * 100) if total_services > 0 else 0, 1)
    }


# ============================================================
# Service-Level Activity
# ============================================================

@router.get("/services/{service_id}/activity")
async def get_service_activity(service_id: str):
    """Get activity data for a specific service"""
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Get recent health checks
    health_checks = await db.service_health_checks.find(
        {"service_id": service_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(10).to_list(10)
    
    # Get A2A calls involving this service
    a2a_calls = await db.a2a_calls.find(
        {"target_service_id": service_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(10).to_list(10)
    
    # Get workflow executions using this service
    workflow_uses = await db.workflow_executions.find(
        {"services_used": service_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(10).to_list(10)
    
    return {
        "service_id": service_id,
        "health_status": service.get("health_status", "unknown"),
        "last_health_check": service.get("last_health_check"),
        "last_health_latency_ms": service.get("last_health_latency_ms"),
        "acp_stats": {
            "ping_count": service.get("acp_ping_count", 0),
            "success_count": service.get("acp_success_count", 0),
            "failure_count": service.get("acp_failure_count", 0),
            "last_ping": service.get("acp_last_ping")
        },
        "a2a_stats": {
            "call_count": service.get("a2a_call_count", 0),
            "called_by_count": service.get("a2a_called_by_count", 0),
            "health_checks": service.get("a2a_health_checks", 0),
            "workflow_calls": service.get("workflow_call_count", 0)
        },
        "workflow_stats": {
            "success_count": service.get("workflow_success_count", 0),
            "last_successful": service.get("last_successful_workflow")
        },
        "recent_health_checks": health_checks,
        "recent_a2a_calls": a2a_calls,
        "recent_workflow_uses": workflow_uses
    }


# ============================================================
# Reputation Scores (Phase 4)
# ============================================================

@router.get("/reputation/service/{service_id}")
async def get_service_reputation(service_id: str):
    """Get reputation score for a service"""
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Calculate reliability score
    acp_success = service.get("acp_success_count", 0)
    acp_total = service.get("acp_ping_count", 0)
    acp_success_rate = (acp_success / acp_total * 100) if acp_total > 0 else 0
    
    # Calculate activity score
    a2a_calls = service.get("a2a_called_by_count", 0)
    workflow_success = service.get("workflow_success_count", 0)
    anp_discoveries = service.get("anp_discovery_count", 0)
    
    activity_score = min(100, (a2a_calls * 2) + (workflow_success * 5) + (anp_discoveries * 1))
    
    # Calculate overall score
    reliability_weight = 0.4
    activity_weight = 0.3
    conversion_weight = 0.3
    
    # Get sandbox conversion data
    sandbox_uses = await db.sandbox_usage.count_documents({"service_id": service_id})
    paid_calls = service.get("total_requests", 0)
    conversion_rate = (paid_calls / sandbox_uses * 100) if sandbox_uses > 0 else 0
    
    overall_score = (
        (acp_success_rate * reliability_weight) +
        (activity_score * activity_weight) +
        (min(100, conversion_rate) * conversion_weight)
    )
    
    return {
        "service_id": service_id,
        "scores": {
            "overall": round(overall_score, 1),
            "reliability": round(acp_success_rate, 1),
            "activity": round(activity_score, 1),
            "conversion": round(min(100, conversion_rate), 1)
        },
        "metrics": {
            "acp_success_count": acp_success,
            "acp_total_pings": acp_total,
            "a2a_calls": a2a_calls,
            "workflow_successes": workflow_success,
            "anp_discoveries": anp_discoveries,
            "sandbox_uses": sandbox_uses,
            "paid_calls": paid_calls
        },
        "tier": _get_reputation_tier(overall_score)
    }


def _get_reputation_tier(score: float) -> str:
    """Get reputation tier based on score"""
    if score >= 80:
        return "excellent"
    elif score >= 60:
        return "good"
    elif score >= 40:
        return "average"
    elif score >= 20:
        return "below_average"
    else:
        return "new"
