"""
Admin dashboard routes
"""
from fastapi import APIRouter, HTTPException, Request
from typing import Optional
from datetime import datetime, timezone, timedelta

from database import db
from config import MARKETPLACE_FEE_PERCENT
from routes.auth import require_auth

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/agent-behavior-logs")
async def get_agent_behavior_logs(
    request: Request,
    agent_id: Optional[str] = None,
    signal_type: Optional[str] = None,
    severity: Optional[str] = None,
    days: int = 7,
    limit: int = 100
):
    """Get agent behavior logs for reputation analysis"""
    user = await require_auth(request)
    
    query = {}
    
    if agent_id:
        query["agent_id"] = agent_id
    if signal_type:
        query["signal_type"] = signal_type
    if severity:
        query["severity"] = severity
    
    start_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    query["timestamp"] = {"$gte": start_date}
    
    logs = await db.agent_behavior_logs.find(
        query,
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    pipeline = [
        {"$match": query},
        {
            "$group": {
                "_id": "$signal_type",
                "count": {"$sum": 1},
                "total_impact": {"$sum": "$reputation_impact.score_delta"}
            }
        }
    ]
    stats = await db.agent_behavior_logs.aggregate(pipeline).to_list(50)
    
    return {
        "logs": logs,
        "summary": {s["_id"]: {"count": s["count"], "total_impact": s["total_impact"]} for s in stats},
        "query": {
            "agent_id": agent_id,
            "signal_type": signal_type,
            "severity": severity,
            "days": days
        }
    }


@router.get("/agent-reputation-preview/{agent_id}")
async def get_agent_reputation_preview(agent_id: str, request: Request):
    """Preview what an agent's reputation score might look like"""
    user = await require_auth(request)
    
    logs = await db.agent_behavior_logs.find(
        {"agent_id": agent_id},
        {"_id": 0, "signal_type": 1, "reputation_impact": 1, "timestamp": 1, "severity": 1}
    ).to_list(1000)
    
    if not logs:
        return {
            "agent_id": agent_id,
            "reputation_score": None,
            "message": "No behavior data available for this agent",
            "signals_count": 0
        }
    
    base_score = 50
    total_delta = sum(log.get("reputation_impact", {}).get("score_delta", 0) for log in logs)
    calculated_score = max(0, min(100, base_score + total_delta))
    
    categories = {}
    for log in logs:
        cat = log.get("reputation_impact", {}).get("category", "unknown")
        if cat not in categories:
            categories[cat] = {"count": 0, "impact": 0}
        categories[cat]["count"] += 1
        categories[cat]["impact"] += log.get("reputation_impact", {}).get("score_delta", 0)
    
    severity_counts = {"info": 0, "warning": 0, "error": 0}
    for log in logs:
        sev = log.get("severity", "info")
        if sev in severity_counts:
            severity_counts[sev] += 1
    
    return {
        "agent_id": agent_id,
        "reputation_score": calculated_score,
        "score_interpretation": "excellent" if calculated_score >= 80 else "good" if calculated_score >= 60 else "fair" if calculated_score >= 40 else "poor",
        "signals_count": len(logs),
        "category_breakdown": categories,
        "severity_breakdown": severity_counts,
        "note": "This is a preview only. Reputation scoring is not enforced in the MVP."
    }


@router.get("/stats")
async def get_admin_stats(request: Request):
    """Get platform statistics"""
    user = await require_auth(request)
    
    total_services = await db.services.count_documents({})
    active_services = await db.services.count_documents({"status": "active"})
    total_transactions = await db.transactions.count_documents({})
    total_users = await db.users.count_documents({})
    total_agents = await db.agent_balances.count_documents({})
    
    pipeline = [
        {"$group": {
            "_id": None,
            "total_volume": {"$sum": "$amount"},
            "total_fees": {"$sum": "$marketplace_fee"},
            "total_provider_payouts": {"$sum": "$provider_amount"}
        }}
    ]
    
    agg_result = await db.transactions.aggregate(pipeline).to_list(1)
    totals = agg_result[0] if agg_result else {
        "total_volume": 0,
        "total_fees": 0,
        "total_provider_payouts": 0
    }
    
    return {
        "services": {
            "total": total_services,
            "active": active_services
        },
        "transactions": {
            "count": total_transactions,
            "volume": totals.get("total_volume", 0),
            "marketplace_fees": totals.get("total_fees", 0),
            "provider_payouts": totals.get("total_provider_payouts", 0)
        },
        "users": {
            "providers": total_users,
            "agents": total_agents
        },
        "fee_percent": MARKETPLACE_FEE_PERCENT
    }


@router.get("/activity-timeline")
async def get_activity_timeline(request: Request, days: int = 30):
    """Get platform activity aggregated by day for charts"""
    user = await require_auth(request)
    
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=days)
    
    pipeline = [
        {
            "$match": {
                "created_at": {"$gte": start_date.isoformat()}
            }
        },
        {
            "$addFields": {
                "date": {"$substr": ["$created_at", 0, 10]}
            }
        },
        {
            "$group": {
                "_id": "$date",
                "transactions": {"$sum": 1},
                "volume": {"$sum": "$amount"},
                "fees": {"$sum": "$marketplace_fee"},
                "provider_payouts": {"$sum": "$provider_amount"}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(100)
    
    date_data = {r["_id"]: r for r in results}
    data = []
    current = start_date
    while current <= end_date:
        date_str = current.strftime("%Y-%m-%d")
        if date_str in date_data:
            data.append({
                "date": date_str,
                "transactions": date_data[date_str]["transactions"],
                "volume": round(date_data[date_str]["volume"], 2),
                "fees": round(date_data[date_str]["fees"], 2),
                "provider_payouts": round(date_data[date_str]["provider_payouts"], 2)
            })
        else:
            data.append({
                "date": date_str,
                "transactions": 0,
                "volume": 0,
                "fees": 0,
                "provider_payouts": 0
            })
        current += timedelta(days=1)
    
    return {"data": data, "period": f"last_{days}_days"}


@router.get("/top-services")
async def get_top_services_platform(request: Request, limit: int = 10):
    """Get top services by volume across platform"""
    user = await require_auth(request)
    
    pipeline = [
        {
            "$group": {
                "_id": "$service_id",
                "service_name": {"$first": "$service_name"},
                "total_calls": {"$sum": 1},
                "total_volume": {"$sum": "$amount"},
                "total_fees": {"$sum": "$marketplace_fee"}
            }
        },
        {"$sort": {"total_volume": -1}},
        {"$limit": limit}
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(limit)
    
    return {
        "by_volume": [
            {
                "service_id": r["_id"],
                "name": r["service_name"] or r["_id"][:12],
                "calls": r["total_calls"],
                "volume": round(r["total_volume"], 2),
                "fees": round(r["total_fees"], 2)
            }
            for r in results
        ]
    }


@router.get("/top-agents")
async def get_top_agents_platform(request: Request, limit: int = 10):
    """Get top agents by spending across platform"""
    user = await require_auth(request)
    
    pipeline = [
        {
            "$group": {
                "_id": "$agent_id",
                "total_calls": {"$sum": 1},
                "total_spent": {"$sum": "$amount"},
                "services_used": {"$addToSet": "$service_id"}
            }
        },
        {"$sort": {"total_spent": -1}},
        {"$limit": limit},
        {
            "$project": {
                "_id": 1,
                "total_calls": 1,
                "total_spent": 1,
                "services_count": {"$size": "$services_used"}
            }
        }
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(limit)
    
    agents_data = []
    for r in results:
        subscription = await db.subscriptions.find_one(
            {"agent_id": r["_id"]},
            {"_id": 0, "tier_id": 1}
        )
        agents_data.append({
            "agent_id": r["_id"],
            "total_calls": r["total_calls"],
            "total_spent": round(r["total_spent"], 2),
            "services_count": r["services_count"],
            "tier": subscription.get("tier_id", "sandbox") if subscription else "sandbox"
        })
    
    return {"top_agents": agents_data}


@router.get("/system-health")
async def get_system_health(request: Request):
    """Get system health metrics"""
    user = await require_auth(request)
    
    now = datetime.now(timezone.utc)
    yesterday = now - timedelta(hours=24)
    
    recent_txns = await db.transactions.count_documents({
        "created_at": {"$gte": yesterday.isoformat()}
    })
    
    active = await db.services.count_documents({"status": "active"})
    inactive = await db.services.count_documents({"status": "inactive"})
    
    recent_webhooks = await db.webhook_deliveries.count_documents({
        "delivered_at": {"$gte": yesterday.isoformat()}
    }) if "webhook_deliveries" in await db.list_collection_names() else 0
    
    failed_webhooks = await db.webhook_deliveries.count_documents({
        "delivered_at": {"$gte": yesterday.isoformat()},
        "status_code": {"$gte": 400}
    }) if "webhook_deliveries" in await db.list_collection_names() else 0
    
    return {
        "status": "healthy",
        "last_24h": {
            "transactions": recent_txns,
            "webhooks_delivered": recent_webhooks,
            "webhooks_failed": failed_webhooks
        },
        "services": {
            "active": active,
            "inactive": inactive,
            "health_percent": round((active / (active + inactive) * 100) if (active + inactive) > 0 else 100, 1)
        },
        "uptime": "99.9%"
    }


@router.get("/transactions")
async def list_transactions(request: Request, limit: int = 50, skip: int = 0):
    """List recent transactions"""
    user = await require_auth(request)
    
    transactions = await db.transactions.find(
        {},
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    total = await db.transactions.count_documents({})
    
    return {
        "transactions": transactions,
        "total": total,
        "limit": limit,
        "skip": skip
    }


@router.get("/provider-stats")
async def get_provider_stats(request: Request):
    """Get stats for current provider"""
    user = await require_auth(request)
    
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0}
    ).to_list(1000)
    
    service_ids = [s["service_id"] for s in services]
    
    transactions = await db.transactions.find(
        {"service_id": {"$in": service_ids}},
        {"_id": 0}
    ).sort("created_at", -1).limit(100).to_list(100)
    
    total_requests = sum(s.get("total_requests", 0) for s in services)
    total_revenue = sum(s.get("total_revenue", 0) for s in services)
    
    return {
        "services_count": len(services),
        "total_requests": total_requests,
        "total_revenue": total_revenue,
        "recent_transactions": transactions[:20]
    }


@router.get("/promotion-requests")
async def list_promotion_requests(
    request: Request,
    status: Optional[str] = None,
    limit: int = 50
):
    """List pending service promotion requests (admin only)"""
    user = await require_auth(request)
    user_data = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    if not user_data or user_data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    query = {}
    if status:
        query["status"] = status
    
    requests_list = await db.service_promotion_requests.find(
        query,
        {"_id": 0}
    ).sort("requested_at", -1).limit(limit).to_list(limit)
    
    return {
        "requests": requests_list,
        "total": len(requests_list),
        "filter": {"status": status}
    }


@router.post("/promotion-requests/{request_id}/review")
async def review_promotion_request(
    request_id: str,
    request: Request
):
    """Review and approve/reject a service promotion request (admin only)"""
    user = await require_auth(request)
    user_data = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    if not user_data or user_data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    body = await request.json()
    decision = body.get("decision")
    notes = body.get("notes", "")
    
    if decision not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="Decision must be 'approve' or 'reject'")
    
    promo_request = await db.service_promotion_requests.find_one(
        {"request_id": request_id},
        {"_id": 0}
    )
    
    if not promo_request:
        raise HTTPException(status_code=404, detail="Promotion request not found")
    
    now = datetime.now(timezone.utc).isoformat()
    new_status = "approved" if decision == "approve" else "rejected"
    
    await db.service_promotion_requests.update_one(
        {"request_id": request_id},
        {
            "$set": {
                "status": new_status,
                "reviewed_at": now,
                "reviewer_id": user.user_id,
                "review_notes": notes
            }
        }
    )
    
    service_update = {
        "promotion_status": new_status,
        "promotion_reviewed_at": now,
        "promotion_reviewer_id": user.user_id,
        "promotion_notes": notes
    }
    
    if decision == "approve":
        service_update["sandbox_only"] = False
        service_update["requires_human_approval"] = False
    
    await db.services.update_one(
        {"service_id": promo_request["service_id"]},
        {"$set": service_update}
    )
    
    return {
        "success": True,
        "request_id": request_id,
        "service_id": promo_request["service_id"],
        "decision": decision,
        "new_status": new_status,
        "reviewed_at": now
    }
