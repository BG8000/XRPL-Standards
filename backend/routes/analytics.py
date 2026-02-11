"""
Analytics routes
"""
from fastapi import APIRouter, HTTPException, Request
from typing import Optional
from datetime import datetime, timezone, timedelta

from database import db
from routes.auth import require_auth

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/by-service")
async def get_analytics_by_service(request: Request):
    """Get analytics for provider's services"""
    user = await require_auth(request)
    
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0, "service_id": 1}
    ).to_list(100)
    
    service_ids = [s["service_id"] for s in services]
    
    pipeline = [
        {"$match": {"service_id": {"$in": service_ids}}},
        {
            "$group": {
                "_id": "$service_id",
                "total_calls": {"$sum": 1},
                "total_revenue": {"$sum": "$provider_amount"},
                "unique_agents": {"$addToSet": "$agent_id"}
            }
        },
        {
            "$project": {
                "_id": 1,
                "total_calls": 1,
                "total_revenue": 1,
                "unique_agent_count": {"$size": "$unique_agents"}
            }
        }
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(100)
    
    analytics_map = {r["_id"]: r for r in results}
    
    analytics = []
    for s in services:
        sid = s["service_id"]
        data = analytics_map.get(sid, {
            "total_calls": 0,
            "total_revenue": 0,
            "unique_agent_count": 0
        })
        
        service_doc = await db.services.find_one(
            {"service_id": sid},
            {"_id": 0, "name": 1}
        )
        
        analytics.append({
            "service_id": sid,
            "name": service_doc.get("name", "Unknown") if service_doc else "Unknown",
            "total_calls": data.get("total_calls", 0),
            "total_revenue": round(data.get("total_revenue", 0), 2),
            "unique_agents": data.get("unique_agent_count", 0)
        })
    
    return {"services": analytics}


@router.get("/by-agent")
async def get_analytics_by_agent(request: Request, limit: int = 20):
    """Get analytics grouped by agent for provider's services"""
    user = await require_auth(request)
    
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0, "service_id": 1}
    ).to_list(100)
    
    service_ids = [s["service_id"] for s in services]
    
    pipeline = [
        {"$match": {"service_id": {"$in": service_ids}}},
        {
            "$group": {
                "_id": "$agent_id",
                "total_calls": {"$sum": 1},
                "total_spent": {"$sum": "$amount"},
                "services_used": {"$addToSet": "$service_id"},
                "last_call": {"$max": "$created_at"}
            }
        },
        {"$sort": {"total_spent": -1}},
        {"$limit": limit},
        {
            "$project": {
                "_id": 1,
                "total_calls": 1,
                "total_spent": 1,
                "services_count": {"$size": "$services_used"},
                "last_call": 1
            }
        }
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(limit)
    
    return {
        "agents": [
            {
                "agent_id": r["_id"],
                "total_calls": r["total_calls"],
                "total_spent": round(r["total_spent"], 2),
                "services_count": r["services_count"],
                "last_call": r["last_call"]
            }
            for r in results
        ]
    }


@router.get("/by-revenue")
async def get_revenue_analytics(request: Request, period: str = "7d"):
    """Get revenue analytics grouped by day"""
    user = await require_auth(request)
    
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0, "service_id": 1}
    ).to_list(100)
    
    service_ids = [s["service_id"] for s in services]
    
    days_map = {"1d": 1, "7d": 7, "30d": 30, "90d": 90}
    days = days_map.get(period, 7)
    
    start_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    
    pipeline = [
        {
            "$match": {
                "service_id": {"$in": service_ids},
                "created_at": {"$gte": start_date}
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
                "calls": {"$sum": 1},
                "revenue": {"$sum": "$provider_amount"},
                "marketplace_fees": {"$sum": "$marketplace_fee"}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(100)
    
    return {
        "period": period,
        "data": [
            {
                "date": r["_id"],
                "calls": r["calls"],
                "revenue": round(r["revenue"], 2),
                "marketplace_fees": round(r["marketplace_fees"], 2)
            }
            for r in results
        ]
    }


@router.get("/hourly")
async def get_hourly_analytics(request: Request, hours: int = 24):
    """Get hourly request counts for recent activity"""
    user = await require_auth(request)
    
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0, "service_id": 1}
    ).to_list(100)
    
    service_ids = [s["service_id"] for s in services]
    
    start_time = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    
    pipeline = [
        {
            "$match": {
                "service_id": {"$in": service_ids},
                "created_at": {"$gte": start_time}
            }
        },
        {
            "$addFields": {
                "hour": {"$substr": ["$created_at", 0, 13]}
            }
        },
        {
            "$group": {
                "_id": "$hour",
                "calls": {"$sum": 1}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(100)
    
    return {
        "hours": hours,
        "data": [{"hour": r["_id"], "calls": r["calls"]} for r in results]
    }
